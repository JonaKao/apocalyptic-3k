--[[
	Module 8: "Scorched Earth" regional devastation (campaign).

	Casualties: on PendingBattle the men of every army in the battle are counted (attacker,
	defender and their reinforcements; garrisons included) with unit:number_of_men() over
	force:unit_list(); on BattleCompleted they are counted again. An army that no longer
	exists lost all its men. If the battle killed at least
	devastation.casualty_threshold men, the battle region gets the Devastated Land bundle for
	duration_min .. duration_max turns (longer for bigger battles, full length at
	devastation.big_battle_casualties).
	Sack / raze: 3K has no "sacked" event, and GarrisonOccupiedEvent does not say whether the
	city was looted, so every capture devastates the region for duration_min turns when
	devastation.sack_on_capture is on; SettlementRazed devastates it for raze_duration turns.
	The bundle is applied with a turn count, so the engine counts it down and saves it.
	unit:number_of_men is an engine name CA never calls: if it is missing the module logs it
	once and skips casualty devastation (sack/raze still work).
]]

apoc3k.devastation = apoc3k.devastation or {}
local D = apoc3k.devastation
D.KEY = "apoc3k_bundle_devastated_land"

local function C()
	return apoc3k.campaign
end

--- Men in a force, or nil if the engine does not expose men counts.
function D.men(force)
	local ok, total = pcall(function()
		local n = 0
		C().each(force:unit_list(), function(unit)
			n = n + unit:number_of_men()
		end)
		return n
	end)
	if ok then
		return total
	end
	if not D.men_logged then
		D.men_logged = true
		apoc3k.log("devastation: unit men count not readable from script (" .. tostring(total)
			.. "); battle casualties cannot be measured, sack/raze devastation still works")
	end
	return nil
end

function D.duration_for(casualties)
	local lo, hi = apoc3k.cfg("devastation.duration_min"), apoc3k.cfg("devastation.duration_max")
	local t0, t1 = apoc3k.cfg("devastation.casualty_threshold"), apoc3k.cfg("devastation.big_battle_casualties")
	local f = (casualties - t0) / (t1 - t0)
	if f < 0 then
		f = 0
	elseif f > 1 then
		f = 1
	end
	return math.floor(lo + f * (hi - lo) + 0.5) -- apoc3k:allow-number round half up
end

--- Devastate a region for `turns` turns. A devastation already running that ends later is
--- kept (a capture right after a big siege battle must not shorten it). The end turn is kept
--- with cm:set_saved_value, so it survives save/load like the bundle itself.
function D.devastate(region, turns, why)
	if C().is_null(region) then
		return
	end
	local key = region:name()
	local now = cm:query_model():turn_number()
	local ends = now + turns
	local current = cm:get_saved_value("ends_" .. key, "apoc3k_devastation")
	if region:has_effect_bundle(D.KEY) and current ~= nil and current >= ends then
		apoc3k.trace("devastation: " .. key .. " already devastated until turn " .. current .. " (" .. why .. ")")
		return
	end
	cm:modify_region(key):apply_effect_bundle(D.KEY, turns)
	cm:set_saved_value("ends_" .. key, ends, "apoc3k_devastation")
	apoc3k.log("devastation: " .. key .. " devastated for " .. turns .. " turns (" .. why .. ")")
end

--- Any force (field army or garrison) by command queue index, or nil if it no longer exists.
local function force_by_cqi(cqi)
	local found
	C().each(cm:query_model():world():faction_list(), function(faction)
		C().each(faction:military_force_list(), function(force)
			if force:command_queue_index() == cqi then
				found = force
				return true
			end
		end)
		return found ~= nil
	end)
	return found
end

--- Characters of every army in the pending battle: attacker, defender and reinforcements
--- (pending_battle:secondary_attackers() / secondary_defenders(), as in CA's battle cache).
local function battle_sides(pb)
	local sides = { pb:attacker() }
	for _, getter in ipairs({ "secondary_attackers", "secondary_defenders" }) do
		local ok, list = pcall(function() return pb[getter](pb) end)
		if ok then
			C().each(list, function(char) table.insert(sides, char) end)
		end
	end
	table.insert(sides, 2, pb:defender())
	return sides
end

function D.on_pending_battle(context)
	local pb = cm:query_model():pending_battle()
	if C().is_null(pb) then
		return
	end
	local record = { forces = {} }
	for _, side in ipairs(battle_sides(pb)) do
		if not C().is_null(side) and side:has_military_force() then
			local force = side:military_force()
			local men = D.men(force)
			if men == nil then
				D.pending = nil
				return
			end
			record.forces[force:command_queue_index()] = men
			if record.fallback_region == nil and side:has_region() then
				record.fallback_region = side:region()
			end
		end
	end
	local ok, region = pcall(function() return pb:region() end)
	if ok and not C().is_null(region) then
		record.region = region
	else
		record.region = record.fallback_region
	end
	D.pending = record
end

function D.on_battle_completed(context)
	local record = D.pending
	D.pending = nil
	if record == nil then
		return
	end
	local lost = 0
	for cqi, before in pairs(record.forces) do
		local force = force_by_cqi(cqi)
		local after = 0
		if force ~= nil then
			after = D.men(force) or before
		end
		lost = lost + math.max(0, before - after)
	end
	D.last_casualties = lost
	apoc3k.trace("devastation: battle casualties " .. lost)
	if lost >= apoc3k.cfg("devastation.casualty_threshold") then
		D.devastate(record.region, D.duration_for(lost), lost .. " dead")
	end
end

function D.on_captured(context)
	if not apoc3k.cfg("devastation.sack_on_capture") then
		return
	end
	local region = context:garrison_residence():region()
	D.devastate(region, apoc3k.cfg("devastation.duration_min"), "captured")
end

function D.on_razed(context)
	local ok, region = pcall(function() return context:region() end)
	if not ok or C().is_null(region) then
		ok, region = pcall(function() return context:garrison_residence():region() end)
	end
	if ok then
		D.devastate(region, apoc3k.cfg("devastation.raze_duration"), "razed")
	else
		apoc3k.error("devastation: SettlementRazed context has no region: " .. tostring(region))
	end
end

function D.start()
	apoc3k.listen("apoc3k_devastation_pending", "PendingBattle", true, D.on_pending_battle)
	apoc3k.listen("apoc3k_devastation_completed", "BattleCompleted", true, D.on_battle_completed)
	apoc3k.listen("apoc3k_devastation_captured", "GarrisonOccupiedEvent", true, D.on_captured)
	apoc3k.listen("apoc3k_devastation_razed", "SettlementRazed", true, D.on_razed)
end
