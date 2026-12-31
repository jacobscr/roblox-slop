--!strict
-- Runs every *.spec module under ReplicatedStorage.StarPals.Shared.Tests inside Roblox Studio
-- (execute_luau or command bar). Prints PASS/FAIL per spec and returns { passed, failed, specsFailed }.
-- Works on an unparented clone, so freshly synced sources are used instead of cached modules.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local MAX_MESSAGES = 10 -- failure lines printed per spec

local starPals = ReplicatedStorage:FindFirstChild("StarPals")
assert(starPals, "ReplicatedStorage.StarPals is missing. Run the sync first.")
local source = starPals:FindFirstChild("Shared")
assert(source, "ReplicatedStorage.StarPals.Shared is missing. Run the sync first.")

local shared = source:Clone()
local testFolder = shared:FindFirstChild("Tests")
assert(testFolder, "Shared.Tests is missing. Run the sync first.")

local specs: { ModuleScript } = {}
for _, child in testFolder:GetDescendants() do
	if child:IsA("ModuleScript") and string.match(child.Name, "%.spec$") then
		table.insert(specs, child)
	end
end
table.sort(specs, function(a: ModuleScript, b: ModuleScript): boolean
	return a.Name < b.Name
end)

local totalPassed, totalFailed, specsFailed = 0, 0, 0

for _, spec in specs do
	local passed, failed = 0, 0
	local messages: { string } = {}

	local function report(good: boolean, message: string)
		if good then
			passed += 1
		else
			failed += 1
			if #messages < MAX_MESSAGES then
				table.insert(messages, message)
			end
		end
	end

	local t = {
		ok = function(condition: any, message: string?)
			report(not not condition, message or "expected a true value")
		end,
		eq = function(a: any, b: any, message: string?)
			report(a == b, `{message or "eq"}: got {tostring(a)}, expected {tostring(b)}`)
		end,
		near = function(a: number, b: number, eps: number, message: string?)
			report(math.abs(a - b) <= eps, `{message or "near"}: got {a}, expected {b} +- {eps}`)
		end,
	}

	local good, problem = pcall(function()
		local run = (require :: any)(spec)
		run(t)
	end)
	if not good then
		failed += 1
		table.insert(messages, "ERROR " .. tostring(problem))
	end

	totalPassed += passed
	totalFailed += failed
	if failed > 0 then
		specsFailed += 1
	end
	print(`{if failed == 0 then "PASS" else "FAIL"} {spec.Name}: {passed} ok, {failed} failed`)
	for _, message in messages do
		print("    " .. message)
	end
	task.wait() -- keep Studio responsive between specs
end

shared:Destroy()

if #specs == 0 then
	print("FAIL no *.spec modules found")
	specsFailed += 1
end
print(`SUMMARY {#specs} specs, {totalPassed} ok, {totalFailed} failed`)

return { passed = totalPassed, failed = totalFailed, specsFailed = specsFailed }
