--[[
	Apocalyptic Three Kingdoms: campaign entry point (spec 5, step 3).

	CA's campaign mod loader calls the function named after this file on the first tick
	after the world is created (lib_mod_loader.lua, execute_mods), when every mod file is
	loaded. It registers the listeners once; each listener dispatches to the modules, which
	are looked up when the event fires.

	CharacterFinishedMovingEvent exists in the engine but CA never uses it (unverified), so
	every check also runs on CharacterTurnStart.
]]

local function character_event(context)
	apoc3k.supply.on_character(context)
end

function apocalyptic_campaign()
	if apoc3k.campaign_started then
		return
	end
	apoc3k.campaign_started = true
	apoc3k.listen("apoc3k_character_turn_start", "CharacterTurnStart", true, character_event)
	apoc3k.listen("apoc3k_character_moved", "CharacterFinishedMovingEvent", true, character_event)
	apoc3k.log("campaign modules started: supply")
end
