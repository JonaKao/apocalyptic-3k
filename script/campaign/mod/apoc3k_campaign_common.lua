--[[
	Apocalyptic Three Kingdoms: shared campaign helpers.

	Engine and CA-library calls used (verified in CA's campaign scripts, docs/schema-notes.md):
	  lists: :num_items(), :item_at(i) (0-based)
	  cm:query_model():world():faction_list(), :season()
	  faction:name()/is_human()/subculture()/region_list()/military_force_list()
	  region:name()/owning_faction()/adjacent_region_list()/settlement()/has_effect_bundle()
	  force:is_armed_citizenry()/has_general()/general_character()/morale()/has_effect_bundle()
	  character:has_region()/region()/logical_position_x()/logical_position_y()/faction()
	  cm:modify_military_force(force):apply_effect_bundle(key, turns)/remove_effect_bundle(key)
	  diplomacy_manager:is_at_war_with(a, b), :is_allied_to(a, b)  (CA campaign library)
	Functions are looked up when called, never at file load (loader order is unknown).
]]

apoc3k.campaign = apoc3k.campaign or {}
local C = apoc3k.campaign

--- Call fn(item) for every item of an engine list (0-based); stops early if fn returns true.
function C.each(list, fn)
	if list == nil then
		return
	end
	for i = 0, list:num_items() - 1 do
		if fn(list:item_at(i)) then
			return
		end
	end
end

function C.is_null(obj)
	return obj == nil or (obj.is_null_interface ~= nil and obj:is_null_interface())
end

function C.faction_key_of_region(region)
	local owner = region:owning_faction()
	if C.is_null(owner) then
		return nil
	end
	return owner:name()
end

function C.at_war(a, b)
	if a == nil or b == nil or a == b then
		return false
	end
	return diplomacy_manager:is_at_war_with(a, b) == true
end

--- Same faction or a military ally (spec: "its faction or a military ally").
function C.friendly(a, b)
	if a == nil or b == nil then
		return false
	end
	if a == b then
		return true
	end
	local ok, allied = pcall(function() return diplomacy_manager:is_allied_to(a, b) end)
	return ok and allied == true
end

--- Information about one field army, or nil for garrisons, forces without a general and
--- armies at sea (no region).
function C.army(force)
	if C.is_null(force) or force:is_armed_citizenry() or not force:has_general() then
		return nil
	end
	local char = force:general_character()
	if C.is_null(char) or not char:has_region() then
		return nil
	end
	local faction = force:faction()
	return { force = force, char = char, faction = faction, faction_key = faction:name(),
		region = char:region(), x = char:logical_position_x(), y = char:logical_position_y(),
		human = faction:is_human() }
end

--- Every field army of every faction (see C.army).
function C.all_armies()
	local out = {}
	C.each(cm:query_model():world():faction_list(), function(faction)
		C.each(faction:military_force_list(), function(force)
			local a = C.army(force)
			if a then
				table.insert(out, a)
			end
		end)
	end)
	return out
end

C.settlement_pos_mode = nil

--- Map position of a region's settlement. Tries logical_position (the coordinate space of
--- characters) and falls back to display_position; logs once which one is in use.
function C.settlement_xy(region)
	local s = region:settlement()
	if C.is_null(s) then
		return nil
	end
	local ok, x, y = pcall(function() return s:logical_position_x(), s:logical_position_y() end)
	local mode = "logical"
	if not ok then
		ok, x, y = pcall(function() return s:display_position_x(), s:display_position_y() end)
		mode = "display"
	end
	if not ok then
		return nil
	end
	if C.settlement_pos_mode ~= mode then
		C.settlement_pos_mode = mode
		apoc3k.log("campaign: settlement positions read with " .. mode .. "_position")
	end
	return x, y
end

function C.distance(ax, ay, bx, by)
	local dx, dy = ax - bx, ay - by
	return math.sqrt(dx * dx + dy * dy)
end

--- Shortest distance from point p to the segment a-b.
function C.point_segment_distance(px, py, ax, ay, bx, by)
	local vx, vy = bx - ax, by - ay
	local len2 = vx * vx + vy * vy
	if len2 == 0 then
		return C.distance(px, py, ax, ay)
	end
	local t = ((px - ax) * vx + (py - ay) * vy) / len2
	if t < 0 then
		t = 0
	elseif t > 1 then
		t = 1
	end
	return C.distance(px, py, ax + t * vx, ay + t * vy)
end

--- Apply / remove a force bundle only when its state changes (turns 0 = until removed).
function C.set_force_bundle(force, key, on)
	local has = force:has_effect_bundle(key)
	if on and not has then
		cm:modify_military_force(force):apply_effect_bundle(key, 0)
		return true
	elseif not on and has then
		cm:modify_military_force(force):remove_effect_bundle(key)
		return true
	end
	return false
end
