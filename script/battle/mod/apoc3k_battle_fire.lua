--[[
	Module 2: Devastating Fire & Active Troop Containment (battle).

	Every fire.scan_interval_ms (1.0 s), for every burning building:
	  * units within fire.shock_radius that are not containing get the fire shock ability
	    (morale penalty, more fatigue);
	  * units within fire.containment_radius that are not in melee and not routing get the
	    containment ability (fire resistance, morale that cancels the shock). The ability's
	    DB flags also switch it off the instant the unit is engaged in melee or routs;
	  * when at least fire.extinguish_min_units units contain the same building for
	    fire.extinguish_after_s seconds, the building is put out (change_on_fire(false)).

	Limits (docs/schema-notes.md, decisions): burning ground lives in the engine and is
	not visible to scripts, so only burning buildings are fire sources here; ground fire is
	made more dangerous through the DB (tools/dbgen/fire.py). The building fire calls are
	exe identifiers whose binding is unverified: the fire state is read through the first
	getter in F.STATE_GETTERS that the building object has (the first in-game test showed
	on_fire is not bound). If none exists the module logs once, together with the building
	object's real script methods (read from its metatable, as CA's lib_battle_manager does),
	and stays idle. change_on_fire is pcall'ed and logged once if missing.
]]

apoc3k.fire = apoc3k.fire or {}
local F = apoc3k.fire

-- apoc3k.battle (apoc3k_battle_common.lua) is looked up when the scan runs, never at load:
-- the loader's file order is not known.
local function B()
	return apoc3k.battle
end

F.CONTAIN = "apoc3k_ability_fire_containment"
F.SHOCK = "apoc3k_ability_fire_shock"
F.contain_ms = {}       -- building index -> ms of continuous containment
F.api_missing_logged = false

-- Candidate names of the building fire-state getter, tried in order: the exe identifiers
-- that could be one (vanilla/api/exe_identifiers.txt). The in-game test showed on_fire is
-- not bound on battle buildings; if none works, the logged method list tells which name
-- to use.
F.STATE_GETTERS = { "on_fire", "burning", "IsOnFire" }

--- Script method names of an engine object (its metatable and a table __index), sorted.
function F.method_names(obj)
	local names, seen = {}, {}
	local function collect(t)
		if type(t) ~= "table" then
			return
		end
		for k, v in pairs(t) do
			if type(k) == "string" and type(v) == "function" and not seen[k] then
				seen[k] = true
				table.insert(names, k)
			end
		end
	end
	local ok, mt = pcall(getmetatable, obj)
	if ok and type(mt) == "table" then
		collect(mt)
		collect(rawget(mt, "__index"))
	end
	table.sort(names)
	return names
end

--- The fire-state getter name the building object has, or nil.
function F.find_getter(b)
	for _, name in ipairs(F.STATE_GETTERS) do
		local ok, burning = pcall(function() return b[name](b) end)
		if ok and type(burning) == "boolean" then
			return name
		end
	end
	return nil
end

--- Positions of burning buildings: { { index = i, building = b, pos = v }, ... }
function F.fire_sources()
	local out = {}
	local buildings = get_bm():buildings()
	if buildings:count() == 0 then
		return out
	end
	if F.getter == nil then
		local first = buildings:item(1)
		F.getter = F.find_getter(first)
		if F.getter == nil then
			if not F.api_missing_logged then
				F.api_missing_logged = true
				apoc3k.log("fire: building fire state not readable from script (none of "
					.. table.concat(F.STATE_GETTERS, ", ") .. "); fire containment is inactive, DB fire changes still apply")
				apoc3k.log("fire: building script methods: " .. table.concat(F.method_names(first), ", "))
			end
			return out
		end
		apoc3k.log("fire: building fire state read with " .. F.getter)
	end
	local getter = F.getter
	for i = 1, buildings:count() do
		local b = buildings:item(i)
		local ok, burning = pcall(function() return b[getter](b) end)
		if ok and burning == true then
			table.insert(out, { index = i, building = b, pos = b:central_position() })
		end
	end
	return out
end

local function nearest(pos, sources)
	local best, best_d = nil, nil
	for _, s in ipairs(sources) do
		local d = B().distance(pos, s.pos)
		if best_d == nil or d < best_d then
			best, best_d = s, d
		end
	end
	return best, best_d
end

function F.scan()
	local sources = F.fire_sources()
	if #sources == 0 then
		F.contain_ms = {}
		return
	end
	local radius = apoc3k.cfg("fire.containment_radius")
	local shock_radius = apoc3k.cfg("fire.shock_radius")
	local containing = {}  -- building index -> number of units containing it
	for _, rec in ipairs(B().units()) do
		if B().is_active(rec) then
			local src, d = nearest(rec.unit:position(), sources)
			local can_contain = not rec.unit:is_in_melee() and not rec.unit:is_routing()
			if can_contain and d <= radius then
				if B().apply(rec, F.CONTAIN) then
					containing[src.index] = (containing[src.index] or 0) + 1
				end
			elseif d <= shock_radius then
				B().apply(rec, F.SHOCK)
			end
		end
	end
	F.update_extinguish(sources, containing)
end

function F.update_extinguish(sources, containing)
	local step = apoc3k.cfg("fire.scan_interval_ms")
	local needed_ms = apoc3k.cfg("fire.extinguish_after_s") * 1000 -- apoc3k:allow-number s to ms
	local min_units = apoc3k.cfg("fire.extinguish_min_units")
	local still = {}
	for _, s in ipairs(sources) do
		if (containing[s.index] or 0) >= min_units then
			local t = (F.contain_ms[s.index] or 0) + step
			if t >= needed_ms then
				local ok, err = pcall(function() s.building:change_on_fire(false) end)
				if ok then
					apoc3k.log("fire: building " .. s.index .. " extinguished by " .. containing[s.index] .. " units")
				else
					apoc3k.error("fire: could not extinguish building " .. s.index .. ": " .. tostring(err))
				end
				t = 0
			end
			still[s.index] = t
		end
	end
	F.contain_ms = still
end

function F.start()
	F.getter = nil -- found again on each battle's first scan
	apoc3k.every("apoc3k_fire_scan", apoc3k.cfg("fire.scan_interval_ms"), F.scan)
end
