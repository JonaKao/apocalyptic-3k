--[[
	Module 5: Retinue "Decapitation Shock", and AI-4: AI general preservation (battle).

	Retinues: no battle API links a unit to its general, so each army is read in unit order:
	a general (unit_class "com", as in CA's advice scripts) owns the next
	decapitation.retinue_size non-general units, up to the next general. The mapping is
	logged at battle start so it can be checked in game (docs/ingame-tests.md).

	Every ai.general_scan_interval_ms:
	  * a general that died (no men left) or shattered gives each living unit of his retinue
	    the hidden command collapse ability once (it lasts decapitation.duration_s, 60 s:
	    melee defence and bracing halved, morale cut);
	  * an AI general (not in the player's alliance, bm:local_alliance()) below
	    ai.general_retreat_hp of his hit points, and not routing, is ordered once to fall back
	    ai.general_retreat_distance metres away from the enemy's centre, and handed back to
	    the AI after ai.general_retreat_hold_s.
]]

apoc3k.command = apoc3k.command or {}
local C = apoc3k.command
C.COLLAPSE = "apoc3k_ability_command_collapse"

local function B()
	return apoc3k.battle
end

local function is_general(rec)
	local ok, class = pcall(function() return rec.unit:unit_class() end)
	return ok and class == "com"
end

--- Build C.retinues[general_id] = { general = rec, units = { rec, ... }, fired = false }
function C.init()
	C.retinues, C.ordered = {}, {}
	local size = apoc3k.cfg("decapitation.retinue_size")
	local current
	local last_army
	local generals, mapped = 0, 0
	for _, rec in ipairs(B().units()) do
		if rec.army ~= last_army then
			current, last_army = nil, rec.army
		end
		if is_general(rec) then
			current = { general = rec, units = {}, fired = false }
			C.retinues[rec.id] = current
			generals = generals + 1
		elseif current and #current.units < size then
			table.insert(current.units, rec)
			mapped = mapped + 1
		end
	end
	apoc3k.log("command: retinues mapped: " .. generals .. " generals, " .. mapped .. " units")
	for id, r in pairs(C.retinues) do
		local ids = {}
		for _, u in ipairs(r.units) do table.insert(ids, tostring(u.id)) end
		apoc3k.trace("command: general " .. tostring(id) .. " -> " .. table.concat(ids, ","))
	end
end

local function enemy_centre(alliance)
	local x, z, n = 0, 0, 0
	for _, rec in ipairs(B().units()) do
		if rec.alliance ~= alliance and B().is_active(rec) then
			local p = rec.unit:position()
			x, z, n = x + p:get_x(), z + p:get_z(), n + 1
		end
	end
	if n == 0 then
		return nil
	end
	return x / n, z / n
end

function C.retreat(rec)
	local ex, ez = enemy_centre(rec.alliance)
	if ex == nil then
		return
	end
	local p = rec.unit:position()
	local dx, dz = p:get_x() - ex, p:get_z() - ez
	local len = math.sqrt(dx * dx + dz * dz)
	if len == 0 then
		dx, dz, len = 0, -1, 1
	end
	local d = apoc3k.cfg("ai.general_retreat_distance")
	local dest = v(p:get_x() + dx / len * d, p:get_z() + dz / len * d)
	local uc = B().controller(rec)
	B().held[rec.id] = true
	uc:goto_location(dest, true)
	apoc3k.log("command: AI general " .. tostring(rec.id) .. " at " ..
		string.format("%.2f", rec.unit:unary_hitpoints()) .. " hp falls back")
	apoc3k.after("apoc3k_general_release_" .. tostring(rec.id), apoc3k.cfg("ai.general_retreat_hold_s") * 1000, -- apoc3k:allow-number s to ms
		function()
			B().held[rec.id] = nil
			uc:release_control()
		end)
end

function C.scan()
	if C.retinues == nil then
		C.init()
	end
	local player = get_bm():local_alliance()
	local threshold = apoc3k.cfg("ai.general_retreat_hp")
	for id, r in pairs(C.retinues) do
		local g = r.general
		local dead = g.unit:number_of_men_alive() <= 0 or g.unit:is_shattered()
		if dead and not r.fired then
			r.fired = true
			local n = 0
			for _, rec in ipairs(r.units) do
				if B().is_active(rec) and B().apply(rec, C.COLLAPSE) then
					n = n + 1
				end
			end
			apoc3k.log("command: general " .. tostring(id) .. " lost, command collapse on " .. n .. " units")
		elseif not dead and g.alliance ~= player and not C.ordered[id]
			and not g.unit:is_routing() and g.unit:unary_hitpoints() < threshold then
			C.ordered[id] = true
			C.retreat(g)
		end
	end
end

function C.start()
	C.init()
	apoc3k.every("apoc3k_command_scan", apoc3k.cfg("ai.general_scan_interval_ms"), C.scan)
end
