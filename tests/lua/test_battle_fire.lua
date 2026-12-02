-- Module 2: fire shock + active troop containment (script/battle/mod/apoc3k_battle_fire.lua).

TEST_MODE = "battle"
require_mod("script/battle/mod/apoc3k_battle_common.lua")
require_mod("script/battle/mod/apoc3k_battle_fire.lua")
require_mod("script/battle/mod/apocalyptic_battle.lua")

local CONTAIN = "apoc3k_ability_fire_containment"
local SHOCK = "apoc3k_ability_fire_shock"

local function cfg(p) return apoc3k.cfg(p) end

local function battle(units, buildings, extra)
	local spec = { alliances = { { armies = { { units = units } } },
	                             { armies = { { units = {} } } } },
	               buildings = buildings or { { x = 0, z = 0, fire = true } } }
	for k, v in pairs(extra or {}) do spec[k] = v end
	mock.battle(spec)
end

local function scan()
	mock.performed = {}
	mock.advance(cfg("fire.scan_interval_ms"))
end

function setup()
	mock.log = {}
end

test("fire scan runs on the configured 1.0 s timer, from the first battle tick", function()
	mock.advance(0)  -- first tick: the entry file starts the modules
	local found = false
	for _, t in ipairs(mock.timers) do
		if t.name == "apoc3k_fire_scan" then
			found = true
			assert_eq(t.interval, cfg("fire.scan_interval_ms"))
			assert_eq(t.interval, 1000)
		end
	end
	assert_true(found, "fire scan timer registered on the first tick")
end)

test("idle unit within the containment radius contains the fire", function()
	local r = cfg("fire.containment_radius")
	battle({ { id = 1, x = r - 1, z = 0 } })
	scan()
	assert_eq(mock.performed_by(CONTAIN)[1], 1)
end)

test("unit just outside the containment radius does nothing", function()
	local r = cfg("fire.containment_radius")
	battle({ { id = 1, x = r + 0.5, z = 0 } })
	scan()
	assert_eq(mock.count(mock.performed_by(CONTAIN)), 0)
	assert_eq(mock.count(mock.performed_by(SHOCK)), 0)
end)

test("unit in melee never contains (combat lockout)", function()
	battle({ { id = 1, x = 15, z = 0, melee = true } })
	scan()
	assert_eq(mock.performed_by(CONTAIN)[1], nil)
end)

test("routing unit never contains", function()
	battle({ { id = 1, x = 15, z = 0, routing = true } })
	scan()
	assert_eq(mock.performed_by(CONTAIN)[1], nil)
end)

test("containment stops the scan after the unit enters melee", function()
	battle({ { id = 1, x = 10, z = 0 } })
	scan()
	assert_eq(mock.performed_by(CONTAIN)[1], 1)
	mock.units_by_id[1].spec.melee = true
	scan()
	assert_eq(mock.performed_by(CONTAIN)[1], nil, "not re-applied once in melee")
end)

test("unit in melee inside the flames gets the fire shock", function()
	battle({ { id = 1, x = cfg("fire.shock_radius") - 1, z = 0, melee = true } })
	scan()
	assert_eq(mock.performed_by(SHOCK)[1], 1)
end)

test("containing unit inside the flames is spared the shock", function()
	battle({ { id = 1, x = cfg("fire.shock_radius") - 1, z = 0 } })
	scan()
	assert_eq(mock.performed_by(CONTAIN)[1], 1)
	assert_eq(mock.performed_by(SHOCK)[1], nil)
end)

test("buildings that are not burning are ignored", function()
	battle({ { id = 1, x = 5, z = 0 } }, { { x = 0, z = 0, fire = false } })
	scan()
	assert_eq(#mock.performed, 0)
end)

test("dead or shattered units are ignored", function()
	battle({ { id = 1, x = 5, z = 0, men = 0 }, { id = 2, x = 5, z = 0, shattered = true } })
	scan()
	assert_eq(#mock.performed, 0)
end)

test("nearest of several fires counts", function()
	battle({ { id = 1, x = 100, z = 0 } }, { { x = 0, z = 0, fire = true }, { x = 110, z = 0, fire = true } })
	scan()
	assert_eq(mock.performed_by(CONTAIN)[1], 1)
end)

test("enough units containing long enough put a building out", function()
	local n = cfg("fire.extinguish_min_units")
	local units = {}
	for i = 1, n do table.insert(units, { id = i, x = 10, z = i }) end
	battle(units)
	local scans = math.ceil(cfg("fire.extinguish_after_s") * 1000 / cfg("fire.scan_interval_ms"))
	for i = 1, scans - 1 do scan() end
	assert_eq(#mock.extinguished, 0, "not yet")
	scan()
	assert_eq(#mock.extinguished, 1, "extinguished after the configured time")
	assert_true(string.find(table.concat(mock.log, "\n"), "extinguished", 1, true) ~= nil, "logged")
end)

test("too few units never put a building out", function()
	local n = cfg("fire.extinguish_min_units")
	local units = {}
	for i = 1, n - 1 do table.insert(units, { id = i, x = 10, z = i }) end
	battle(units)
	for i = 1, 100 do scan() end
	assert_eq(#mock.extinguished, 0)
end)

test("containment time resets when the units leave", function()
	local n = cfg("fire.extinguish_min_units")
	local units = {}
	for i = 1, n do table.insert(units, { id = i, x = 10, z = i }) end
	battle(units)
	local scans = math.ceil(cfg("fire.extinguish_after_s") * 1000 / cfg("fire.scan_interval_ms"))
	for i = 1, scans - 1 do scan() end
	mock.units_by_id[1].spec.melee = true
	scan()
	mock.units_by_id[1].spec.melee = false
	for i = 1, scans - 1 do scan() end
	assert_eq(#mock.extinguished, 0, "timer restarted")
end)

test("without a building fire API the module logs once and does nothing", function()
	battle({ { id = 1, x = 5, z = 0 } }, nil, { no_fire_api = true })
	scan()
	scan()
	assert_eq(#mock.performed, 0)
	local n = 0
	for _, l in ipairs(mock.log) do
		if string.find(l, "building fire state", 1, true) then n = n + 1 end
	end
	assert_eq(n, 1, "one explanatory log line")
end)

test("the fire state is read through burning when on_fire does not exist", function()
	battle({ { id = 1, x = 5, z = 0 } }, nil, { fire_getter = "burning" })
	scan()
	assert_eq(#mock.performed, 1, "containment ability performed")
	assert_eq(mock.performed[1].key, CONTAIN)
end)

test("buildings that are not burning are ignored with the alternative getter too", function()
	battle({ { id = 1, x = 5, z = 0 } }, { { x = 0, z = 0, fire = false } }, { fire_getter = "IsOnFire" })
	scan()
	assert_eq(#mock.performed, 0)
end)

test("a fire getter the building's metatable does not list is never called (crash 2026-12-02)", function()
	battle({ { id = 1, x = 5, z = 0 } }, nil, { no_fire_api = true, trap_unlisted = true })
	scan()
	scan()
	assert_eq(#mock.unlisted_calls, 0, "unlisted engine names called: " .. table.concat(mock.unlisted_calls, ", "))
	assert_eq(#mock.performed, 0)
end)

test("a listed getter is still used when unlisted names would answer too", function()
	battle({ { id = 1, x = 5, z = 0 } }, nil, { fire_getter = "IsOnFire", trap_unlisted = true })
	scan()
	assert_eq(#mock.unlisted_calls, 0, "unlisted engine names called: " .. table.concat(mock.unlisted_calls, ", "))
	assert_eq(#mock.performed, 1, "containment ability performed")
end)

test("a building of another type that does not list the getter is skipped, not called", function()
	battle({ { id = 1, x = 5, z = 0 } }, { { x = 0, z = 0, fire = true }, { x = 50, z = 0, fire = true } },
		{ trap_unlisted = true })
	-- building 2 is a different engine type: its metatable lists no fire getter
	local b2 = get_bm():buildings():item(2)
	local methods = { central_position = function(self) return getmetatable(b2).__real.central_position(self) end }
	local mt = { central_position = methods.central_position,
		__index = function(_, k)
			if methods[k] then return methods[k] end
			return function() table.insert(mock.unlisted_calls, k) return true end
		end, __real = getmetatable(b2) }
	setmetatable(b2, mt)
	scan()
	assert_eq(#mock.unlisted_calls, 0, "unlisted engine names called: " .. table.concat(mock.unlisted_calls, ", "))
	assert_eq(#mock.performed, 1, "building 1 still burns and is contained")
end)

test("without any fire getter the log lists the building's script methods once", function()
	battle({ { id = 1, x = 5, z = 0 } }, nil, { no_fire_api = true })
	scan()
	scan()
	local n = 0
	for _, l in ipairs(mock.log) do
		if string.find(l, "building script methods", 1, true) and string.find(l, "central_position", 1, true)
			and string.find(l, "position", 1, true) then
			n = n + 1
		end
	end
	assert_eq(n, 1, "one line listing the building's methods")
end)

test("a failing ability call is logged once per ability and never crashes the scan", function()
	battle({ { id = 1, x = 5, z = 0 }, { id = 2, x = 6, z = 0 } }, nil, { fail_abilities = true })
	scan()
	scan()
	local n = 0
	for _, l in ipairs(mock.log) do
		if string.find(l, CONTAIN, 1, true) and string.find(l, "failed", 1, true) then n = n + 1 end
	end
	assert_eq(n, 1)
end)

test("one unit controller per unit, reused across scans", function()
	battle({ { id = 1, x = 5, z = 0 } })
	scan()
	scan()
	scan()
	assert_eq(mock.controllers_created, 1)
end)
