-- Module 8: Scorched Earth (script/campaign/mod/apoc3k_campaign_devastation.lua).

TEST_MODE = "campaign"
require_mod("script/campaign/mod/apoc3k_campaign_common.lua")
require_mod("script/campaign/mod/apoc3k_campaign_supply.lua")
require_mod("script/campaign/mod/apoc3k_campaign_devastation.lua")
require_mod("script/campaign/mod/apoc3k_campaign_fervour.lua")
require_mod("script/campaign/mod/apoc3k_campaign_guardrails.lua")
require_mod("script/campaign/mod/apocalyptic_campaign.lua")

local KEY = "apoc3k_bundle_devastated_land"

function setup()
	mock.log = {}
end

local function cfg(p) return apoc3k.cfg(p) end

-- two armies of 20 units x 120 men = 2400 men each, fighting in region "field"
local function world(extra)
	local units = {}
	for i = 1, 20 do units[i] = 120 end
	local spec = {
		factions = { { key = "f1", human = true, war = { "f2" } }, { key = "f2", war = { "f1" } } },
		regions = { { key = "field", owner = "f2", adj = {}, x = 0, y = 0 },
		            { key = "town", owner = "f2", adj = {}, x = 50, y = 0 } },
		forces = { { cqi = 1, faction = "f1", region = "field", x = 0, y = 0, units = units },
		           { cqi = 2, faction = "f2", region = "field", x = 1, y = 0, units = { unpack(units) } } },
	}
	for k, v in pairs(extra or {}) do spec[k] = v end
	mock.campaign(spec)
	mock.pending_battle = { attacker = 1, defender = 2, region = "field" }
end

local function set_men(cqi, per_unit)
	local u = {}
	for i = 1, 20 do u[i] = per_unit end
	mock.force(cqi).spec.units = u
end

local function fight()
	apoc3k.devastation.on_pending_battle({})
end

local function finish()
	apoc3k.devastation.on_battle_completed({})
end

test("casualties are the men lost between battle start and end", function()
	world()
	fight()
	set_men(1, 70)   -- lost 50 x 20 = 1000
	set_men(2, 20)   -- lost 100 x 20 = 2000
	finish()
	assert_eq(apoc3k.devastation.last_casualties, 3000)
end)

test("a battle at the casualty threshold devastates the region for the minimum time", function()
	world()
	fight()
	set_men(1, 70)
	set_men(2, 20)
	finish()
	assert_eq(mock.region("field").bundles[KEY], cfg("devastation.duration_min"))
end)

test("a battle below the threshold leaves the land alone", function()
	world()
	fight()
	set_men(1, 70)
	set_men(2, 21)   -- 1000 + 1980 = 2980
	finish()
	assert_eq(mock.region("field").bundles[KEY], nil)
end)

test("a destroyed army counts all its men as casualties", function()
	world()
	fight()
	mock.destroy(2)  -- 2400
	set_men(1, 90)   -- 600
	finish()
	assert_eq(apoc3k.devastation.last_casualties, 3000)
	assert_true(mock.region("field").bundles[KEY] ~= nil)
end)

test("bigger battles devastate longer, up to the maximum", function()
	assert_eq(apoc3k.devastation.duration_for(cfg("devastation.casualty_threshold")), cfg("devastation.duration_min"))
	assert_eq(apoc3k.devastation.duration_for(cfg("devastation.big_battle_casualties")), cfg("devastation.duration_max"))
	assert_eq(apoc3k.devastation.duration_for(cfg("devastation.big_battle_casualties") * 3), cfg("devastation.duration_max"))
	local mid = (cfg("devastation.casualty_threshold") + cfg("devastation.big_battle_casualties")) / 2
	local d = apoc3k.devastation.duration_for(mid)
	assert_true(d >= cfg("devastation.duration_min") and d <= cfg("devastation.duration_max"))
end)

test("reinforcing armies on both sides count toward the total", function()
	local units = {}
	for i = 1, 20 do units[i] = 120 end
	mock.campaign({
		factions = { { key = "f1", human = true, war = { "f2" } }, { key = "f2", war = { "f1" } } },
		regions = { { key = "field", owner = "f2", adj = {}, x = 0, y = 0 } },
		forces = { { cqi = 1, faction = "f1", region = "field", units = units },
		           { cqi = 2, faction = "f2", region = "field", units = { unpack(units) } },
		           { cqi = 3, faction = "f1", region = "field", units = { unpack(units) } },
		           { cqi = 4, faction = "f2", region = "field", units = { unpack(units) } } } })
	mock.pending_battle = { attacker = 1, defender = 2, region = "field",
	                        secondary_attackers = { 3 }, secondary_defenders = { 4 } }
	fight()
	for cqi = 1, 4 do set_men(cqi, 82) end  -- 38 x 20 = 760 each, 3040 in total
	finish()
	assert_eq(apoc3k.devastation.last_casualties, 3040)
	assert_true(mock.region("field").bundles[KEY] ~= nil)
end)

test("a garrison that holds its city is not counted as wiped out", function()
	local units = {}
	for i = 1, 20 do units[i] = 120 end
	mock.campaign({
		factions = { { key = "f1", human = true, war = { "f2" } }, { key = "f2", war = { "f1" } } },
		regions = { { key = "town", owner = "f2", adj = {}, x = 0, y = 0 } },
		forces = { { cqi = 1, faction = "f1", region = "town", units = units },
		           { cqi = 2, faction = "f2", region = "town", citizenry = true, units = { unpack(units) } } } })
	mock.pending_battle = { attacker = 1, defender = 2, region = "town" }
	fight()
	set_men(1, 60)   -- attacker lost 1200
	set_men(2, 110)  -- garrison lost 200
	finish()
	assert_eq(apoc3k.devastation.last_casualties, 1400)
	assert_eq(mock.region("town").bundles[KEY], nil)
end)

test("a later, shorter devastation never shortens a longer one", function()
	world()
	mock.turn = 10
	apoc3k.devastation.on_razed(mock.raze_context("town"))           -- 6 turns: until turn 16
	mock.turn = 11
	apoc3k.devastation.on_captured(mock.capture_context("town", 1))  -- 4 turns: until 15
	assert_eq(mock.region("town").bundles[KEY], cfg("devastation.raze_duration"), "kept the longer one")
	local applies = 0
	for _, l in ipairs(mock.region_bundle_log) do
		if l.op == "apply" then applies = applies + 1 end
	end
	assert_eq(applies, 1, "not re-applied")
end)

test("a new devastation that ends later does extend it", function()
	world()
	mock.turn = 10
	apoc3k.devastation.on_captured(mock.capture_context("town", 1))  -- until 14
	mock.turn = 13
	apoc3k.devastation.on_captured(mock.capture_context("town", 1))  -- until 17
	assert_eq(mock.region("town").bundles[KEY], cfg("devastation.duration_min"))
	assert_eq(#mock.region_bundle_log, 2)
end)

test("an expired devastation can be applied again", function()
	world()
	mock.turn = 10
	apoc3k.devastation.on_captured(mock.capture_context("town", 1))  -- until 14
	mock.region("town").bundles[KEY] = nil                            -- engine expired it
	mock.turn = 12
	apoc3k.devastation.on_razed(mock.raze_context("town"))
	assert_eq(mock.region("town").bundles[KEY], cfg("devastation.raze_duration"))
end)

test("battle completion without a recorded battle does nothing", function()
	world()
	finish()
	assert_eq(#mock.region_bundle_log, 0)
end)

test("the record is cleared after a battle (no double counting)", function()
	world()
	fight()
	set_men(1, 70)
	set_men(2, 20)
	finish()
	local n = #mock.region_bundle_log
	finish()
	assert_eq(#mock.region_bundle_log, n)
end)

test("battle region falls back to the defender's region", function()
	world()
	mock.pending_battle.region = nil
	fight()
	set_men(1, 70)
	set_men(2, 20)
	finish()
	assert_true(mock.region("field").bundles[KEY] ~= nil)
end)

test("a razed settlement's region is devastated for the raze duration", function()
	world()
	apoc3k.devastation.on_razed(mock.raze_context("town"))
	assert_eq(mock.region("town").bundles[KEY], cfg("devastation.raze_duration"))
end)

test("a captured settlement is devastated when sack_on_capture is on", function()
	world()
	apoc3k.devastation.on_captured(mock.capture_context("town", 1))
	assert_eq(mock.region("town").bundles[KEY], cfg("devastation.duration_min"))
end)

test("captures leave the land alone when sack_on_capture is off", function()
	world()
	APOC3K_CONFIG.devastation.sack_on_capture = false
	apoc3k.devastation.on_captured(mock.capture_context("town", 1))
	assert_eq(mock.region("town").bundles[KEY], nil)
end)

test("without a men count the module logs once and never devastates by casualties", function()
	world({ no_men_api = true })
	fight()
	mock.destroy(2)
	finish()
	fight()
	finish()
	assert_eq(mock.region("field").bundles[KEY], nil)
	local n = 0
	for _, l in ipairs(mock.log) do
		if string.find(l, "men count", 1, true) then n = n + 1 end
	end
	assert_eq(n, 1)
end)

test("listeners for battle, capture and raze are registered", function()
	apocalyptic_campaign()
	assert_true(mock.count_listeners("PendingBattle") >= 1)
	assert_true(mock.count_listeners("BattleCompleted") >= 1)
	assert_true(mock.count_listeners("GarrisonOccupiedEvent") >= 1)
	assert_true(mock.count_listeners("SettlementRazed") >= 1)
	world()
	mock.event("PendingBattle", {})
	set_men(1, 70)
	set_men(2, 20)
	mock.event("BattleCompleted", {})
	assert_true(mock.region("field").bundles[KEY] ~= nil)
end)
