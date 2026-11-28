-- Module 5 (decapitation shock) and AI-4 (AI general retreat):
-- script/battle/mod/apoc3k_battle_command.lua

TEST_MODE = "battle"
require_mod("script/battle/mod/apoc3k_battle_common.lua")
require_mod("script/battle/mod/apoc3k_battle_command.lua")

local COLLAPSE = "apoc3k_ability_command_collapse"

-- an army of 3 generals, each followed by 6 units: ids g*10 (general) and g*10+1..6
local function army(base, x, extra)
	local units = {}
	for g = 1, 3 do
		table.insert(units, { id = base + g * 10, x = x, z = g * 30, general = true })
		for k = 1, 6 do
			table.insert(units, { id = base + g * 10 + k, x = x + k * 3, z = g * 30 })
		end
	end
	for _, u in ipairs(extra or {}) do table.insert(units, u) end
	return { units = units }
end

local function battle(local_alliance)
	mock.battle({ alliances = { { armies = { army(0, 0) } }, { armies = { army(100, 300) } } },
	              local_alliance = local_alliance or 1 })
	apoc3k.command.init()
end

local function scan()
	mock.performed = {}
	apoc3k.command.scan()
end

function setup()
	mock.log = {}
end

test("retinue map: each general owns the 6 units after him", function()
	battle()
	local map = apoc3k.command.retinues
	assert_eq(#map[20].units, 6)
	for k = 1, 6 do
		assert_eq(map[20].units[k].id, 20 + k)
	end
	assert_eq(#map[130].units, 6)
	local found = false
	for _, l in ipairs(mock.log) do
		if string.find(l, "retinues", 1, true) then found = true end
	end
	assert_true(found, "mapping logged for in-game verification")
end)

test("general's death collapses exactly his retinue, once", function()
	battle()
	scan()
	assert_eq(#mock.performed, 0)
	mock.units_by_id[20].spec.men = 0
	scan()
	local hits = mock.performed_by(COLLAPSE)
	assert_eq(mock.count(hits), 6)
	for k = 1, 6 do assert_eq(hits[20 + k], 1) end
	assert_eq(hits[11], nil, "other retinue untouched")
	scan()
	assert_eq(#mock.performed, 0, "applied only once (the ability lasts 60 s)")
end)

test("a shattered general also collapses his retinue", function()
	battle()
	mock.units_by_id[130].spec.shattered = true
	scan()
	assert_eq(mock.count(mock.performed_by(COLLAPSE)), 6)
end)

test("a routing (not shattered) general does not trigger it", function()
	battle()
	mock.units_by_id[30].spec.routing = true
	scan()
	assert_eq(#mock.performed, 0)
end)

test("dead retinue units are skipped", function()
	battle()
	mock.units_by_id[21].spec.men = 0
	mock.units_by_id[20].spec.men = 0
	scan()
	assert_eq(mock.count(mock.performed_by(COLLAPSE)), 5)
end)

test("retinue size comes from config and stops at the next general", function()
	mock.battle({ alliances = { { armies = { { units = {
		{ id = 1, general = true, x = 0, z = 0 }, { id = 2, x = 0, z = 0 }, { id = 3, general = true, x = 0, z = 0 },
		{ id = 4, x = 0, z = 0 } } } } } } })
	apoc3k.command.init()
	assert_eq(#apoc3k.command.retinues[1].units, 1)
	assert_eq(#apoc3k.command.retinues[3].units, 1)
	assert_true(apoc3k.cfg("decapitation.retinue_size") == 6)
end)

test("army without generals: no crash, nothing applied", function()
	mock.battle({ alliances = { { armies = { { units = { { id = 1, x = 0, z = 0 }, { id = 2, x = 0, z = 0 } } } } } } })
	apoc3k.command.init()
	scan()
	assert_eq(#mock.performed, 0)
end)

test("AI general below 35% hp is ordered back toward his rear, once", function()
	battle(1)
	mock.units_by_id[120].spec.hp = apoc3k.cfg("ai.general_retreat_hp") - 0.01
	scan()
	assert_eq(#mock.orders, 1)
	local o = mock.orders[1]
	assert_eq(o.kind, "goto")
	assert_eq(o.ids[1], 120)
	assert_true(o.x > 300, "moved away from the enemy (enemy is at x=0, he is at x=300)")
	scan()
	assert_eq(#mock.orders, 1, "not re-ordered every scan")
end)

test("AI general at or above the threshold is left alone", function()
	battle(1)
	mock.units_by_id[120].spec.hp = apoc3k.cfg("ai.general_retreat_hp") + 0.01
	scan()
	assert_eq(#mock.orders, 0)
end)

test("the player's generals are never ordered", function()
	battle(1)
	mock.units_by_id[20].spec.hp = 0.1
	scan()
	assert_eq(#mock.orders, 0)
end)

test("a routing AI general is not given orders", function()
	battle(1)
	mock.units_by_id[120].spec.hp = 0.1
	mock.units_by_id[120].spec.routing = true
	scan()
	assert_eq(#mock.orders, 0)
end)

test("the retreat order is released back to the AI after the hold time", function()
	battle(1)
	mock.units_by_id[120].spec.hp = 0.1
	scan()
	local released = false
	local hold = apoc3k.cfg("ai.general_retreat_hold_s") * 1000
	mock.advance(hold - 1)
	for _, name in ipairs(mock.timer_names()) do
		if string.find(name, "apoc3k_general_release", 1, true) then released = true end
	end
	assert_true(released, "release still pending before the hold time")
	mock.advance(2)
	for _, name in ipairs(mock.timer_names()) do
		assert_true(string.find(name, "apoc3k_general_release", 1, true) == nil, "released")
	end
end)

test("command scan runs on its configured timer", function()
	apoc3k.command.start()
	local found
	for _, t in ipairs(mock.timers) do
		if t.name == "apoc3k_command_scan" then found = t end
	end
	assert_true(found ~= nil)
	assert_eq(found.interval, apoc3k.cfg("ai.general_scan_interval_ms"))
end)
