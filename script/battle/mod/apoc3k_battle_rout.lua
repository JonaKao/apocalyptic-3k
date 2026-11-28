--[[
	Module 4: Lethal Rout Pursuits ("Massacre on the Run").

	Vanilla rout triggers are untouched. Every rout.scan_interval_ms (0.5 s), each routing
	unit that has a non-routing enemy within rout.pursuit_radius gets the hidden rout
	slaughter ability for battle.effect_duration_s (melee defence and shield block x0,
	armour cut, flee speed cut). Pursuers are found with a spatial grid of
	rout.grid_cell-metre cells, so each routing unit only looks at the 3x3 cells around it.
]]

apoc3k.rout = apoc3k.rout or {}
local R = apoc3k.rout
R.SLAUGHTER = "apoc3k_ability_rout_slaughter"

local function B()
	return apoc3k.battle
end

local function cell_of(pos, size)
	return math.floor(pos:get_x() / size), math.floor(pos:get_z() / size)
end

local function key(cx, cz)
	return cx .. ":" .. cz
end

--- grid[alliance][cell key] = { { rec = rec, pos = pos }, ... } of possible pursuers
function R.build_grid(records, size)
	local grid = {}
	for _, rec in ipairs(records) do
		if B().is_active(rec) and not rec.unit:is_routing() then
			local pos = rec.unit:position()
			local cx, cz = cell_of(pos, size)
			grid[rec.alliance] = grid[rec.alliance] or {}
			local cells = grid[rec.alliance]
			local k = key(cx, cz)
			cells[k] = cells[k] or {}
			table.insert(cells[k], { rec = rec, pos = pos })
		end
	end
	return grid
end

function R.enemy_within(rec, pos, grid, size, radius)
	local cx, cz = cell_of(pos, size)
	for alliance, cells in pairs(grid) do
		if alliance ~= rec.alliance then
			for dx = -1, 1 do
				for dz = -1, 1 do
					local bucket = cells[key(cx + dx, cz + dz)]
					if bucket then
						for _, other in ipairs(bucket) do
							if B().distance(pos, other.pos) <= radius then
								return true
							end
						end
					end
				end
			end
		end
	end
	return false
end

function R.scan()
	local size = apoc3k.cfg("rout.grid_cell")
	local radius = apoc3k.cfg("rout.pursuit_radius")
	local records = B().units()
	local grid = R.build_grid(records, size)
	for _, rec in ipairs(records) do
		if B().is_active(rec) and rec.unit:is_routing() then
			local pos = rec.unit:position()
			if R.enemy_within(rec, pos, grid, size, radius) then
				B().apply(rec, R.SLAUGHTER)
			end
		end
	end
end

function R.start()
	apoc3k.every("apoc3k_rout_scan", apoc3k.cfg("rout.scan_interval_ms"), R.scan)
end
