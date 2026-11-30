--[[
	AI-3: Campaign AI winter and fervour guardrails (FactionTurnStart, AI factions only).

	For each field army of an AI faction standing in hostile land (a region not owned by the
	faction or an ally):
	  * Yellow Turbans with supplies (force:morale()) below ai.yt_supply_threshold in a region
	    whose fervour is below ai.yt_low_fervour head for the adjacent region with the most
	    fervour;
	  * otherwise, in winter with supplies below ai.winter_supply_threshold, the army heads for
	    the nearest friendly settlement, unless it is besieging a garrison no stronger than
	    ai.weak_garrison_ratio of its own men;
	  * if no friendly settlement exists, or the move order is unavailable, it makes camp
	    (MILITARY_FORCE_ACTIVE_STANCE_TYPE_SET_CAMP).
	The move (modify_character:walk_to) and stance (modify_military_force:change_stance)
	calls are engine names CA never uses (unverified): both are pcall'ed, a missing move order
	is logged once and replaced by making camp. Human factions are never touched.
]]

apoc3k.guardrails = apoc3k.guardrails or {}
local G = apoc3k.guardrails
G.CAMP = "MILITARY_FORCE_ACTIVE_STANCE_TYPE_SET_CAMP"

local function C()
	return apoc3k.campaign
end

local function hostile(army)
	return not C().friendly(army.faction_key, C().faction_key_of_region(army.region))
end

--- Garrison men in the army's region (armed citizenry of the region's owner).
local function garrison_men(army)
	local owner = C().faction_key_of_region(army.region)
	local total = 0
	C().each(cm:query_model():world():faction_list(), function(faction)
		if faction:name() == owner then
			C().each(faction:military_force_list(), function(force)
				if force:is_armed_citizenry() then
					local char = force:general_character()
					if not C().is_null(char) and char:has_region() and char:region():name() == army.region:name() then
						total = total + (apoc3k.devastation.men(force) or 0)
					end
				end
			end)
		end
	end)
	return total
end

function G.besieging_weak_garrison(army)
	local ok, besieging = pcall(function() return army.force:is_besieging() end)
	if not ok or not besieging then
		return false
	end
	local mine = apoc3k.devastation.men(army.force)
	if mine == nil or mine == 0 then
		return false
	end
	return garrison_men(army) <= mine * apoc3k.cfg("ai.weak_garrison_ratio")
end

function G.camp(army, why)
	if army.force:active_stance() == G.CAMP then
		return
	end
	local ok, err = pcall(function() cm:modify_military_force(army.force):change_stance(G.CAMP) end)
	if ok then
		apoc3k.log("guardrails: AI force " .. tostring(army.force:command_queue_index()) .. " makes camp (" .. why .. ")")
	else
		apoc3k.error("guardrails: could not change stance: " .. tostring(err))
	end
end

function G.move(army, x, y, why)
	local ok, err = pcall(function() cm:modify_character(army.char):walk_to(x, y) end)
	if ok then
		apoc3k.log("guardrails: AI force " .. tostring(army.force:command_queue_index()) .. " falls back ("
			.. why .. ")")
		return true
	end
	if not G.move_logged then
		G.move_logged = true
		apoc3k.log("guardrails: move order not available (" .. tostring(err) .. "); AI armies make camp instead")
	end
	G.camp(army, why)
	return false
end

--- Adjacent region with the most fervour, and its settlement position.
local function best_fervour_neighbour(army)
	local best, best_v
	C().each(army.region:adjacent_region_list(), function(region)
		local v = apoc3k.fervour.value(region)
		if v ~= nil and (best_v == nil or v > best_v) then
			best, best_v = region, v
		end
	end)
	return best
end

function G.check_army(army)
	if not hostile(army) then
		return
	end
	local supplies = army.force:morale()
	if apoc3k.fervour.is_yt(army.faction) and supplies < apoc3k.cfg("ai.yt_supply_threshold") then
		local here = apoc3k.fervour.value(army.region)
		if here ~= nil and here < apoc3k.cfg("ai.yt_low_fervour") then
			local target = best_fervour_neighbour(army)
			local x, y
			if target then
				x, y = C().settlement_xy(target)
			end
			if x then
				G.move(army, x, y, "Yellow Turbans seek fervour")
				return
			end
		end
	end
	if cm:query_model():season() == "season_winter" and supplies < apoc3k.cfg("ai.winter_supply_threshold")
		and not G.besieging_weak_garrison(army) then
		local x, y = apoc3k.supply.nearest_friendly_settlement(army)
		if x then
			G.move(army, x, y, "winter, low supplies")
		else
			G.camp(army, "winter, low supplies, no friendly settlement")
		end
	end
end

function G.on_faction_turn_start(context)
	local faction = context:faction()
	if C().is_null(faction) or faction:is_human() then
		return
	end
	C().each(faction:military_force_list(), function(force)
		local army = C().army(force)
		if army then
			apoc3k.safe("guardrails.check_army", G.check_army)(army)
		end
	end)
end

function G.start()
	apoc3k.listen("apoc3k_guardrails", "FactionTurnStart", true, G.on_faction_turn_start)
end
