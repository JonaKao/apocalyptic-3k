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
	made more dangerous through the DB (tools/dbgen/fire.py). The building fire calls
	(on_fire, change_on_fire) are exe identifiers whose binding is unverified: if they are
	missing the module logs it once and stays idle.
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

--- Positions of burning buildings: { { index = i, building = b, pos = v }, ... }
function F.fire_sources()
	local out = {}
	local buildings = get_bm():buildings()
	for i = 1, buildings:count() do
		local b = buildings:item(i)
		local ok, burning = pcall(function() return b:on_fire() end)
		if not ok then
			if not F.api_missing_logged then
				F.api_missing_logged = true
				apoc3k.log("fire: building fire state not readable from script (" .. tostring(burning)
					.. "); fire containment is inactive, DB fire changes still apply")
			end
			return {}
		end
		if burning then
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
	apoc3k.every("apoc3k_fire_scan", apoc3k.cfg("fire.scan_interval_ms"), F.scan)
end
