--[[
	Apocalyptic Three Kingdoms: shared core (loaded in battle and campaign).

	CA's mod loader (script/_lib/lib_mod_loader.lua) loads every file in script/_lib/mod/
	before script/battle/mod/ or script/campaign/mod/. This file only defines functions;
	it reads APOC3K_CONFIG (merged from each enabled pack's apoc3k_config_<pack>.lua) when
	they are called, so load order inside _lib/mod does not matter.

	Every script pack ships this file byte-identical at the same path (tools/packs.py), so
	the engine loads one copy. Loading it again is harmless: it only redefines the same
	functions, and the announcement is flag-guarded.

	Every recurring or event callback of the mod goes through apoc3k.listen / every /
	after: they wrap the callback in pcall, so an error is logged to lua_mod_log.txt and
	never kills the script thread (spec section 1). checks/lua_lint.py forbids raw
	core:add_listener / bm:repeat_callback elsewhere.
]]

apoc3k = apoc3k or {}

local LOG_FILE = "lua_mod_log.txt"

--- Value from APOC3K_CONFIG by dotted path, e.g. apoc3k.cfg("fire.containment_radius").
--- Errors if the key is missing: a missing tuning value is a bug, not a default.
function apoc3k.cfg(path)
	local node = APOC3K_CONFIG
	if node == nil then
		error("APOC3K_CONFIG not loaded (no apoc3k_config_<pack>.lua in the enabled packs?)")
	end
	for part in string.gmatch(path, "[^%.]+") do
		if type(node) ~= "table" then
			node = nil
			break
		end
		node = node[part]
	end
	if node == nil then
		error("missing config value: " .. path)
	end
	return node
end

local function config_or(path, fallback)
	local ok, value = pcall(apoc3k.cfg, path)
	if ok then
		return value
	end
	return fallback
end

-- Appends to lua_mod_log.txt itself instead of CA's ModLog(): ModLog truncates the file on
-- its first call in every script environment, which would wipe the battle lines when the
-- campaign starts. Tests (and only tests) set APOC3K_LOG_WRITER to capture lines.
local function write_line(text)
	if type(APOC3K_LOG_WRITER) == "function" then
		APOC3K_LOG_WRITER(text)
		return
	end
	if type(out) == "function" then
		pcall(out, text)
	end
	local f = io and io.open and io.open(LOG_FILE, "a")
	if f then
		f:write(text .. "\n")
		f:close()
	end
end

--- Log a line to lua_mod_log.txt (game folder) with the mod prefix.
function apoc3k.log(...)
	if not config_or("log.enabled", true) then
		return
	end
	local parts = {}
	for i = 1, select("#", ...) do
		parts[#parts + 1] = tostring(select(i, ...))
	end
	write_line(tostring(config_or("log.prefix", "[apoc3k]")) .. " " .. table.concat(parts, " "))
end

--- Log only when log.verbose is on.
function apoc3k.trace(...)
	if config_or("log.verbose", false) then
		apoc3k.log(...)
	end
end

function apoc3k.error(...)
	apoc3k.log("ERROR", ...)
end

local function traceback(err)
	if debug and debug.traceback then
		return debug.traceback(tostring(err))
	end
	return tostring(err)
end

--- Wrap fn so errors are caught and logged. Returns fn's results, or nil on error.
function apoc3k.safe(name, fn)
	return function(...)
		local args = { n = select("#", ...), ... }
		local result = { xpcall(function()
			return fn(unpack(args, 1, args.n))
		end, traceback) }
		if not result[1] then
			apoc3k.error(name .. ": " .. tostring(result[2]))
			return nil
		end
		return unpack(result, 2)
	end
end

--- core:add_listener with pcall-wrapped condition and callback.
--- condition: true, or a function(context) returning a boolean.
function apoc3k.listen(name, event, condition, callback, persistent)
	local cond = condition
	if type(condition) == "function" then
		local safe_cond = apoc3k.safe(name .. ".condition", condition)
		cond = function(context)
			return safe_cond(context) == true
		end
	end
	if persistent == nil then
		persistent = true
	end
	core:add_listener(name, event, cond, apoc3k.safe(name, callback), persistent)
end

--- Battle only: call fn every interval_ms milliseconds (bm:repeat_callback), pcall-wrapped.
function apoc3k.every(name, interval_ms, fn)
	get_bm():repeat_callback(apoc3k.safe(name, fn), interval_ms, name)
end

--- Battle only: call fn once after delay_ms milliseconds (bm:callback), pcall-wrapped.
function apoc3k.after(name, delay_ms, fn)
	get_bm():callback(apoc3k.safe(name, fn), delay_ms, name)
end

--- Battle only: stop a timer started with every/after.
function apoc3k.stop(name)
	get_bm():remove_process(name)
end

function apoc3k.is_battle()
	return core ~= nil and core.is_battle ~= nil and core:is_battle()
end

function apoc3k.is_campaign()
	return core ~= nil and core.is_campaign ~= nil and core:is_campaign()
end

--- Announce the mod once per script environment. Called when this file is loaded (CA's
--- battle loader only loads mod files and is not known to call constructors), and again by
--- the campaign loader's execute_mods (function named after the file); the flag stops a
--- duplicate line.
function apoc3k_core()
	if apoc3k._announced then
		return
	end
	apoc3k._announced = true
	local where = "frontend"
	if apoc3k.is_battle() then
		where = "battle"
	elseif apoc3k.is_campaign() then
		where = "campaign"
	end
	apoc3k.log("Apocalyptic Three Kingdoms " .. tostring(config_or("version", "?")) .. " loaded (" .. where .. ")")
end

apoc3k.safe("apoc3k_core", apoc3k_core)()
