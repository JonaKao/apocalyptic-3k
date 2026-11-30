--[[
	Campaign-side mock. Models the calls verified in CA's campaign scripts
	(docs/schema-notes.md): lists with num_items()/item_at(i) (0-based)/is_empty(),
	cm:query_model():world():faction_list() / :season() / :turn_number(),
	cm:query_region(key), cm:query_faction(key), cm:modify_military_force(force),
	cm:modify_region(key), faction:name()/is_human()/subculture()/region_list()/
	military_force_list()/is_null_interface(), region:name()/owning_faction()/
	adjacent_region_list()/settlement():logical_position_x()/has_effect_bundle()/
	pooled_resources():resource(key):value(), force:is_armed_citizenry()/has_general()/
	general_character()/morale()/faction()/has_effect_bundle()/command_queue_index(),
	character:logical_position_x()/y()/has_region()/region()/faction()/military_force()/
	has_military_force(), diplomacy_manager:is_at_war_with(a, b) / is_allied_to(a, b).

	Build with mock.campaign(spec):
	  spec = {
	    season = "season_summer",
	    factions = { { key = "f1", human = true, subculture = "3k_main_chinese",
	                   war = { "f2" }, allies = { "f3" } }, ... },
	    regions  = { { key = "r1", owner = "f1", adj = { "r2" }, x = 0, y = 0, fervour = 40 }, ... },
	    forces   = { { cqi = 1, faction = "f1", region = "r2", x = 10, y = 0, morale = 40,
	                   citizenry = false, general = true, besieging = false }, ... },
	  }
	Records: force.bundles / region.bundles (key -> turns), mock.region_bundle_log,
	mock.force_bundle_log, mock.moves, mock.stances
]]

local function list(items)
	local l = { items = items }
	function l:num_items() return #self.items end
	function l:item_at(i) return self.items[i + 1] end
	function l:is_empty() return #self.items == 0 end
	return l
end
mock.list = list

local NULL = {}
function NULL:is_null_interface() return true end

function mock.campaign(spec)
	local C = { factions = {}, regions = {}, forces = {}, chars = {} }
	mock.c = C
	mock.force_bundle_log, mock.region_bundle_log, mock.moves, mock.stances = {}, {}, {}, {}
	mock.season = spec.season or "season_summer"
	mock.saved = {}
	mock.turn = spec.turn or 1

	for _, fs in ipairs(spec.factions or {}) do
		local f = { spec = fs, bundles = {} }
		function f:name() return self.spec.key end
		function f:is_human() return self.spec.human == true end
		function f:subculture() return self.spec.subculture or "3k_main_chinese" end
		function f:is_null_interface() return false end
		function f:is_dead() return false end
		function f:region_list()
			local out = {}
			for _, r in ipairs(C.region_order) do
				if r.spec.owner == self.spec.key then table.insert(out, r) end
			end
			return list(out)
		end
		function f:military_force_list()
			local out = {}
			for _, force in ipairs(C.force_order) do
				if force.spec.faction == self.spec.key then table.insert(out, force) end
			end
			return list(out)
		end
		function f:has_effect_bundle(k) return self.bundles[k] ~= nil end
		C.factions[fs.key] = f
	end
	C.faction_order = {}
	for _, fs in ipairs(spec.factions or {}) do table.insert(C.faction_order, C.factions[fs.key]) end

	C.region_order = {}
	for _, rs in ipairs(spec.regions or {}) do
		local r = { spec = rs, bundles = {} }
		function r:name() return self.spec.key end
		function r:is_null_interface() return false end
		function r:owning_faction()
			if self.spec.owner == nil then return NULL end
			return C.factions[self.spec.owner]
		end
		function r:is_abandoned() return self.spec.owner == nil end
		function r:adjacent_region_list()
			local out = {}
			for _, k in ipairs(self.spec.adj or {}) do table.insert(out, C.regions[k]) end
			return list(out)
		end
		function r:settlement()
			local reg = self
			local s = {}
			function s:logical_position_x() return reg.spec.x or 0 end
			function s:logical_position_y() return reg.spec.y or 0 end
			function s:is_null_interface() return false end
			return s
		end
		function r:has_effect_bundle(k) return self.bundles[k] ~= nil end
		function r:pooled_resources()
			local reg = self
			local m = {}
			function m:resource(key)
				local res = {}
				function res:is_null_interface() return reg.spec.fervour == nil end
				function res:value() return reg.spec.fervour or 0 end
				return res
			end
			function m:is_null_interface() return false end
			return m
		end
		C.regions[rs.key] = r
		table.insert(C.region_order, r)
	end

	C.force_order = {}
	for _, fs in ipairs(spec.forces or {}) do
		local force = { spec = fs, bundles = {} }
		local char = { spec = fs, force = force }
		function char:logical_position_x() return self.spec.x or 0 end
		function char:logical_position_y() return self.spec.y or 0 end
		function char:has_region() return self.spec.region ~= nil end
		function char:region()
			if self.spec.region == nil then return NULL end
			return C.regions[self.spec.region]
		end
		function char:faction() return C.factions[self.spec.faction] end
		function char:has_military_force() return self.spec.general ~= false end
		function char:military_force() return self.force end
		function char:is_null_interface() return false end
		function char:cqi() return self.spec.cqi end
		function char:command_queue_index() return self.spec.cqi end
		function force:is_armed_citizenry() return self.spec.citizenry == true end
		function force:has_general() return self.spec.general ~= false end
		function force:general_character() return char end
		function force:morale() return self.spec.morale or 40 end
		function force:faction() return C.factions[self.spec.faction] end
		function force:has_effect_bundle(k) return self.bundles[k] ~= nil end
		function force:command_queue_index() return self.spec.cqi end
		function force:is_null_interface() return false end
		function force:active_stance() return self.spec.stance or "MILITARY_FORCE_ACTIVE_STANCE_TYPE_DEFAULT" end
		function force:is_besieging() return self.spec.besieging == true end
		C.forces[fs.cqi] = force
		C.chars[fs.cqi] = char
		table.insert(C.force_order, force)
	end
	return C
end

function mock.char(cqi) return mock.c.chars[cqi] end
function mock.force(cqi) return mock.c.forces[cqi] end
function mock.region(key) return mock.c.regions[key] end

local function rel(list_, key)
	for _, k in ipairs(list_ or {}) do
		if k == key then return true end
	end
	return false
end

diplomacy_manager = {}
function diplomacy_manager:is_at_war_with(a, b)
	local fa, fb = mock.c.factions[a], mock.c.factions[b]
	if not fa or not fb then return false end
	return rel(fa.spec.war, b) or rel(fb.spec.war, a)
end
function diplomacy_manager:is_allied_to(a, b)
	local fa, fb = mock.c.factions[a], mock.c.factions[b]
	if not fa or not fb then return false end
	return rel(fa.spec.allies, b) or rel(fb.spec.allies, a)
end

cm = {}
function cm:query_model()
	local m = {}
	function m:world()
		local w = {}
		function w:faction_list() return list(mock.c.faction_order) end
		function w:region_manager()
			local rm = {}
			function rm:region_by_key(k) return mock.c.regions[k] or NULL end
			return rm
		end
		return w
	end
	function m:season() return mock.season end
	function m:turn_number() return mock.turn end
	return m
end
function cm:query_region(k) return mock.c.regions[k] or NULL end
function cm:query_faction(k) return mock.c.factions[k] or NULL end
function cm:modify_military_force(force)
	local mf = {}
	function mf:apply_effect_bundle(k, turns)
		force.bundles[k] = turns
		table.insert(mock.force_bundle_log, { op = "apply", cqi = force.spec.cqi, key = k, turns = turns })
	end
	function mf:remove_effect_bundle(k)
		force.bundles[k] = nil
		table.insert(mock.force_bundle_log, { op = "remove", cqi = force.spec.cqi, key = k })
	end
	function mf:change_stance(stance)
		force.spec.stance = stance
		table.insert(mock.stances, { cqi = force.spec.cqi, stance = stance })
	end
	return mf
end
function cm:modify_region(k)
	local region = mock.c.regions[k]
	local mr = {}
	function mr:apply_effect_bundle(b, turns)
		region.bundles[b] = turns
		table.insert(mock.region_bundle_log, { op = "apply", region = k, key = b, turns = turns })
	end
	function mr:remove_effect_bundle(b)
		region.bundles[b] = nil
		table.insert(mock.region_bundle_log, { op = "remove", region = k, key = b })
	end
	return mr
end
function cm:modify_character(char)
	local mc = {}
	function mc:walk_to(x, y)
		table.insert(mock.moves, { cqi = char.spec.cqi, x = x, y = y })
	end
	return mc
end
function cm:get_saved_value(k, ns) return (mock.saved[(ns or "") .. "/" .. k]) end
function cm:set_saved_value(k, v, ns) mock.saved[(ns or "") .. "/" .. k] = v end
mock.saved = {}

function mock.event(name, ctx)
	return mock.fire(name, ctx)
end

function mock.character_context(cqi)
	local ch = mock.char(cqi)
	return { query_character = function() return ch end,
	         faction = function() return ch:faction() end }
end

function mock.faction_context(key)
	local f = mock.c.factions[key]
	return { faction = function() return f end }
end
