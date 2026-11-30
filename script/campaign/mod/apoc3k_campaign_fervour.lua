--[[
	Module 10: Yellow Turban Fervour guerrilla logistics (campaign).

	For Yellow Turban armies (subculture in fervour.subcultures; 3K has only
	3k_main_subculture_yellow_turban) on CharacterTurnStart / CharacterFinishedMovingEvent:
	  * the regional fervour (region:pooled_resources():resource(fervour.resource_key):value())
	    picks exactly one tier bundle apoc3k_bundle_fervour_tier_<i> (highest tier whose min the
	    value reaches; none below the first), cancelling part of the hostile supply drain;
	  * in a region with Devastated Land the tier is capped at fervour.devastation_cap_tier;
	  * supply hooks (registered in apoc3k.supply on start): a region with fervour at or above
	    fervour.virtual_node_threshold counts as a supply source for Yellow Turbans even if an
	    enemy owns it, and an army standing in such a region is never severed.
	The regional fervour resource only exists in the Mandate of Heaven campaign (the 190
	campaign disables it): elsewhere the module logs once and does nothing.
]]

apoc3k.fervour = apoc3k.fervour or {}
local V = apoc3k.fervour

local function C()
	return apoc3k.campaign
end

function V.is_yt(faction)
	if C().is_null(faction) then
		return false
	end
	local sub = faction:subculture()
	for _, k in ipairs(apoc3k.cfg("fervour.subcultures")) do
		if sub == k then
			return true
		end
	end
	return false
end

--- Regional fervour 0..100, or nil if the resource does not exist in this campaign.
function V.value(region)
	local ok, v = pcall(function()
		local res = region:pooled_resources():resource(apoc3k.cfg("fervour.resource_key"))
		if C().is_null(res) then
			return nil
		end
		return res:value()
	end)
	if ok and v ~= nil then
		return v
	end
	if not V.missing_logged then
		V.missing_logged = true
		apoc3k.log("fervour: regional fervour not available in this campaign; Yellow Turban fervour logistics inactive")
	end
	return nil
end

--- Tier index for a fervour value (nil below the first tier), capped when devastated.
function V.tier_for(value, devastated)
	local tier
	for i, t in ipairs(apoc3k.cfg("fervour.tiers")) do
		if value >= t.min then
			tier = i
		end
	end
	local cap = apoc3k.cfg("fervour.devastation_cap_tier")
	if tier ~= nil and devastated and tier > cap then
		tier = cap
	end
	return tier
end

function V.devastated(region)
	return region:has_effect_bundle("apoc3k_bundle_devastated_land")
end

--- Set exactly the right tier bundle (or none) on one force.
function V.update(force)
	local army = C().army(force)
	if army == nil or not V.is_yt(army.faction) then
		return
	end
	local value = V.value(army.region)
	local tier = nil
	if value ~= nil then
		tier = V.tier_for(value, V.devastated(army.region))
	end
	for i = 1, #apoc3k.cfg("fervour.tiers") do
		C().set_force_bundle(force, "apoc3k_bundle_fervour_tier_" .. i, i == tier)
	end
end

function V.on_character(context)
	local char = context:query_character()
	if C().is_null(char) or not char:has_military_force() then
		return
	end
	V.update(char:military_force())
end

local function high_fervour(region)
	local v = V.value(region)
	return v ~= nil and v >= apoc3k.cfg("fervour.virtual_node_threshold")
end

--- Virtual supply node: a high-fervour region feeds Yellow Turban armies.
function V.source_hook(region, army)
	return V.is_yt(army.faction) and high_fervour(region)
end

--- No corridor check for a Yellow Turban army standing in a high-fervour region.
function V.corridor_bypass_hook(army)
	return V.is_yt(army.faction) and high_fervour(army.region)
end

function V.start()
	local S = apoc3k.supply
	if not V.hooks_registered then
		V.hooks_registered = true
		table.insert(S.source_hooks, V.source_hook)
		table.insert(S.corridor_bypass_hooks, V.corridor_bypass_hook)
	end
end
