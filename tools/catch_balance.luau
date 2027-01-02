-- How hard is a catch? Plays the real rules (Logic/CatchSim, Logic/LureSim) with three kinds of made-up players:
--   lune run tools/catch_balance.luau          prints the tables
--   lune run tools/catch_balance.luau write    also writes tools/catch_balance.json, which tools/pacing_sim.py reads
-- The players are an assumption, nobody has been measured. Run it after every change of Rarities, Gear, Tempers or Economy.

local fs = require("@lune/fs")
local process = require("@lune/process")
local serde = require("@lune/serde")
local modules = require("./lune_modules")
local shared = modules.shared.Children
local import = modules.import
local Rarities = import(shared.Config.Children.Rarities)
local Tempers = import(shared.Config.Children.Tempers)
local Aliens = import(shared.Config.Children.Aliens)
local CatchSim = import(shared.Logic.Children.CatchSim)
local LureSim = import(shared.Logic.Children.LureSim)
local Stats = import(shared.Logic.Children.Stats)
local Random = modules.globals.Random

-- reaction: mean and spread in seconds, from the sign on screen to the finger. lapse: share of warnings seen far too late.
-- fooled: share of false looks that are believed. tap: share of rustles that are tapped in time.
local PLAYERS = {
	{ id = "new", reaction = 0.48, spread = 0.11, lapse = 0.06, fooled = 0.4, tap = 0.4 },
	{ id = "normal", reaction = 0.36, spread = 0.08, lapse = 0.035, fooled = 0.18, tap = 0.7 },
	{ id = "good", reaction = 0.28, spread = 0.05, lapse = 0.012, fooled = 0.05, tap = 0.9 },
}
local SAMPLES = 240

local function react(rng, player)
	local pair = math.sqrt(-2 * math.log(1 - rng:NextNumber() * 0.9999)) * math.cos(2 * math.pi * rng:NextNumber())
	return math.max(0.16, player.reaction + pair * player.spread) + if rng:NextNumber() < player.lapse then 0.4 else 0
end

local function inputsOf(rng, plan, player)
	local inputs = {}
	local last = -1
	local function hold(from, to)
		if from > last and to > from then
			table.insert(inputs, from)
			table.insert(inputs, to)
			last = to
		end
	end
	for index, segment in plan.segments do
		if segment.mood == "curious" then
			hold(if index == 1 then 0 else segment.start + react(rng, player), math.max(segment.start, segment.stop - segment.warning) + react(rng, player))
		elseif segment.peekFrom and rng:NextNumber() < player.fooled then
			local from = segment.peekFrom + react(rng, player)
			hold(from, from + 0.15 + react(rng, player))
		end
	end
	return inputs
end

local function statsOf(lamp, scanner)
	return Stats.of({ beamer = lamp, scanner = scanner or 0, pack = 0, rocket = 0 }, nil)
end

-- species per rarity as they come in the game, tempers included
local species = {}
for _, rarity in Rarities.list do
	species[rarity.id] = {}
end
for _, alien in Aliens.list do
	table.insert(species[alien.rarity], alien.id)
end

local function run(rarity, lamp, player, alienId, samples)
	local stats = statsOf(lamp)
	local rng = Random.new(lamp * 977 + rarity.order * 131 + 7)
	local wins, time, lost, scares, perfect = 0, 0, 0, 0, 0
	for sample = 1, samples do
		local list = species[rarity.id]
		local id = alienId or list[(sample - 1) % #list + 1]
		local size = if sample % 25 == 0 then "giant" elseif sample % 6 == 0 then "big" else "normal"
		local plan = CatchSim.plan(sample * 7919 % 100003 + lamp, rarity.id, stats, id, size)
		local result = CatchSim.evaluate(plan, if player then inputsOf(rng, plan, player) else { 0 })
		assert(result.valid, "the made-up player typed nonsense")
		scares += result.scares
		if result.success then
			wins += 1
			time += result.finishTime
			perfect += if result.perfect then 1 else 0
		else
			lost += result.finishTime
		end
	end
	return {
		win = wins / samples,
		time = if wins > 0 then time / wins else 0,
		lost = if wins < samples then lost / (samples - wins) else 0,
		perfect = if wins > 0 then perfect / wins else 0,
		scares = scares / samples,
	}
end

local function lure(rarity, lamp, scanner, share)
	local stats = statsOf(lamp, scanner)
	local rng = Random.new(5)
	local sum = 0
	for _ = 1, 60 do
		local plan = LureSim.plan(rng, rarity.id, stats)
		local taps = {}
		for _, beat in plan.beats do
			if rng:NextNumber() < share then
				table.insert(taps, beat + math.min(0.3, plan.window - 0.01))
			end
		end
		sum += LureSim.evaluate(plan, taps)
	end
	return sum / 60
end

local data = { beam = {}, lure = {} }
for _, player in { false, PLAYERS[1], PLAYERS[2], PLAYERS[3] } do
	local id = if player then player.id else "holds on"
	print(`\n{id}: caught, seconds when caught, per lamp 0 to 5`)
	data.beam[id] = {}
	for _, rarity in Rarities.list do
		local cells, rows = {}, {}
		for lamp = 0, 5 do
			local cell = run(rarity, lamp, player or nil, nil, SAMPLES)
			table.insert(cells, string.format("%3d%% %4.1f", cell.win * 100, cell.time))
			table.insert(rows, cell)
		end
		data.beam[id][rarity.id] = rows
		print(string.format("  %-10s %s", rarity.name, table.concat(cells, " | ")))
	end
end

print("\nnormal player with the lamp made for it, per temper: caught, seconds")
for _, temper in Tempers.list do
	local cells = {}
	local example = nil
	for id, other in Tempers.bySpecies do
		example = if other == temper.id then id else example
	end
	for _, rarity in Rarities.list do
		local cell = run(rarity, rarity.catch.need, PLAYERS[2], example or "tuftle", SAMPLES)
		table.insert(cells, string.format("%3d%% %4.1f", cell.win * 100, cell.time))
	end
	print(string.format("  %-10s %s", temper.id, table.concat(cells, " | ")))
end

print("\nluring in seconds: only waiting / tapping 7 of 10 rustles, per lamp 0 to 5, scanner 0 (last: lamp 5 with scanner 5)")
for _, rarity in Rarities.list do
	local cells = {}
	data.lure[rarity.id] = {}
	for lamp = 0, 5 do
		table.insert(cells, string.format("%4.1f/%4.1f", lure(rarity, lamp, 0, 0), lure(rarity, lamp, 0, 0.7)))
		local row = {}
		for scanner = 0, 5 do
			table.insert(row, lure(rarity, lamp, scanner, 0.7))
		end
		table.insert(data.lure[rarity.id], row)
	end
	table.insert(cells, string.format("%4.1f/%4.1f", lure(rarity, 5, 5, 0), lure(rarity, 5, 5, 0.7)))
	print(string.format("  %-10s %s", rarity.name, table.concat(cells, " | ")))
end

if process.args[1] == "write" then
	fs.writeFile("tools/catch_balance.json", serde.encode("json", data, true))
	print("\nwrote tools/catch_balance.json")
end
