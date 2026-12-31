-- Runs src/shared/Tests/*.spec.luau without Roblox Studio, with Lune (https://lune-org.github.io/docs, tested with 0.10.5):
--   lune run tools/run_specs_lune.luau [name of a spec ...]
-- Same checks as tools/run_tests.luau. Only pure modules work here: no physics, no UI, no replication.
-- A green run here never replaces the run in Studio.

local process = require("@lune/process")

local modules = require("./lune_modules")

local MAX_MESSAGES = 10
local shared, import = modules.shared, modules.import

local wanted = process.args
local names = {}
for name in shared.Children.Tests.Children do
	if string.match(name, "%.spec$") and (#wanted == 0 or table.find(wanted, (string.gsub(name, "%.spec$", "")))) then
		table.insert(names, name)
	end
end
table.sort(names)

local totalPassed, totalFailed = 0, 0
for _, name in names do
	local passed, failed, messages = 0, 0, {}
	local function report(good, message)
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
		ok = function(condition, message)
			report(not not condition, message or "expected a true value")
		end,
		eq = function(a, b, message)
			report(a == b, `{message or "eq"}: got {a}, expected {b}`)
		end,
		near = function(a, b, eps, message)
			report(math.abs(a - b) <= eps, `{message or "near"}: got {a}, expected {b} +- {eps}`)
		end,
	}
	local good, problem = pcall(function()
		import(shared.Children.Tests.Children[name])(t)
	end)
	if not good then
		failed += 1
		table.insert(messages, `ERROR {problem}`)
	end
	totalPassed += passed
	totalFailed += failed
	print(`{if failed == 0 then "PASS" else "FAIL"} {name}: {passed} ok, {failed} failed`)
	for _, message in messages do
		print("    " .. message)
	end
end
print(`SUMMARY {#names} specs, {totalPassed} ok, {totalFailed} failed`)
process.exit(if totalFailed == 0 and #names > 0 then 0 else 1)
