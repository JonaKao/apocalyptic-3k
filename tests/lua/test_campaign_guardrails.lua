-- AI-3: campaign AI winter and fervour guardrails (script/campaign/mod/apoc3k_campaign_guardrails.lua).

TEST_MODE = "campaign"
require_mod("script/campaign/mod/apoc3k_campaign_common.lua")
require_mod("script/campaign/mod/apoc3k_campaign_supply.lua")
require_mod("script/campaign/mod/apoc3k_campaign_devastation.lua")
require_mod("script/campaign/mod/apoc3k_campaign_fervour.lua")
require_mod("script/campaign/mod/apoc3k_campaign_guardrails.lua")
require_mod("script/campaign/mod/apocalyptic_campaign.lua")

local YT = "3k_main_subculture_yellow_turban"
local CAMP = "MILITARY_FORCE_ACTIVE_STANCE_TYPE_SET_CAMP"

function setup()
	mock.log = {}
end

local function cfg(p) return apoc3k.cfg(p) end

-- AI faction f1 army in enemy region e1; friendly settlement "home" at (0, 0)
local function world(opts)
	opts = opts or {}
	mock.campaign({
		season = opts.season or "season_winter",
		factions = { { key = "f1", human = opts.human == true, subculture = opts.subculture or "3k_main_chinese", war = { "f2" } },
		             { key = "f2", war = { "f1" } } },
		regions = opts.regions or {
			{ key = "home", owner = opts.no_home and "f2" or "f1", adj = { "e1" }, x = 0, y = 0, fervour = 0 },
			{ key = "e1", owner = "f2", adj = { "home", "e2", "e3" }, x = 100, y = 0, fervour = opts.fervour or 10 },
			{ key = "e2", owner = "f2", adj = { "e1" }, x = 200, y = 50, fervour = 60 },
			{ key = "e3", owner = "f2", adj = { "e1" }, x = 200, y = -50, fervour = 90 },
		},
		forces = opts.forces or {
			{ cqi = 1, faction = "f1", region = opts.region or "e1", x = 100, y = 0, morale = opts.morale or 20,
			  besieging = opts.besieging, units = { 100, 100, 100, 100 } },
		},
	})
end

local function run(faction)
	apoc3k.guardrails.on_faction_turn_start(mock.faction_context(faction or "f1"))
end

test("AI army in hostile land in winter with low supplies marches home", function()
	world({ morale = cfg("ai.winter_supply_threshold") - 1 })
	run()
	assert_eq(#mock.moves, 1)
	assert_eq(mock.moves[1].cqi, 1)
	assert_eq(mock.moves[1].x, 0)
	assert_eq(mock.moves[1].y, 0)
end)

test("supplies at the threshold: no action", function()
	world({ morale = cfg("ai.winter_supply_threshold") })
	run()
	assert_eq(#mock.moves + #mock.stances, 0)
end)

test("outside winter: no action", function()
	world({ season = "season_autumn" })
	run()
	assert_eq(#mock.moves + #mock.stances, 0)
end)

test("in own territory: no action", function()
	world({ region = "home" })
	run()
	assert_eq(#mock.moves + #mock.stances, 0)
end)

test("human factions are never touched", function()
	world({ human = true })
	run()
	assert_eq(#mock.moves + #mock.stances, 0)
end)

test("an army besieging a weak garrison keeps going", function()
	world({ besieging = true, forces = {
		{ cqi = 1, faction = "f1", region = "e1", x = 100, y = 0, morale = 10, besieging = true, units = { 100, 100, 100, 100 } },
		{ cqi = 2, faction = "f2", region = "e1", x = 100, y = 0, citizenry = true, units = { 100, 100 } } } })
	run()
	assert_eq(#mock.moves + #mock.stances, 0)
end)

test("an army besieging a strong garrison falls back", function()
	world({ forces = {
		{ cqi = 1, faction = "f1", region = "e1", x = 100, y = 0, morale = 10, besieging = true, units = { 100, 100, 100, 100 } },
		{ cqi = 2, faction = "f2", region = "e1", x = 100, y = 0, citizenry = true, units = { 100, 100, 100 } } } })
	run()
	assert_eq(#mock.moves, 1)
end)

test("no friendly settlement anywhere: the army makes camp", function()
	world({ no_home = true })
	run()
	assert_eq(#mock.moves, 0)
	assert_eq(#mock.stances, 1)
	assert_eq(mock.stances[1].stance, CAMP)
end)

test("if the move order is unavailable the army makes camp, logged once", function()
	world()
	local saved = cm.modify_character
	cm.modify_character = function() return {} end  -- no walk_to
	run()
	run()
	cm.modify_character = saved
	assert_eq(#mock.stances, 1, "camp once (already camped the second time)")
	local n = 0
	for _, l in ipairs(mock.log) do
		if string.find(l, "move order", 1, true) then n = n + 1 end
	end
	assert_eq(n, 1)
end)

test("AI Yellow Turbans in low-fervour hostile land head for the highest-fervour neighbour", function()
	world({ subculture = YT, season = "season_summer", fervour = cfg("ai.yt_low_fervour") - 1,
	        morale = cfg("ai.yt_supply_threshold") - 1 })
	run()
	assert_eq(#mock.moves, 1)
	assert_eq(mock.moves[1].x, 200)
	assert_eq(mock.moves[1].y, -50, "e3 (fervour 90), not e2 (60)")
end)

test("Yellow Turbans: no action at the supply or fervour threshold", function()
	world({ subculture = YT, season = "season_summer", fervour = 10, morale = cfg("ai.yt_supply_threshold") })
	run()
	assert_eq(#mock.moves, 0)
	world({ subculture = YT, season = "season_summer", fervour = cfg("ai.yt_low_fervour"), morale = 10 })
	run()
	assert_eq(#mock.moves, 0)
end)

test("Yellow Turbans without regional fervour fall back to the winter rule only", function()
	world({ subculture = YT, morale = 10, regions = {
		{ key = "home", owner = "f1", adj = { "e1" }, x = 0, y = 0 },
		{ key = "e1", owner = "f2", adj = { "home" }, x = 100, y = 0 } } })
	run()
	assert_eq(#mock.moves, 1)
	assert_eq(mock.moves[1].x, 0)
end)

test("FactionTurnStart listener runs the guardrails", function()
	apocalyptic_campaign()
	assert_true(mock.count_listeners("FactionTurnStart") >= 1)
	world({ morale = 5 })
	mock.event("FactionTurnStart", mock.faction_context("f1"))
	assert_eq(#mock.moves, 1)
end)
