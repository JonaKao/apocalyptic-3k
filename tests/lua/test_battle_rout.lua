-- Module 4: lethal rout pursuits (script/battle/mod/apoc3k_battle_rout.lua).

TEST_MODE = "battle"
require_mod("script/battle/mod/apoc3k_battle_common.lua")
require_mod("script/battle/mod/apoc3k_battle_rout.lua")

local SLAUGHTER = "apoc3k_ability_rout_slaughter"

local function battle(mine, theirs)
	mock.battle({ alliances = { { armies = { { units = mine } } }, { armies = { { units = theirs } } } } })
end

local function scan()
	mock.performed = {}
	apoc3k.rout.scan()
end

function setup()
	mock.log = {}
end

test("rout scan runs on the configured 0.5 s timer", function()
	apoc3k.rout.start()
	local found
	for _, t in ipairs(mock.timers) do
		if t.name == "apoc3k_rout_scan" then found = t end
	end
	assert_true(found ~= nil, "timer registered")
	assert_eq(found.interval, apoc3k.cfg("rout.scan_interval_ms"))
	assert_eq(found.interval, 500)
end)

test("routing unit with an enemy within 20 m is slaughtered", function()
	local r = apoc3k.cfg("rout.pursuit_radius")
	battle({ { id = 1, x = 0, z = 0, routing = true } }, { { id = 2, x = r - 0.5, z = 0 } })
	scan()
	assert_eq(mock.performed_by(SLAUGHTER)[1], 1)
end)

test("enemy just beyond the pursuit radius does not count", function()
	local r = apoc3k.cfg("rout.pursuit_radius")
	battle({ { id = 1, x = 0, z = 0, routing = true } }, { { id = 2, x = r + 0.5, z = 0 } })
	scan()
	assert_eq(#mock.performed, 0)
end)

test("nearby friends do not count as pursuers", function()
	battle({ { id = 1, x = 0, z = 0, routing = true }, { id = 3, x = 2, z = 0 } }, { { id = 2, x = 500, z = 0 } })
	scan()
	assert_eq(#mock.performed, 0)
end)

test("units that are not routing are never slaughtered", function()
	battle({ { id = 1, x = 0, z = 0 } }, { { id = 2, x = 1, z = 0 } })
	scan()
	assert_eq(#mock.performed, 0)
end)

test("shattered or dead units are ignored, and routing enemies do not pursue", function()
	battle({ { id = 1, x = 0, z = 0, routing = true, shattered = true }, { id = 3, x = 0, z = 0, routing = true, men = 0 },
	         { id = 4, x = 100, z = 0, routing = true } },
	       { { id = 2, x = 1, z = 0 }, { id = 5, x = 101, z = 0, routing = true } })
	scan()
	assert_eq(#mock.performed, 0)
end)

test("pursuer across a grid-cell boundary is found", function()
	local cell = apoc3k.cfg("rout.grid_cell")
	battle({ { id = 1, x = cell - 1, z = cell - 1, routing = true } }, { { id = 2, x = cell + 1, z = cell + 1 } })
	scan()
	assert_eq(mock.performed_by(SLAUGHTER)[1], 1)
end)

test("works for both sides and many units", function()
	local mine, theirs = {}, {}
	for i = 1, 30 do
		table.insert(mine, { id = i, x = i * 50, z = 0, routing = (i % 2 == 0) })
		table.insert(theirs, { id = 100 + i, x = i * 50 + 5, z = 0, routing = (i % 3 == 0) })
	end
	battle(mine, theirs)
	scan()
	local hits = mock.performed_by(SLAUGHTER)
	-- my routing units 2,4,..,30 each have an enemy 5 m away that is not routing unless 100+i with i%3==0
	for i = 2, 30, 2 do
		local enemy_routing = (i % 3 == 0)
		local near_other = false
		if enemy_routing then
			assert_eq(hits[i], nil, "unit " .. i .. " has only a routing enemy nearby")
		else
			assert_eq(hits[i], 1, "unit " .. i)
		end
	end
	-- their routing units 103, 106, ... have my unit 5 m away (not routing if i odd)
	for i = 3, 30, 3 do
		local my_routing = (i % 2 == 0)
		if not my_routing then
			assert_eq(hits[100 + i], 1, "enemy unit " .. (100 + i))
		end
	end
end)

test("grid size must cover the pursuit radius", function()
	assert_true(apoc3k.cfg("rout.grid_cell") >= apoc3k.cfg("rout.pursuit_radius"))
end)
