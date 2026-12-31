--!strict
-- Tiny typed signal for server and client.
--   local caught: Signal.Signal<Player, string> = Signal.new()
-- Handlers run in their own thread, in connection order; an error in one never stops the others.

export type Connection = { Disconnect: (self: Connection) -> () }
export type Signal<T...> = {
	Connect: (self: Signal<T...>, handler: (T...) -> ()) -> Connection,
	Once: (self: Signal<T...>, handler: (T...) -> ()) -> Connection,
	Fire: (self: Signal<T...>, T...) -> (),
	Wait: (self: Signal<T...>) -> T...,
	Destroy: (self: Signal<T...>) -> (),
}

local ConnectionClass = {}
ConnectionClass.__index = ConnectionClass

function ConnectionClass.Disconnect(self: any)
	if not self._connected then
		return
	end
	self._connected = false
	local list = self._owner._list
	local index = table.find(list, self)
	if index then
		table.remove(list, index)
	end
end

local SignalClass = {}
SignalClass.__index = SignalClass

function SignalClass.Connect(self: any, handler: any): any
	assert(type(handler) == "function", "Signal:Connect needs a function")
	local connection = setmetatable({ _connected = true, _handler = handler, _owner = self }, ConnectionClass)
	if self._destroyed then
		connection._connected = false
	else
		table.insert(self._list, connection)
	end
	return connection
end

function SignalClass.Once(self: any, handler: any): any
	local connection: any = nil
	connection = SignalClass.Connect(self, function(...: any)
		connection:Disconnect()
		handler(...)
	end)
	return connection
end

function SignalClass.Fire(self: any, ...: any)
	-- The copy keeps the loop stable when a handler connects or disconnects.
	for _, connection in table.clone(self._list) do
		if connection._connected then
			task.spawn(connection._handler, ...)
		end
	end
end

-- Yields until the next Fire. A thread waiting on a destroyed signal never resumes.
function SignalClass.Wait(self: any): ...any
	local thread = coroutine.running()
	SignalClass.Once(self, function(...: any)
		task.spawn(thread, ...)
	end)
	return coroutine.yield()
end

function SignalClass.Destroy(self: any)
	self._destroyed = true
	for _, connection in self._list do
		connection._connected = false
	end
	table.clear(self._list)
end

local Signal = {}

function Signal.new<T...>(): Signal<T...>
	return setmetatable({ _list = {}, _destroyed = false }, SignalClass) :: any
end

return table.freeze(Signal)
