--[[
	Apocalyptic Three Kingdoms: every tuning number lives here (spec section 1).

	This file is used twice:
	  * build.py splits it per Workshop pack (tools/packs.py): each pack ships only its
	    sections as script/_lib/mod/apoc3k_config_<pack>.lua, read by its scripts at runtime.
	  * At build time tools/gen_db.py reads it (through lupa) to compute the DB overrides.
	    Changing a DB-backed number means: edit here, then run python3 build.py.

	Multipliers (*_mult) apply to the vanilla value. Distances are metres in battle and
	campaign-map units on the campaign map. Durations are seconds in battle and turns
	on the campaign map.

	Must stay plain Lua 5.1 data: no game API calls.
]]

APOC3K_CONFIG = {
	version = "0.1.0",

	log = {
		enabled = true,            -- write diagnostics to lua_mod_log.txt (game folder)
		prefix = "[apoc3k]",
		verbose = false,           -- per-unit / per-army trace lines (noisy)
	},

	-- Module 1: Massive Battle Scale (DB) ---------------------------------------
	scale = {
		profile = "baseline",      -- "baseline" (1.5x) or "stress" (2.0x)
		profiles = {
			-- multipliers on the vanilla Ultra entity counts (most infantry 160, cavalry 40)
			baseline = { infantry = 1.5, cavalry = 1.5, other = 1.0 },
			stress   = { infantry = 2.0, cavalry = 2.0, other = 1.0 },
		},
		spacing_mult = 0.9,               -- denser lines so the wider unit fits (land_units spacing)
		reinforcement_radius_mult = 1.5,  -- campaign reinforcement radius
	},

	-- Module 2: Devastating Fire & Containment ----------------------------------
	fire = {
		spread_mult = 2.0,          -- propagation chance up, propagation interval down
		ignition_mult = 2.0,        -- catch-fire chance up, ignition damping down
		burn_damage_mult = 1.5,     -- building fire damage
		fire_damages_troops = true, -- turn off "fire damage only applies to siege equipment"
		grass_burn_rate = 1.0,      -- ground_types burn_rate for grass / scrub
		grass_min_threshold = 0.0,
		scrub_min_threshold = 20.0,
		wood_min_threshold = 20.0,
		containment_radius = 22.0,  -- metres (spec: 20-25)
		scan_interval_ms = 1000,    -- 1.0 s scan
		-- The engine's own burning-ground phase (3k_main_vegetation_fire_spread: morale -10,
		-- fatigue_change_ratio 0.05, an additive ratio) is scaled by these; the scripted
		-- building-fire shock uses the same scaled values.
		ground_morale_mult = 1.5,   -- morale hit in / next to flames (-10 -> -15)
		fatigue_mult = 1.3,         -- extra fatigue in flames (ratio 0.05 -> 0.065)
		containment_fire_resist = 25, -- fire resistance granted by the containment ability
		containment_morale_bonus = 15, -- cancels the fire shock for units fighting the fire
		shock_radius = 8.0,          -- metres: "in or adjacent to" a fire source
		extinguish_after_s = 20,     -- seconds of containment that put out a burning building
		extinguish_min_units = 2,    -- units containing at once for that to count
	},

	-- Battle scripts (shared) ----------------------------------------------------------
	battle = {
		-- hidden "effect bundle" abilities last a little longer than one scan and are
		-- re-applied every scan while their condition holds, so they lapse quickly after
		effect_duration_s = 1.5,
		ability_recharge_s = 0.5,
		unique_id_base = 2120000000, -- unique_id range for the mod's abilities (vanilla max 2119699978)
	},

	-- Module 3: High-Lethality Combat --------------------------------------------
	lethality = {
		melee_damage_mult = 1.35,
		melee_ap_mult = 1.5,
		melee_defence_mult = 0.85,
		shield_mult = 0.85,          -- missile block chance of shields
		missile_velocity_mult = 1.15,
		missile_damage_mult = 1.3,
		missile_ap_mult = 1.4,
		casualty_morale_mult = 1.3,  -- recent-casualty morale penalties (replaces morale_damage)
		cavalry_mass_mult = 1.3,
		charge_bonus_mult = 1.25,
		charge_speed_mult = 1.1,
	},

	-- Module 4: Lethal Rout Pursuits -----------------------------------------------
	rout = {
		rally_shatter_after_routs = 2,     -- vanilla 4
		shatter_first_rout_casualties = 0.25, -- vanilla 0.35
		shatter_second_rout_casualties = 0.35, -- vanilla 0.5
		pursuit_charge_bonus_mult = 1.5,
		scan_interval_ms = 500,      -- 0.5 s scan
		pursuit_radius = 20.0,       -- metres to nearest enemy
		grid_cell = 40.0,            -- spatial grid cell size (>= pursuit_radius)
		melee_defence_mult = 0.0,    -- set to 0 while closely pursued
		armour_mult = 0.35,          -- 50-75% less armour mitigation
		speed_mult = 0.88,           -- -10..-15% flee speed
		missile_block_mult = 0.0,
	},

	-- Module 5: Retinue Decapitation Shock -------------------------------------------
	decapitation = {
		duration_s = 60,
		melee_defence_mult = 0.5,
		charge_resist_mult = 0.5,    -- bracing
		-- morale can only be changed additively by abilities (vanilla uses stat_morale "add"
		-- only), so "morale halved" is approximated with a large flat cut
		morale_penalty = -20,
		retinue_size = 6,            -- units per general (3 generals x 6 units)
	},

	-- Module 6: Lethal Fatigue -------------------------------------------------------
	fatigue = {
		accumulation_mult = 1.4,     -- sprint / charge / melee / shooting (spec 1.3-1.5x)
		-- must fall Tired > Very Tired > Exhausted (checks/f03_battle_db.py)
		tired_speed = 0.78,          -- vanilla 0.80
		very_tired_speed = 0.7,      -- vanilla 0.75
		exhausted_speed = 0.6,       -- vanilla 0.70
		tired_defence = 0.9,         -- melee defence multiplier (vanilla none)
		very_tired_defence = 0.75,   -- vanilla none
		exhausted_defence = 0.6,     -- vanilla 0.70
	},

	-- Module 7: Scarce Supplies & Interdiction -------------------------------------
	supply = {
		max = 48,                    -- vanilla 100 (spec 45-50)
		start = 40,                  -- vanilla 60, must be <= max
		low_level = 15,              -- vanilla 30
		hostile_drain_mult = 1.0,    -- vanilla drains already -20..-40 (see schema-notes)
		zero_attrition_mult = 1.5,   -- low / very low supply attrition damage per turn
		zero_morale_mult = 1.5,      -- vanilla's own 0-supply battle morale penalty (-8) x this
		zero_begin_fatigue_level = 3, -- they start battles this tired (vanilla effect levels 3-5)
	},
	interdiction = {
		corridor_radius = 25,        -- campaign units: enemy this close to the supply line cuts it
		city_proximity = 12,         -- inside this distance of a friendly settlement: never cut
		enemy_search_radius = 120,   -- only enemies this close to the army are tested
		drain_human = -30,
		drain_ai = -18,              -- AI reaction buffer (AI-2)
		movement_mult = 0.85,        -- -15% campaign movement
		bfs_max_nodes = 400,         -- safety cap for the region graph search (hit = not encircled)
	},

	-- Module 8: Scorched Earth ----------------------------------------------------------
	devastation = {
		casualty_threshold = 3000,
		duration_min = 4,
		duration_max = 6,
		big_battle_casualties = 6000, -- at or above: duration_max (linear in between)
		sack_on_capture = true,       -- 3K's capture event does not say whether a city was looted:
		                              -- true = every capture devastates (duration_min turns)
		raze_duration = 6,            -- turns of devastation after razing a settlement
		replenishment_mult = 0.5,
		income_mult = 0.6,           -- -40% income (gdp)
		food_mult = 0.6,             -- -40% food
		supply_drain = -15,
	},

	-- Module 9: Brutal Seasons ----------------------------------------------------------
	seasons = {
		winter_drain_mult = 1.6,
		winter_movement_mult = 0.8,
		dry_fire_mult = 1.5,          -- late summer / autumn battle flammability
		dry_seasons = { "season_summer", "season_autumn" },
	},

	-- Module 10: Yellow Turban Fervour ----------------------------------------------------
	fervour = {
		resource_key = "3k_dlc04_pooled_resource_fervour_regional",
		subcultures = { "3k_main_subculture_yellow_turban" },
		-- inclusive lower bound, hostile-drain offset (fraction of the drain cancelled)
		tiers = {
			{ min = 50, offset = 0.25 },
			{ min = 65, offset = 0.50 },
			{ min = 80, offset = 0.80 },
			{ min = 95, offset = 1.00, forage = 3 },
		},
		-- the tier bundles cancel offset x drain_base of the hostile-territory drain (vanilla
		-- drain is -20 / -30 / -40 by difficulty; 30 = normal)
		drain_base = 30,
		virtual_node_threshold = 75,
		devastation_cap_tier = 1,
	},

	-- AI safeguards ----------------------------------------------------------------------
	ai = {
		winter_supply_threshold = 30,
		yt_supply_threshold = 35,
		yt_low_fervour = 50,
		weak_garrison_ratio = 0.5,    -- besieging a garrison this weak or weaker: keep going
		general_retreat_hp = 0.35,
		general_scan_interval_ms = 1000,
		general_retreat_distance = 150, -- metres back toward the army's rear
		general_retreat_hold_s = 30,  -- script keeps the general this long, then returns him to the AI
	},
}
