-- Tests for script/_lib/mod/apoc3k_core.lua (logger, pcall wrappers, config access).

TEST_MODE = "battle"

-- Runs before every test, after the mod files are loaded: keep the load-time
-- announcement aside so each test starts with an empty log.
function setup()
	mock.load_log = mock.log
	mock.log = {}
end

test("cfg reads dotted paths from APOC3K_CONFIG", function()
	assert_eq(apoc3k.cfg("fire.scan_interval_ms"), 1000)
	assert_eq(apoc3k.cfg("rout.scan_interval_ms"), 500)
	assert_eq(apoc3k.cfg("fervour.tiers")[1].min, 50)
end)

test("cfg errors on a missing key instead of guessing", function()
	local ok, err = pcall(apoc3k.cfg, "fire.no_such_value")
	assert_true(not ok, "missing key must error")
	assert_true(string.find(err, "fire.no_such_value", 1, true) ~= nil, "error names the key")
end)

test("log writes prefixed lines via ModLog", function()
	apoc3k.log("hello", 42)
	assert_eq(#mock.log, 1)
	assert_eq(mock.log[1], "[apoc3k] hello 42")
end)

test("log is silent when disabled in config", function()
	APOC3K_CONFIG.log.enabled = false
	apoc3k.log("hidden")
	assert_eq(#mock.log, 0)
end)

test("trace only logs when verbose", function()
	apoc3k.trace("quiet")
	assert_eq(#mock.log, 0)
	APOC3K_CONFIG.log.verbose = true
	apoc3k.trace("loud")
	assert_eq(#mock.log, 1)
end)

test("safe catches errors, logs them, and returns nil", function()
	local f = apoc3k.safe("boom", function() error("kaput") end)
	local r = f()
	assert_eq(r, nil)
	assert_eq(#mock.log, 1)
	assert_true(string.find(mock.log[1], "ERROR boom", 1, true) ~= nil, "error is logged with name")
	assert_true(string.find(mock.log[1], "kaput", 1, true) ~= nil, "error message is logged")
end)

test("safe passes arguments and return values through", function()
	local f = apoc3k.safe("add", function(a, b) return a + b, "x" end)
	local s, x = f(2, 3)
	assert_eq(s, 5)
	assert_eq(x, "x")
end)

test("listen survives a failing callback and keeps listening", function()
	local calls = 0
	apoc3k.listen("t_listen", "SomeEvent", true, function()
		calls = calls + 1
		error("fail every time")
	end, true)
	mock.fire("SomeEvent", {})
	mock.fire("SomeEvent", {})
	assert_eq(calls, 2, "callback still runs after an error")
	assert_eq(#mock.log, 2, "each error logged")
end)

test("listen with a failing condition treats it as false", function()
	local calls = 0
	apoc3k.listen("t_cond", "Ev", function() error("bad cond") end, function() calls = calls + 1 end)
	mock.fire("Ev", {})
	assert_eq(calls, 0)
	assert_eq(#mock.log, 1)
end)

test("listen defaults to persistent", function()
	apoc3k.listen("t_persist", "Ev2", true, function() end)
	mock.fire("Ev2", {})
	assert_eq(mock.count_listeners("Ev2"), 1)
end)

test("every repeats at its interval and survives errors", function()
	local ticks = 0
	apoc3k.every("t_every", 500, function()
		ticks = ticks + 1
		if ticks == 2 then error("tick 2 fails") end
	end)
	mock.advance(2000)
	assert_eq(ticks, 4, "4 ticks in 2000 ms at 500 ms")
	assert_eq(#mock.log, 1, "one error logged")
end)

test("stop removes a repeating timer", function()
	local ticks = 0
	apoc3k.every("t_stop", 1000, function() ticks = ticks + 1 end)
	mock.advance(1000)
	apoc3k.stop("t_stop")
	mock.advance(5000)
	assert_eq(ticks, 1)
end)

test("after runs once", function()
	local n = 0
	apoc3k.after("t_after", 60000, function() n = n + 1 end)
	mock.advance(59999)
	assert_eq(n, 0)
	mock.advance(10)
	assert_eq(n, 1)
	mock.advance(100000)
	assert_eq(n, 1)
end)

test("config is consistent: supply start <= max, tiers ascending", function()
	assert_true(apoc3k.cfg("supply.start") <= apoc3k.cfg("supply.max"), "start <= max")
	local tiers = apoc3k.cfg("fervour.tiers")
	for i = 2, #tiers do
		assert_true(tiers[i].min > tiers[i - 1].min, "tier mins ascend")
	end
	local p = apoc3k.cfg("scale.profile")
	assert_true(apoc3k.cfg("scale.profiles")[p] ~= nil, "selected scale profile exists")
end)

test("loading the core announces the mod once, even if the constructor runs again", function()
	-- loading the mod files (before setup) logged the battle announcement
	assert_eq(#mock.load_log, 1)
	assert_eq(mock.load_log[1], "[apoc3k] Apocalyptic Three Kingdoms " .. APOC3K_CONFIG.version .. " loaded (battle)")
	apoc3k_core()  -- what the campaign loader's execute_mods does
	assert_eq(#mock.log, 0, "no duplicate line")
end)

test("announcement names the campaign context", function()
	apoc3k._announced = nil
	mock.log = {}
	mock.mode = "campaign"
	apoc3k_core()
	assert_eq(mock.log[1], "[apoc3k] Apocalyptic Three Kingdoms " .. APOC3K_CONFIG.version .. " loaded (campaign)")
end)
