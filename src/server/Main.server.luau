--!strict
-- The only server Script. Order matters: remotes, services, then player data.

local Ports = script.Parent:WaitForChild("Ports")
require(Ports:WaitForChild("NetPort"))
local DataPort = require(Ports:WaitForChild("DataPort"))

-- Services go here. Each one connects its handlers before the first profile loads.

DataPort.start()
