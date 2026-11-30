--[[
	Module 7: Supply-Line Interdiction (campaign), with AI-2's softer AI drain.

	For one field army:
	  1. Macro encirclement: breadth-first search over region:adjacent_region_list() from the
	     army's region to any region owned by its faction or an ally. Regions owned by an
	     enemy (at war) and regions holding an enemy army are blocked; neutral regions are
	     passable. No path = Encircled. If the search stops at interdiction.bfs_max_nodes the
	     army is treated as connected (no false alarms).
	  2. Tactical corridor: unless the army is within interdiction.city_proximity of a
	     friendly settlement, an enemy army within interdiction.enemy_search_radius of it
	     that is within interdiction.corridor_radius of the line from the army to the nearest
	     friendly settlement cuts the line = Severed.
	  3. Payload: Encircled or Severed gives the supply_line_severed bundle (human or AI
	     variant), removed again as soon as neither holds, or when the army puts to sea.
	An army in friendly territory is never encircled (its own region is a source), but it
	can still be severed unless it is within city proximity (spec Module 7 step 2). A
	friendly region counts as a supply source even if an enemy army stands in it.

	S.source_hooks lets other modules (F9 Yellow Turbans) add regions that count as supply
	sources; S.corridor_bypass_hooks lets them switch the corridor check off for an army.
]]

apoc3k.supply = apoc3k.supply or {}
local S = apoc3k.supply
S.source_hooks = S.source_hooks or {}
S.corridor_bypass_hooks = S.corridor_bypass_hooks or {}

local function C()
	return apoc3k.campaign
end

function S.bundle_for(army)
	if army.human then
		return "apoc3k_bundle_supply_line_severed_human"
	end
	return "apoc3k_bundle_supply_line_severed_ai"
end

--- Region owned by the army's faction or an ally, or accepted by a source hook.
function S.is_source(region, army)
	if C().friendly(army.faction_key, C().faction_key_of_region(region)) then
		return true
	end
	for _, hook in ipairs(S.source_hooks) do
		if hook(region, army) then
			return true
		end
	end
	return false
end

--- Regions holding an enemy army, and enemy armies near this army.
function S.enemies_of(army, armies)
	local regions, near = {}, {}
	local radius = apoc3k.cfg("interdiction.enemy_search_radius")
	for _, other in ipairs(armies) do
		if C().at_war(army.faction_key, other.faction_key) then
			regions[other.region:name()] = true
			if C().distance(army.x, army.y, other.x, other.y) <= radius then
				table.insert(near, other)
			end
		end
	end
	return regions, near
end

--- Returns true (connected), false (encircled).
function S.connected(army, enemy_regions)
	local start = army.region
	if S.is_source(start, army) then
		return true
	end
	local cap = apoc3k.cfg("interdiction.bfs_max_nodes")
	local seen = { [start:name()] = true }
	local queue, head, visited = { start }, 1, 0
	while head <= #queue do
		local region = queue[head]
		head = head + 1
		visited = visited + 1
		if visited > cap then
			apoc3k.trace("supply: search cap reached for force " .. tostring(army.force:command_queue_index()))
			return true
		end
		local found = false
		C().each(region:adjacent_region_list(), function(nb)
			local key = nb:name()
			if seen[key] then
				return false
			end
			seen[key] = true
			if S.is_source(nb, army) then
				found = true
				return true
			end
			local owner = C().faction_key_of_region(nb)
			if not C().at_war(army.faction_key, owner) and not enemy_regions[key] then
				table.insert(queue, nb)
			end
			return false
		end)
		if found then
			return true
		end
	end
	return false
end

--- Nearest friendly settlement position: x, y, distance (nil if none).
function S.nearest_friendly_settlement(army)
	local best_x, best_y, best_d
	C().each(cm:query_model():world():faction_list(), function(faction)
		if C().friendly(army.faction_key, faction:name()) then
			C().each(faction:region_list(), function(region)
				local x, y = C().settlement_xy(region)
				if x then
					local d = C().distance(army.x, army.y, x, y)
					if best_d == nil or d < best_d then
						best_x, best_y, best_d = x, y, d
					end
				end
			end)
		end
	end)
	return best_x, best_y, best_d
end

function S.severed(army, near_enemies)
	for _, hook in ipairs(S.corridor_bypass_hooks) do
		if hook(army) then
			return false
		end
	end
	if #near_enemies == 0 then
		return false
	end
	local sx, sy, d = S.nearest_friendly_settlement(army)
	if sx == nil or d <= apoc3k.cfg("interdiction.city_proximity") then
		return false
	end
	local r = apoc3k.cfg("interdiction.corridor_radius")
	for _, e in ipairs(near_enemies) do
		if C().point_segment_distance(e.x, e.y, army.x, army.y, sx, sy) <= r then
			return true
		end
	end
	return false
end

S.BUNDLES = { "apoc3k_bundle_supply_line_severed_human", "apoc3k_bundle_supply_line_severed_ai" }

--- Evaluate one force; returns { encircled, severed } or nil for non-field armies.
--- An army at sea (no region) has nothing to cut: any supply-line bundle is removed.
function S.evaluate(force)
	local army = C().army(force)
	if army == nil then
		if not C().is_null(force) and not force:is_armed_citizenry() then
			for _, key in ipairs(S.BUNDLES) do
				C().set_force_bundle(force, key, false)
			end
		end
		return nil
	end
	local status = { encircled = false, severed = false }
	local armies = C().all_armies()
	local enemy_regions, near = S.enemies_of(army, armies)
	-- in own/allied land the road home trivially exists; the corridor check still applies
	-- (spec: only "immediate city proximity" exempts an army from it)
	status.encircled = not S.connected(army, enemy_regions)
	status.severed = S.severed(army, near)
	local cut = status.encircled or status.severed
	if C().set_force_bundle(force, S.bundle_for(army), cut) then
		apoc3k.log("supply: force " .. tostring(force:command_queue_index()) .. " (" .. army.faction_key
			.. ") supply line " .. (cut and ("cut (encircled=" .. tostring(status.encircled)
			.. ", severed=" .. tostring(status.severed) .. ")") or "restored"))
	end
	return status
end

--- Event entry: a character context (CharacterTurnStart / CharacterFinishedMovingEvent).
function S.on_character(context)
	local char = context:query_character()
	if C().is_null(char) or not char:has_military_force() then
		return
	end
	S.evaluate(char:military_force())
end
