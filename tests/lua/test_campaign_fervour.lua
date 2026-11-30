-- Module 10: Yellow Turban fervour logistics (script/campaign/mod/apoc3k_campaign_fervour.lua).

TEST_MODE = "campaign"
require_mod("script/campaign/mod/apoc3k_campaign_common.lua")
require_mod("script/campaign/mod/apoc3k_campaign_supply.lua")
require_mod("script/campaign/mod/apoc3k_campaign_devastation.lua")
require_mod("script/campaign/mod/apoc3k_campaign_fervour.lua")
require_mod("script/campaign/mod/apoc3k_campaign_guardrails.lua")
require_mod("script/campaign/mod/apocalyptic_campaign.lua")

local YT = "3k_main_subculture_yellow_turban"
local function tier_key(i) return "apoc3k_bundle_fervour_tier_" .. i end

function setup()
	mock.log = {}
	apoc3k.fervour.start()  -- registers the supply hooks (normally done on the first tick)
end

-- YT faction f1 deep in enemy land: home - e1 - e2(army); n1 is a side region
local function world(fervour_e2, extra)
	local spec = {
		factions = { { key = "f1", human = true, subculture = YT, war = { "f2" } }, { key = "f2", war = { "f1" } },
		             { key = "f3", subculture = "3k_main_chinese", war = { "f2" } } },
		regions = {
			{ key = "home", owner = "f1", adj = { "e1" }, x = 0, y = 0, fervour = 100 },
			{ key = "e1", owner = "f2", adj = { "home", "e2" }, x = 100, y = 0, fervour = 10 },
			{ key = "e2", owner = "f2", adj = { "e1" }, x = 200, y = 0, fervour = fervour_e2 },
		},
		forces = { { cqi = 1, faction = "f1", region = "e2", x = 200, y = 0 } },
	}
	for k, v in pairs(extra or {}) do spec[k] = v end
	mock.campaign(spec)
end

local function tiers_on(cqi)
	local on = {}
	for i = 1, 4 do
		if mock.force(cqi).bundles[tier_key(i)] ~= nil then table.insert(on, i) end
	end
	return on
end

local function check(fervour, expected)
	world(fervour)
	apoc3k.fervour.update(mock.force(1))
	local on = tiers_on(1)
	if expected == nil then
		assert_eq(#on, 0, "fervour " .. fervour .. ": no tier")
	else
		assert_eq(#on, 1, "fervour " .. fervour .. ": exactly one tier")
		assert_eq(on[1], expected, "fervour " .. fervour)
	end
end

test("tier boundaries 49/50/64/65/79/80/94/95/100", function()
	check(49, nil)
	check(50, 1)
	check(64, 1)
	check(65, 2)
	check(79, 2)
	check(80, 3)
	check(94, 3)
	check(95, 4)
	check(100, 4)
end)

test("moving to another region swaps the tier (mutually exclusive)", function()
	world(96)
	apoc3k.fervour.update(mock.force(1))
	assert_eq(tiers_on(1)[1], 4)
	mock.region("e2").spec.fervour = 66
	apoc3k.fervour.update(mock.force(1))
	local on = tiers_on(1)
	assert_eq(#on, 1)
	assert_eq(on[1], 2)
end)

test("Devastated Land caps the tier at 1", function()
	world(99)
	mock.region("e2").bundles["apoc3k_bundle_devastated_land"] = 4
	apoc3k.fervour.update(mock.force(1))
	local on = tiers_on(1)
	assert_eq(#on, 1)
	assert_eq(on[1], apoc3k.cfg("fervour.devastation_cap_tier"))
end)

test("Devastated Land below tier 1 still gives nothing", function()
	world(40)
	mock.region("e2").bundles["apoc3k_bundle_devastated_land"] = 4
	apoc3k.fervour.update(mock.force(1))
	assert_eq(#tiers_on(1), 0)
end)

test("non-Yellow-Turban armies never get fervour tiers", function()
	world(99, { forces = { { cqi = 1, faction = "f3", region = "e2", x = 200, y = 0 } } })
	apoc3k.fervour.update(mock.force(1))
	assert_eq(#tiers_on(1), 0)
end)

test("no fervour resource (other campaigns): no tiers, one log line", function()
	world(nil)
	apoc3k.fervour.update(mock.force(1))
	apoc3k.fervour.update(mock.force(1))
	assert_eq(#tiers_on(1), 0)
	local n = 0
	for _, l in ipairs(mock.log) do
		if string.find(l, "fervour not available", 1, true) then n = n + 1 end
	end
	assert_eq(n, 1)
end)

test("a 75+ fervour enemy region is a virtual supply source for Yellow Turbans", function()
	world(75)
	local s = apoc3k.supply.evaluate(mock.force(1))
	assert_eq(s.encircled, false)
end)

test("below the virtual-node threshold the army is encircled", function()
	world(74)
	local s = apoc3k.supply.evaluate(mock.force(1))
	assert_eq(s.encircled, true)
end)

test("other factions get no virtual supply nodes", function()
	world(99, { factions = { { key = "f1", human = true, subculture = "3k_main_chinese", war = { "f2" } },
	                          { key = "f2", war = { "f1" } } } })
	assert_eq(apoc3k.supply.evaluate(mock.force(1)).encircled, true)
end)

test("inside a 75+ region the corridor check is bypassed", function()
	world(80, { forces = { { cqi = 1, faction = "f1", region = "e2", x = 200, y = 0 },
	                       { cqi = 2, faction = "f2", region = "e1", x = 100, y = 2 } } })
	local s = apoc3k.supply.evaluate(mock.force(1))
	assert_eq(s.severed, false)
end)

test("below 75 the corridor check still applies", function()
	world(70, { regions = {
		{ key = "home", owner = "f1", adj = { "n1" }, x = 0, y = 0, fervour = 100 },
		{ key = "n1", owner = "f3", adj = { "home", "e2" }, x = 100, y = 50 },
		{ key = "e2", owner = "f2", adj = { "n1" }, x = 200, y = 0, fervour = 70 } },
		forces = { { cqi = 1, faction = "f1", region = "e2", x = 200, y = 0 },
		           { cqi = 2, faction = "f2", region = "e2", x = 100, y = 2 } } })
	assert_eq(apoc3k.supply.evaluate(mock.force(1)).severed, true)
end)

test("listeners update the tier on turn start and after moving", function()
	apocalyptic_campaign()
	world(81)
	mock.event("CharacterFinishedMovingEvent", mock.character_context(1))
	assert_eq(tiers_on(1)[1], 3)
	mock.region("e2").spec.fervour = 51
	mock.event("CharacterTurnStart", mock.character_context(1))
	assert_eq(tiers_on(1)[1], 1)
end)

test("supply hooks are registered once even if start runs twice", function()
	local n = #apoc3k.supply.source_hooks
	apoc3k.fervour.start()
	assert_eq(#apoc3k.supply.source_hooks, n)
end)
