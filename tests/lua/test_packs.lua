-- The four Workshop packs (specs/split-packs.md) work alone and in any combination.
--
-- load_packs(names, mode) (tests/run_lua_tests.py) loads exactly what the game would see
-- with those packs enabled in that order: every pack's files from tools/packs.py (one copy
-- per path, as the engine's virtual file system does), _lib/mod first, then the mode's mod
-- folder, and in campaign mode it calls the function named after each loaded file like
-- CA's execute_mods. Every non-empty subset is tested in forward and reverse order.

TEST_MODE = "battle"

local ALL = { "apoc3k_rout_command", "apoc3k_fire", "apoc3k_battle_scale", "apoc3k_supply" }
local BATTLE_PACKS = { "apoc3k_rout_command", "apoc3k_fire", "apoc3k_battle_scale" }

-- modules each pack starts, in the order the entry points log them
local BATTLE_MODULES = { { "fire", "apoc3k_fire" }, { "rout", "apoc3k_rout_command" },
                         { "command", "apoc3k_rout_command" } }
local CAMPAIGN_MODULES = { { "supply", "apoc3k_supply" }, { "devastation", "apoc3k_supply" },
                           { "fervour", "apoc3k_supply" }, { "guardrails", "apoc3k_supply" } }
-- a config value each script pack needs, and that no other pack ships
local OWN_CONFIG = {
	apoc3k_rout_command = { "rout.pursuit_radius", "decapitation.duration_s", "ai.general_retreat_hp" },
	apoc3k_fire = { "fire.containment_radius", "fire.scan_interval_ms" },
	apoc3k_supply = { "interdiction.corridor_radius", "devastation.casualty_threshold",
	                  "fervour.resource_key", "ai.winter_supply_threshold" },
}

local function subsets(list)
	local out = {}
	local n = #list
	for mask = 1, 2 ^ n - 1 do
		local s = {}
		for i = 1, n do
			if math.floor(mask / 2 ^ (i - 1)) % 2 == 1 then
				table.insert(s, list[i])
			end
		end
		table.insert(out, s)
	end
	return out
end

local function reversed(list)
	local out = {}
	for i = #list, 1, -1 do
		table.insert(out, list[i])
	end
	return out
end

local function has(set_list, name)
	for _, v in ipairs(set_list) do
		if v == name then return true end
	end
	return false
end

local function expected(modules, packs)
	local out = {}
	for _, m in ipairs(modules) do
		if has(packs, m[2]) then table.insert(out, m[1]) end
	end
	return table.concat(out, ", ")
end

local function line_after(prefix)
	local found
	for _, l in ipairs(mock.log) do
		local s = string.find(l, prefix, 1, true)
		if s then
			assert_true(found == nil, "logged twice: " .. prefix)
			found = string.sub(l, s + #prefix)
		end
	end
	return found
end

local function assert_no_errors(label)
	for _, l in ipairs(mock.log) do
		assert_true(string.find(l, "ERROR", 1, true) == nil, label .. ": " .. l)
	end
end

local function assert_config(packs, label)
	for pack, paths in pairs(OWN_CONFIG) do
		for _, path in ipairs(paths) do
			local ok = apoc3k ~= nil and pcall(apoc3k.cfg, path) -- DB-only packs load no core
			assert_eq(ok, has(packs, pack), label .. ": config " .. path)
		end
	end
	local registered = {}
	for name in pairs((APOC3K_CONFIG and APOC3K_CONFIG.packs) or {}) do
		registered[name] = true
	end
	for _, pack in ipairs(ALL) do
		local scripted = OWN_CONFIG[pack] ~= nil
		assert_eq(registered[pack] == true, scripted and has(packs, pack), label .. ": packs." .. pack)
	end
end

local function label_of(order, mode)
	return mode .. " [" .. table.concat(order, " + ") .. "]"
end

local function battle_case(order)
	local label = label_of(order, "battle")
	load_packs(order, "battle")
	mock.battle({ alliances = { { armies = { { units = { { id = 1, x = 0, z = 0 } } } } },
	                            { armies = { { units = { { id = 2, x = 500, z = 0 } } } } } } })
	mock.advance(1)
	local want = expected(BATTLE_MODULES, order)
	local got = line_after("battle modules started: ")
	if want == "" then
		assert_eq(got, nil, label .. ": no battle entry point")
	else
		assert_eq(got, want, label .. ": started modules")
	end
	assert_no_errors(label)
	assert_config(order, label)
end

local function campaign_case(order)
	local label = label_of(order, "campaign")
	load_packs(order, "campaign")
	local want = expected(CAMPAIGN_MODULES, order)
	local got = line_after("campaign modules started: ")
	if want == "" then
		assert_eq(got, nil, label .. ": no campaign entry point")
	else
		assert_eq(got, want, label .. ": started modules")
	end
	assert_no_errors(label)
	assert_config(order, label)
end

-- every non-empty subset of the battle packs, both orders, in a battle
for _, s in ipairs(subsets(BATTLE_PACKS)) do
	for _, order in ipairs({ s, reversed(s) }) do
		test(label_of(order, "battle"), function() battle_case(order) end)
	end
end

-- every non-empty subset of all four packs, both orders, in a battle and in a campaign
for _, s in ipairs(subsets(ALL)) do
	for _, order in ipairs({ s, reversed(s) }) do
		test("all packs, " .. label_of(order, "battle"), function() battle_case(order) end)
		test("all packs, " .. label_of(order, "campaign"), function() campaign_case(order) end)
	end
end

test("the core announces the mod once even when two packs ship it", function()
	load_packs({ "apoc3k_fire", "apoc3k_rout_command" }, "battle")
	load_file("script/_lib/mod/apoc3k_core.lua")  -- a second copy loading must be harmless
	local n = 0
	for _, l in ipairs(mock.log) do
		if string.find(l, "loaded (battle)", 1, true) then n = n + 1 end
	end
	assert_eq(n, 1)
end)

test("fire works in a battle with only the fire pack", function()
	load_packs({ "apoc3k_fire" }, "battle")
	mock.battle({ alliances = { { armies = { { units = { { id = 1, x = 5, z = 0 } } } } } },
	              buildings = { { x = 0, z = 0, fire = true } } })
	mock.advance(apoc3k.cfg("fire.scan_interval_ms"))
	assert_eq(mock.performed_by("apoc3k_ability_fire_containment")[1], 1)
	assert_no_errors("fire only")
end)
