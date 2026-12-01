--[[
	Apocalyptic Three Kingdoms: battle entry point (spec 5, step 2).

	CA's battle mod loader only loads this folder; it does not call per-file functions
	(docs/schema-notes.md finding 9), and the order it loads files in is not known. So this
	file schedules the start for the first battle tick (bm:callback with no delay), when
	every mod file has been loaded, and starts each module at most once.

	The mod ships as separate Workshop packs (tools/packs.py): this file is byte-identical in
	apoc3k_fire and apoc3k_rout_command, and each starts only the modules whose files are
	loaded. A module that is missing belongs to a pack that is not enabled: that is normal,
	not an error.
]]

--- Names of the enabled Apocalyptic 3K packs (each pack's config registers itself).
function apoc3k_enabled_packs()
	local names = {}
	for name in pairs((APOC3K_CONFIG and APOC3K_CONFIG.packs) or {}) do
		table.insert(names, name)
	end
	table.sort(names)
	return table.concat(names, ", ")
end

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
			apoc3k.trace("battle module " .. name .. " not enabled (its pack is not installed)")
		end
	end
	apoc3k.log("packs enabled: " .. apoc3k_enabled_packs())
	apoc3k.log("battle modules started: " .. table.concat(started, ", "))
end

if apoc3k.is_battle() and not apoc3k.battle_start_scheduled then
	apoc3k.battle_start_scheduled = true
	apoc3k.after("apoc3k_battle_start", 0, apoc3k_battle_start)
end
