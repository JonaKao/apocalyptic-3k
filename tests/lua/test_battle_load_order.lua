-- The battle files must work whatever order CA's loader uses (core:load_mods order is
-- engine code and unverified): load them in reverse order and check the fire scan runs.

TEST_MODE = "battle"

test("battle modules start and work when files load in reverse order", function()
	apoc3k.battle, apoc3k.fire = nil, nil
	load_file("script/battle/mod/apocalyptic_battle.lua")
	load_file("script/battle/mod/apoc3k_battle_fire.lua")
	load_file("script/battle/mod/apoc3k_battle_common.lua")
	mock.battle({ alliances = { { armies = { { units = { { id = 1, x = 5, z = 0 } } } } } },
	              buildings = { { x = 0, z = 0, fire = true } } })
	mock.advance(apoc3k.cfg("fire.scan_interval_ms"))
	assert_eq(mock.performed_by("apoc3k_ability_fire_containment")[1], 1)
	for _, l in ipairs(mock.log) do
		assert_true(string.find(l, "ERROR", 1, true) == nil, "no errors: " .. l)
	end
end)

test("modules start only once even if the entry file loads twice", function()
	load_file("script/battle/mod/apoc3k_battle_common.lua")
	load_file("script/battle/mod/apoc3k_battle_fire.lua")
	load_file("script/battle/mod/apocalyptic_battle.lua")
	load_file("script/battle/mod/apocalyptic_battle.lua")
	mock.advance(1)
	local n = 0
	for _, name in ipairs(mock.timer_names()) do
		if name == "apoc3k_fire_scan" then n = n + 1 end
	end
	assert_eq(n, 1)
end)
