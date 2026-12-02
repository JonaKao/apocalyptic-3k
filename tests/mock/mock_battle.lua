--[[
	Battle-side mock (loaded after mock_game.lua). Models the calls verified in CA's scripts
	(docs/schema-notes.md):
	  bm:alliances():count()/item(i):armies():count()/item(i):units():count()/item(i)
	  unit:position():distance_xz(v), unit:is_in_melee(), :is_routing(), :is_shattered(),
	  :number_of_men_alive(), :unique_ui_id(), :is_commanding_unit(), :unary_hitpoints()
	  army:create_unit_controller() -> uc:add_units(u), uc:perform_special_ability(key, u),
	  uc:release_control(), uc:goto_location(v), uc:withdraw()
	  army:is_commander_alive()
	  bm:buildings():count()/item(i):central_position(), fire getter (see fire_getter), :change_on_fire(bool)
	  bm:local_alliance() (player's alliance index), unit:unit_class() ("com" = general)

	Build a battle with mock.battle(spec):
	  spec = { alliances = { { armies = { { units = { u1, u2, ... }, commander_alive = true } } } },
	           buildings = { { x = 0, z = 0, fire = true }, ... },
	           no_fire_api = true,   -- buildings without any fire-state getter (unverified binding)
	           fire_getter = "burning", -- name of the fire-state getter (default "on_fire")
	           trap_unlisted = true, -- buildings answer unlisted names too (records calls)
	           local_alliance = 1 }  -- the player's alliance
	  unit spec: { id = 1, x = 0, z = 0, melee = false, routing = false, shattered = false,
	               men = 100, general = false, hp = 1.0 }
	Records: mock.performed = { {key=..., id=...}, ... }, mock.orders, mock.extinguished
]]

local function vec(x, z)
	local v = { x = x, z = z }
	function v:distance_xz(o)
		local dx, dz = self.x - o.x, self.z - o.z
		return math.sqrt(dx * dx + dz * dz)
	end
	v.distance = v.distance_xz
	function v:get_x() return self.x end
	function v:get_z() return self.z end
	return v
end
mock.vec = vec
function v(x, y, z)  -- CA's battle vector constructor (2D in tests: x, z)
	if z == nil then
		return vec(x, y)
	end
	return vec(x, z)
end

local function list(items)
	local l = { items = items }
	function l:count() return #self.items end
	function l:item(i) return self.items[i] end
	return l
end

local function make_unit(spec)
	local u = { spec = spec }
	function u:position() return vec(self.spec.x, self.spec.z) end
	function u:is_in_melee() return self.spec.melee == true end
	function u:is_routing() return self.spec.routing == true end
	function u:is_shattered() return self.spec.shattered == true end
	function u:number_of_men_alive()
		if self.spec.men == nil then return 100 end
		return self.spec.men
	end
	function u:unique_ui_id() return self.spec.id end
	function u:is_commanding_unit() return self.spec.general == true end
	function u:unary_hitpoints()
		if self.spec.hp == nil then return 1.0 end
		return self.spec.hp
	end
	function u:name() return "unit_" .. tostring(self.spec.id) end
	function u:unit_class()
		if self.spec.general then return "com" end
		return self.spec.class or "inf_mel"
	end
	return u
end

local function make_uc(army)
	local uc = { units = {}, army = army }
	function uc:add_units(u) table.insert(self.units, u) end
	function uc:perform_special_ability(key, u)
		if mock.fail_abilities then
			error("perform_special_ability not bound")
		end
		table.insert(mock.performed, { key = key, id = u:unique_ui_id() })
	end
	function uc:release_control() end
	function uc:take_control() end
	function uc:goto_location(pos, run)
		table.insert(mock.orders, { kind = "goto", ids = self:ids(), x = pos.x, z = pos.z })
	end
	function uc:withdraw()
		table.insert(mock.orders, { kind = "withdraw", ids = self:ids() })
	end
	function uc:ids()
		local out = {}
		for _, u in ipairs(self.units) do table.insert(out, u:unique_ui_id()) end
		return out
	end
	mock.controllers_created = mock.controllers_created + 1
	return uc
end

-- Buildings are objects whose methods live in a metatable, like the engine's userdata
-- (the fire module lists them from the metatable when no fire getter works).
-- With trap_unlisted, the building also answers names its metatable does not list, like a
-- native binding that is not listed: calling one is recorded in mock.unlisted_calls (in the
-- game such a call can crash the process past pcall, so the mod must never make it).
local function make_building(spec, no_api, getter, trap_unlisted)
	local methods = {}
	function methods:central_position() return vec(self.spec.x, self.spec.z) end
	function methods:position() return vec(self.spec.x, self.spec.z) end
	if not no_api then
		methods[getter or "on_fire"] = function(self) return self.spec.fire == true end
		function methods:change_on_fire(value)
			self.spec.fire = value
			table.insert(mock.extinguished, self.spec)
		end
	end
	if trap_unlisted then
		local mt = {}
		for k, v in pairs(methods) do mt[k] = v end
		mt.__index = function(_, k)
			if methods[k] then return methods[k] end
			return function() table.insert(mock.unlisted_calls, k) return true end
		end
		return setmetatable({ spec = spec }, mt)
	end
	return setmetatable({ spec = spec }, { __index = methods })
end

function mock.battle(spec)
	mock.performed, mock.orders, mock.extinguished, mock.unlisted_calls = {}, {}, {}, {}
	mock.controllers_created = 0
	mock.fail_abilities = spec.fail_abilities
	local alliances = {}
	mock.units_by_id = {}
	for a, aspec in ipairs(spec.alliances or {}) do
		local armies = {}
		for _, rspec in ipairs(aspec.armies or {}) do
			local units = {}
			for _, us in ipairs(rspec.units or {}) do
				local u = make_unit(us)
				table.insert(units, u)
				mock.units_by_id[us.id] = u
			end
			local army = { spec = rspec, unit_list = list(units) }
			function army:units() return self.unit_list end
			function army:create_unit_controller() return make_uc(self) end
			function army:is_commander_alive() return self.spec.commander_alive ~= false end
			function army:count() return #self.unit_list.items end
			table.insert(armies, army)
		end
		local alliance = { army_list = list(armies) }
		function alliance:armies() return self.army_list end
		table.insert(alliances, alliance)
	end
	local buildings = {}
	for _, bs in ipairs(spec.buildings or {}) do
		table.insert(buildings, make_building(bs, spec.no_fire_api, spec.fire_getter, spec.trap_unlisted))
	end
	local bm = get_bm()
	bm._alliances = list(alliances)
	bm._buildings = list(buildings)
	function bm:alliances() return self._alliances end
	function bm:buildings() return self._buildings end
	bm._local_alliance = spec.local_alliance or 1
	function bm:local_alliance() return self._local_alliance end
end

function mock.performed_by(key)
	local ids = {}
	for _, p in ipairs(mock.performed) do
		if p.key == key then ids[p.id] = (ids[p.id] or 0) + 1 end
	end
	return ids
end

function mock.count(t)
	local n = 0
	for _ in pairs(t) do n = n + 1 end
	return n
end
