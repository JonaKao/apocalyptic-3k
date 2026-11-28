--[[
	Apocalyptic Three Kingdoms: battle entry point (spec 5, step 2).

	CA's battle mod loader only loads this folder; it does not call per-file functions
	(docs/schema-notes.md finding 9), and the order it loads files in is not known. So this
	file schedules the start for the first battle tick (bm:callback with no delay), when
	every mod file has been loaded, and starts each module at most once.
]]

function apoc3k_battle_start()
	if apoc3k.battle_started then
		return
	end
	apoc3k.battle_started = true
	local started = {}
	for _, name in ipairs({ "fire", "rout", "command" }) do
		local module = apoc3k[name]
		if module and module.start then
			-- each module starts on its own, so one failure cannot stop the others
			if apoc3k.safe("start " .. name, function() module.start() return true end)() then
				table.insert(started, name)
			end
		else
			apoc3k.error("battle module " .. name .. " not loaded")
		end
	end
	apoc3k.log("battle modules started: " .. table.concat(started, ", "))
end

if apoc3k.is_battle() and not apoc3k.battle_start_scheduled then
	apoc3k.battle_start_scheduled = true
	apoc3k.after("apoc3k_battle_start", 0, apoc3k_battle_start)
end
