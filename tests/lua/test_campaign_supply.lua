-- Module 7 / AI-2: supply-line interdiction (script/campaign/mod/apoc3k_campaign_supply.lua).

TEST_MODE = "campaign"
require_mod("script/campaign/mod/apoc3k_campaign_common.lua")
require_mod("script/campaign/mod/apoc3k_campaign_supply.lua")
require_mod("script/campaign/mod/apoc3k_campaign_devastation.lua")
require_mod("script/campaign/mod/apoc3k_campaign_fervour.lua")
require_mod("script/campaign/mod/apoc3k_campaign_guardrails.lua")
require_mod("script/campaign/mod/apocalyptic_campaign.lua")

local HUMAN = "apoc3k_bundle_supply_line_severed_human"
local AI = "apoc3k_bundle_supply_line_severed_ai"

function setup()
	mock.log = {}
end

-- A line of regions:  home(f1) - n1(neutral) - e1(f2, enemy) - e2(f2) ; side road n1 - n2 - e2
local function map(extra)
	local spec = {
		factions = { { key = "f1", human = true, war = { "f2" } }, { key = "f2", war = { "f1" } },
		             { key = "f3" }, { key = "f4", allies = { "f1" } } },
		regions = {
			{ key = "home", owner = "f1", adj = { "n1" }, x = 0, y = 0 },
			{ key = "n1", owner = "f3", adj = { "home", "e1", "n2" }, x = 100, y = 0 },
			{ key = "n2", owner = "f3", adj = { "n1", "e2" }, x = 200, y = 100 },
			{ key = "e1", owner = "f2", adj = { "n1", "e2" }, x = 200, y = 0 },
			{ key = "e2", owner = "f2", adj = { "e1", "n2" }, x = 300, y = 0 },
		},
		forces = { { cqi = 1, faction = "f1", region = "e2", x = 300, y = 10 } },
	}
	for k, v in pairs(extra or {}) do spec[k] = v end
	return mock.campaign(spec)
end

local function eval(cqi)
	return apoc3k.supply.evaluate(mock.force(cqi))
end

test("army with an open road home is not encircled", function()
	map()
	local s = eval(1)
	assert_eq(s.encircled, false)
	assert_eq(mock.force(1).bundles[HUMAN], nil)
end)

test("army whose every road crosses enemy land is encircled and gets the human bundle", function()
	map({ regions = {
		{ key = "home", owner = "f1", adj = { "e1" }, x = 0, y = 0 },
		{ key = "e1", owner = "f2", adj = { "home", "e2" }, x = 100, y = 0 },
		{ key = "e2", owner = "f2", adj = { "e1" }, x = 200, y = 0 } } })
	local s = eval(1)
	assert_eq(s.encircled, true)
	assert_eq(mock.force(1).bundles[HUMAN], 0, "applied until removed")
end)

test("an enemy army in the only neutral region blocks the road", function()
	map({ regions = {
		{ key = "home", owner = "f1", adj = { "n1" }, x = 0, y = 0 },
		{ key = "n1", owner = "f3", adj = { "home", "e2" }, x = 100, y = 0 },
		{ key = "e2", owner = "f2", adj = { "n1" }, x = 200, y = 0 } },
		forces = { { cqi = 1, faction = "f1", region = "e2", x = 200, y = 10 },
		           { cqi = 2, faction = "f2", region = "n1", x = 100, y = 50 } } })
	assert_eq(eval(1).encircled, true)
end)

test("an allied region is a valid supply source", function()
	map({ regions = {
		{ key = "ally", owner = "f4", adj = { "e2" }, x = 250, y = 0 },
		{ key = "e2", owner = "f2", adj = { "ally" }, x = 300, y = 0 } } })
	assert_eq(eval(1).encircled, false)
end)

test("army in its own territory far from its city is still severed by an enemy on the line", function()
	local p = apoc3k.cfg("interdiction.city_proximity")
	map({ regions = {
		{ key = "home", owner = "f1", adj = {}, x = 0, y = 0 } },
		forces = { { cqi = 1, faction = "f1", region = "home", x = p * 6, y = 0 },
		           { cqi = 2, faction = "f2", region = "home", x = p * 3, y = 1 } } })
	local s = eval(1)
	assert_eq(s.encircled, false, "own region is a supply source")
	assert_eq(s.severed, true, "only city proximity exempts from the corridor check")
end)

test("an army sailing away loses the bundle", function()
	map({ forces = { { cqi = 1, faction = "f1", region = "e2", x = 300, y = 10 },
	                 { cqi = 2, faction = "f2", region = "e1", x = 250, y = 15 } } })
	eval(1)
	assert_eq(mock.force(1).bundles[HUMAN], 0)
	mock.c.forces[1].spec.region = nil  -- at sea
	assert_eq(eval(1), nil)
	assert_eq(mock.force(1).bundles[HUMAN], nil)
end)

test("army next to its own city is never cut off", function()
	map({ forces = { { cqi = 1, faction = "f1", region = "home", x = 0, y = 0 },
	                 { cqi = 2, faction = "f2", region = "home", x = 1, y = 1 } } })
	local s = eval(1)
	assert_eq(s.encircled, false)
	assert_eq(s.severed, false)
end)

test("enemy army on the line to the nearest friendly settlement severs the supply line", function()
	-- army at (300,10) in e2, nearest friendly settlement home (0,0); enemy at (150, 5)
	map({ forces = { { cqi = 1, faction = "f1", region = "e2", x = 300, y = 10 },
	                 { cqi = 2, faction = "f2", region = "e1", x = 250, y = 15 } } })
	local s = eval(1)
	assert_eq(s.severed, true)
	assert_eq(mock.force(1).bundles[HUMAN], 0)
end)

test("enemy army far from the line does not sever it", function()
	local r = apoc3k.cfg("interdiction.corridor_radius")
	map({ forces = { { cqi = 1, faction = "f1", region = "e2", x = 300, y = 10 },
	                 { cqi = 2, faction = "f2", region = "e1", x = 250, y = 10 + r + 20 } } })
	assert_eq(eval(1).severed, false)
end)

test("enemy behind the army (beyond the segment end) does not sever it", function()
	local r = apoc3k.cfg("interdiction.corridor_radius")
	map({ forces = { { cqi = 1, faction = "f1", region = "e2", x = 300, y = 0 },
	                 { cqi = 2, faction = "f2", region = "e2", x = 300 + r + 5, y = 0 } } })
	assert_eq(eval(1).severed, false)
end)

test("army close to a friendly settlement cannot be severed", function()
	local p = apoc3k.cfg("interdiction.city_proximity")
	map({ forces = { { cqi = 1, faction = "f1", region = "n1", x = p - 1, y = 0 },
	                 { cqi = 2, faction = "f2", region = "n1", x = (p - 1) / 2, y = 0 } } })
	assert_eq(eval(1).severed, false)
end)

test("enemies outside the search radius are ignored", function()
	local s = apoc3k.cfg("interdiction.enemy_search_radius")
	map({ forces = { { cqi = 1, faction = "f1", region = "e2", x = s + 400, y = 0 },
	                 { cqi = 2, faction = "f2", region = "e1", x = 200, y = 0 } } })
	-- enemy sits on the line home(0,0) -> army, but far from the army
	assert_eq(eval(1).severed, false)
end)

test("AI armies get the softer AI bundle (AI-2)", function()
	map({ factions = { { key = "f1", human = false, war = { "f2" } }, { key = "f2", war = { "f1" } }, { key = "f3" } },
	      forces = { { cqi = 1, faction = "f1", region = "e2", x = 300, y = 10 },
	                 { cqi = 2, faction = "f2", region = "e1", x = 250, y = 15 } } })
	eval(1)
	assert_eq(mock.force(1).bundles[AI], 0)
	assert_eq(mock.force(1).bundles[HUMAN], nil)
end)

test("the bundle is removed once the supply line is restored", function()
	map({ forces = { { cqi = 1, faction = "f1", region = "e2", x = 300, y = 10 },
	                 { cqi = 2, faction = "f2", region = "e1", x = 250, y = 15 } } })
	eval(1)
	assert_eq(mock.force(1).bundles[HUMAN], 0)
	mock.c.forces[2].spec.x, mock.c.forces[2].spec.y = 900, 900
	eval(1)
	assert_eq(mock.force(1).bundles[HUMAN], nil)
end)

test("the bundle is not re-applied every check", function()
	map({ forces = { { cqi = 1, faction = "f1", region = "e2", x = 300, y = 10 },
	                 { cqi = 2, faction = "f2", region = "e1", x = 250, y = 15 } } })
	eval(1)
	eval(1)
	local applies = 0
	for _, l in ipairs(mock.force_bundle_log) do
		if l.op == "apply" then applies = applies + 1 end
	end
	assert_eq(applies, 1)
end)

test("garrisons, generalless forces and armies at sea are skipped", function()
	map({ forces = { { cqi = 1, faction = "f1", region = "e2", citizenry = true },
	                 { cqi = 3, faction = "f1", region = "e2", general = false },
	                 { cqi = 4, faction = "f1", x = 5, y = 5 } } })
	assert_eq(eval(1), nil)
	assert_eq(eval(3), nil)
	assert_eq(eval(4), nil)
end)

test("BFS node cap: an unfinished search never marks an army encircled", function()
	local regions = { { key = "home", owner = "f1", adj = {}, x = 0, y = 0 } }
	local prev = "e2"
	local chain = { { key = "e2", owner = "f3", adj = { "c1" }, x = 300, y = 0 } }
	local n = apoc3k.cfg("interdiction.bfs_max_nodes") + 5
	for i = 1, n do
		table.insert(chain, { key = "c" .. i, owner = "f3", adj = { (i == n) and "c1" or ("c" .. (i + 1)) }, x = 0, y = 0 })
	end
	for _, r in ipairs(chain) do table.insert(regions, r) end
	map({ regions = regions })
	assert_eq(eval(1).encircled, false)
end)

test("listeners: CharacterTurnStart and CharacterFinishedMovingEvent both evaluate the army", function()
	apocalyptic_campaign()
	map({ forces = { { cqi = 1, faction = "f1", region = "e2", x = 300, y = 10 },
	                 { cqi = 2, faction = "f2", region = "e1", x = 250, y = 15 } } })
	assert_true(mock.count_listeners("CharacterTurnStart") >= 1)
	assert_true(mock.count_listeners("CharacterFinishedMovingEvent") >= 1)
	mock.event("CharacterFinishedMovingEvent", mock.character_context(1))
	assert_eq(mock.force(1).bundles[HUMAN], 0)
	mock.c.forces[2].spec.x = 900
	mock.event("CharacterTurnStart", mock.character_context(1))
	assert_eq(mock.force(1).bundles[HUMAN], nil)
end)

test("a character without an army is ignored by the listeners", function()
	apocalyptic_campaign()
	map({ forces = { { cqi = 1, faction = "f1", region = "e2", general = false } } })
	mock.event("CharacterTurnStart", mock.character_context(1))
	for _, l in ipairs(mock.log) do
		assert_true(string.find(l, "ERROR", 1, true) == nil, l)
	end
end)

test("the campaign entry point registers its listeners only once", function()
	apocalyptic_campaign()
	apocalyptic_campaign()
	assert_eq(mock.count_listeners("CharacterTurnStart"), 1)
end)
