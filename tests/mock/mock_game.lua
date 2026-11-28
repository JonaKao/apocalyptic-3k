--[[
	Mock of the Three Kingdoms script environment for offline tests (Lua 5.1 via lupa).

	Models only what the mod calls, with the names verified in docs/schema-notes.md:
	  core:add_listener / remove_listener / is_battle / is_campaign
	  get_bm() -> bm:repeat_callback / callback / remove_process / out
	  ModLog(text), APOC3K_LOG_WRITER(text) (captures the mod's log lines)
	Later features add battle units and campaign interfaces in their own mock files.

	Test helpers:
	  mock.reset(mode)        mode = "battle" | "campaign"
	  mock.fire(event, ctx)   run listeners of an event (condition first, like the game)
	  mock.advance(ms)        advance battle time, running due timers in order
	  mock.log                lines written with ModLog
]]

mock = {}

function mock.reset(mode)
	mock.mode = mode or "battle"
	mock.log = {}
	mock.listeners = {}
	mock.timers = {}
	mock.now = 0
	mock.timer_seq = 0
end

-- The mod writes its own log lines; tests capture them here instead of the file.
function APOC3K_LOG_WRITER(text)
	table.insert(mock.log, text)
end

function ModLog(text)
	table.insert(mock.log, text)
end

function out(text)
	-- CA's console output; tests ignore it
end

function script_error(text)
	error("script_error: " .. tostring(text))
end

core = {}

function core:is_battle()
	return mock.mode == "battle"
end

function core:is_campaign()
	return mock.mode == "campaign"
end

function core:add_listener(name, event, condition, callback, persistent)
	assert(type(name) == "string", "listener name must be a string")
	assert(type(event) == "string", "event must be a string")
	assert(type(callback) == "function", "callback must be a function")
	table.insert(mock.listeners, { name = name, event = event, condition = condition,
		callback = callback, persistent = persistent })
end

function core:remove_listener(name)
	for i = #mock.listeners, 1, -1 do
		if mock.listeners[i].name == name then
			table.remove(mock.listeners, i)
		end
	end
end

function mock.fire(event, context)
	local fired = 0
	local snapshot = {}
	for _, l in ipairs(mock.listeners) do
		table.insert(snapshot, l)
	end
	for _, l in ipairs(snapshot) do
		if l.event == event then
			local pass = l.condition == true or (type(l.condition) == "function" and l.condition(context))
			if pass then
				l.callback(context)
				fired = fired + 1
				if not l.persistent then
					core:remove_listener(l.name)
				end
			end
		end
	end
	return fired
end

function mock.count_listeners(event)
	local n = 0
	for _, l in ipairs(mock.listeners) do
		if l.event == event then
			n = n + 1
		end
	end
	return n
end

local bm = {}

function bm:repeat_callback(fn, interval, name)
	assert(type(fn) == "function", "repeat_callback needs a function")
	assert(type(interval) == "number" and interval > 0, "repeat_callback needs an interval")
	mock.timer_seq = mock.timer_seq + 1
	table.insert(mock.timers, { fn = fn, interval = interval, due = mock.now + interval,
		name = name, repeating = true, seq = mock.timer_seq })
end

function bm:callback(fn, delay, name)
	assert(type(fn) == "function", "callback needs a function")
	mock.timer_seq = mock.timer_seq + 1
	table.insert(mock.timers, { fn = fn, interval = delay or 0, due = mock.now + (delay or 0),
		name = name, repeating = false, seq = mock.timer_seq })
end

function bm:remove_process(name)
	for i = #mock.timers, 1, -1 do
		if mock.timers[i].name == name then
			table.remove(mock.timers, i)
		end
	end
end

function bm:out(text) end

function get_bm()
	return bm
end

function mock.advance(ms)
	local target = mock.now + ms
	while true do
		local next_timer, idx = nil, nil
		for i, t in ipairs(mock.timers) do
			if t.due <= target and (next_timer == nil or t.due < next_timer.due
				or (t.due == next_timer.due and t.seq < next_timer.seq)) then
				next_timer, idx = t, i
			end
		end
		if next_timer == nil then
			break
		end
		mock.now = next_timer.due
		if next_timer.repeating then
			next_timer.due = next_timer.due + next_timer.interval
		else
			table.remove(mock.timers, idx)
		end
		next_timer.fn()
	end
	mock.now = target
end

function mock.timer_names()
	local names = {}
	for _, t in ipairs(mock.timers) do
		table.insert(names, t.name)
	end
	return names
end

mock.reset("battle")
