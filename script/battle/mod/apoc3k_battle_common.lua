--[[
	Apocalyptic Three Kingdoms: shared battle helpers (loaded before the module files and
	apocalyptic_battle.lua, which wires everything up).

	Engine calls used (verified in CA scripts, see docs/schema-notes.md):
	  bm:alliances():item(i):armies():item(j):units():item(k)  (1-based, :count())
	  unit:position():distance_xz(v), :number_of_men_alive(), :is_shattered(), :unique_ui_id()
	  army:create_unit_controller(), uc:add_units(unit),
	  uc:perform_special_ability(key, unit)  (CA benchmarks), uc:release_control()

	A battle "effect" is a hidden ability every land unit owns (tools/dbgen/abilities.py);
	apply(rec, key) triggers it on one unit.
]]

apoc3k.battle = apoc3k.battle or {}
local B = apoc3k.battle

B.controllers = {}   -- unique_ui_id -> unit controller (one per unit, reused)
B.failed_keys = {}   -- ability key -> true once a failure was logged
B.applied = {}       -- ability key -> number of successful applications (diagnostics)
B.held = {}          -- unique_ui_id -> true while a script order holds the unit (no release)

--- Every unit on the field as a record:
--- { unit, army, alliance (index), army_index, index, id }
function B.units()
	local out = {}
	local alliances = get_bm():alliances()
	for a = 1, alliances:count() do
		local armies = alliances:item(a):armies()
		for r = 1, armies:count() do
			local army = armies:item(r)
			local units = army:units()
			for i = 1, units:count() do
				local unit = units:item(i)
				table.insert(out, { unit = unit, army = army, alliance = a, army_index = r,
					index = i, id = unit:unique_ui_id() })
			end
		end
	end
	return out
end

--- Alive and not shattered (shattered units have left the fight for good).
function B.is_active(rec)
	local u = rec.unit
	return u:number_of_men_alive() > 0 and not u:is_shattered()
end

function B.distance(a, b)
	if a.distance_xz then
		return a:distance_xz(b)
	end
	return a:distance(b)
end

local function controller(rec)
	local uc = B.controllers[rec.id]
	if uc == nil then
		uc = rec.army:create_unit_controller()
		uc:add_units(rec.unit)
		B.controllers[rec.id] = uc
	end
	return uc
end
B.controller = controller

--- Trigger hidden ability `key` on one unit. Returns true on success. The first failure of
--- each ability is logged (e.g. if the engine binding differs); later ones stay quiet.
function B.apply(rec, key)
	local ok, err = pcall(function()
		local uc = controller(rec)
		uc:perform_special_ability(key, rec.unit)
		if not B.held[rec.id] then
			uc:release_control()
		end
	end)
	if ok then
		B.applied[key] = (B.applied[key] or 0) + 1
		return true
	end
	if not B.failed_keys[key] then
		B.failed_keys[key] = true
		apoc3k.error("ability " .. key .. " failed on unit " .. tostring(rec.id) .. ": " .. tostring(err))
	end
	return false
end
