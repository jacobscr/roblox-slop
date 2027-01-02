--!strict
-- Names and validation rules of every remote. Data only; NetPort implements the transport.
-- C2S arguments are checked against `args` before a handler runs. `rate` is per player.
-- Replies of "function" remotes are { ok: boolean, error: string?, ... }; error is a code with
-- a text at Strings "error.<code>".

local Types = require(script.Parent.Types)
local Freeze = require(script.Parent.Freeze)

local MAX_ID_LENGTH = 40

local list: { Types.RemoteDef } = {
	{
		name = "Catch.Begin",
		kind = "function",
		direction = "C2S",
		-- spotId = a single place, or Config/Grounds.word. Then `look` = { x, z } is the direction of the throw, and the
		-- server finds the ground itself. The reply names it: spot (habitat id), ground, point, trace, fresh.
		args = {
			{ name = "spotId", type = "string", maxLength = MAX_ID_LENGTH },
			{ name = "look", type = "table", items = "number", maxLength = 2, optional = true },
		},
		rate = { calls = 4, per = 2 },
	},
	{
		name = "Catch.Finish",
		kind = "function",
		direction = "C2S",
		args = {
			{ name = "token", type = "string", maxLength = MAX_ID_LENGTH },
			{ name = "inputs", type = "table", items = "number", maxLength = 200 }, -- = Economy.catch.maxInputs
			{ name = "taps", type = "table", items = "number", maxLength = 60, optional = true }, -- = Economy.lure.maxTaps
		},
		rate = { calls = 4, per = 2 },
	},
	{
		name = "Catch.Quick", -- finishes the open catch when Catch.Begin answered quick = true
		kind = "function",
		direction = "C2S",
		args = { -- only if Begin said quick = true
			{ name = "token", type = "string", maxLength = MAX_ID_LENGTH },
			{ name = "taps", type = "table", items = "number", maxLength = 60, optional = true },
		},
		rate = { calls = 4, per = 2 },
	},
	{
		name = "Inv.Sell",
		kind = "function",
		direction = "C2S",
		args = { { name = "uList", type = "table", items = "string", maxLength = 150 } }, -- = largest pack
		rate = { calls = 5, per = 2 },
	},
	{
		name = "Inv.SellAll",
		kind = "function",
		direction = "C2S",
		args = {},
		rate = { calls = 3, per = 2 },
	},
	{
		name = "Gear.Buy",
		kind = "function",
		direction = "C2S",
		args = { { name = "line", type = "string", maxLength = MAX_ID_LENGTH } },
		rate = { calls = 5, per = 2 },
	},
	{
		name = "Treat.Buy",
		kind = "function",
		direction = "C2S",
		args = {
			{ name = "id", type = "string", maxLength = MAX_ID_LENGTH },
			{ name = "n", type = "integer", min = 1, max = 99 },
		},
		rate = { calls = 6, per = 2 },
	},
	{
		name = "Treat.Use",
		kind = "function",
		direction = "C2S",
		args = { { name = "id", type = "string", maxLength = MAX_ID_LENGTH, optional = true } }, -- nil = stop using
		rate = { calls = 6, per = 2 },
	},
	{
		name = "Travel.Go",
		kind = "function",
		direction = "C2S",
		args = { { name = "siteId", type = "string", maxLength = MAX_ID_LENGTH } },
		rate = { calls = 2, per = 3 },
	},
	{
		name = "Index.Claim",
		kind = "function",
		direction = "C2S",
		args = { { name = "key", type = "string", maxLength = MAX_ID_LENGTH } },
		rate = { calls = 5, per = 2 },
	},
	{
		name = "Companion.Set",
		kind = "event",
		direction = "C2S",
		args = { { name = "u", type = "string", maxLength = MAX_ID_LENGTH, optional = true } }, -- nil = no companion
		rate = { calls = 4, per = 2 },
	},
	{
		name = "Settings.Set",
		kind = "event",
		direction = "C2S",
		args = {
			{ name = "key", type = "string", maxLength = MAX_ID_LENGTH },
			{ name = "value", type = "boolean" },
		},
		rate = { calls = 8, per = 2 },
	},
	{
		name = "Data.Request",
		kind = "function",
		direction = "C2S",
		args = {},
		rate = { calls = 3, per = 10 },
	},
	{
		name = "Guide.Reached",
		kind = "event",
		direction = "C2S",
		args = { { name = "step", type = "integer", min = 1, max = 6 } },
		rate = { calls = 4, per = 2 },
	},
	{
		name = "Guide.Skip",
		kind = "event",
		direction = "C2S",
		args = {},
		rate = { calls = 2, per = 2 },
	},
	{
		name = "Gift.Claim",
		kind = "function",
		direction = "C2S",
		args = {},
		rate = { calls = 3, per = 2 },
	},
	{
		name = "Quest.Claim",
		kind = "function",
		direction = "C2S",
		args = { { name = "id", type = "string", maxLength = MAX_ID_LENGTH } },
		rate = { calls = 5, per = 2 },
	},
	{
		name = "Shard.Collect", -- answers got and missed = { { id, left } }, amount, stardust
		kind = "function",
		direction = "C2S",
		args = { { name = "ids", type = "table", items = "number", maxLength = 12 } }, -- = Shards.numbers.maxBatch
		rate = { calls = 14, per = 2 },
	},
	{
		name = "Capsule.Collect",
		kind = "function",
		direction = "C2S",
		args = { { name = "slot", type = "integer", min = 1, max = 31 } },
		rate = { calls = 4, per = 2 },
	},
	{
		name = "Resident.Accept",
		kind = "function",
		direction = "C2S",
		args = { { name = "residentId", type = "string", maxLength = MAX_ID_LENGTH } },
		rate = { calls = 4, per = 2 },
	},
	{
		name = "Resident.Claim",
		kind = "function",
		direction = "C2S",
		args = { { name = "residentId", type = "string", maxLength = MAX_ID_LENGTH } },
		rate = { calls = 4, per = 2 },
	},
	{
		name = "Resident.PickUp",
		kind = "function",
		direction = "C2S",
		args = { { name = "questId", type = "string", maxLength = MAX_ID_LENGTH } },
		rate = { calls = 4, per = 2 },
	},
	{
		name = "Flight.Board",
		kind = "function",
		direction = "C2S",
		args = { { name = "padId", type = "string", maxLength = MAX_ID_LENGTH } },
		rate = { calls = 3, per = 3 },
	},
	{ name = "Flight.Leave", kind = "function", direction = "C2S", args = {}, rate = { calls = 4, per = 2 } },
	{
		name = "Flight.Enter",
		kind = "function",
		direction = "C2S",
		args = { { name = "siteId", type = "string", maxLength = MAX_ID_LENGTH } },
		rate = { calls = 3, per = 3 },
	},
	{ name = "Flight.Exit", kind = "function", direction = "C2S", args = {}, rate = { calls = 3, per = 3 } },
	{
		name = "Flight.Land",
		kind = "function",
		direction = "C2S",
		args = { { name = "padId", type = "string", maxLength = MAX_ID_LENGTH } },
		rate = { calls = 6, per = 3 },
	},
	{
		name = "Flight.Autopilot",
		kind = "function",
		direction = "C2S",
		args = { { name = "siteId", type = "string", maxLength = MAX_ID_LENGTH } },
		rate = { calls = 3, per = 3 },
	},
	{ name = "Flight.Home", kind = "function", direction = "C2S", args = {}, rate = { calls = 5, per = 5 } },
	{
		name = "Flight.State", -- the server moved or ended the flight
		kind = "event",
		direction = "S2C",
		args = { { name = "info", type = "table" } }, -- { reason = "corrected" | "warped" | "ended", position?, look? }
	},
	{ name = "Space.FeedWhale", kind = "function", direction = "C2S", args = {}, rate = { calls = 3, per = 3 } },
	{
		name = "Space.Photo",
		kind = "function",
		direction = "C2S",
		args = { { name = "id", type = "string", maxLength = MAX_ID_LENGTH } },
		rate = { calls = 3, per = 3 },
	},
	{
		name = "Space.Wormhole",
		kind = "function",
		direction = "C2S",
		args = { { name = "id", type = "string", maxLength = MAX_ID_LENGTH } },
		rate = { calls = 3, per = 3 },
	},
	{
		name = "Space.State", -- kind = "race" | "dust" | "hole" | "whale"; the fields are in SpaceController
		kind = "event",
		direction = "S2C",
		args = { { name = "info", type = "table" } },
	},
	{
		name = "Data.Sync",
		kind = "event",
		direction = "S2C",
		args = {
			{ name = "key", type = "string" },
			{ name = "value", type = "any", optional = true },
		},
	},
	{
		name = "World.Conditions",
		kind = "event",
		direction = "S2C",
		args = { { name = "state", type = "table" } }, -- Types.ConditionsState
	},
	{
		name = "Shard.Sync", -- everything on the player's site; replaces what the client knew
		kind = "event",
		direction = "S2C",
		args = {
			{ name = "siteId", type = "string" },
			{ name = "shards", type = "table" }, -- { { id, position, kind, left?, life? } }
			{ name = "capsules", type = "table" }, -- { { slot, position } }, only those not found today
		},
	},
	{
		name = "Shard.Spawn", -- a cluster that vanishes again
		kind = "event",
		direction = "S2C",
		args = { { name = "siteId", type = "string" }, { name = "shards", type = "table" } },
	},
	{
		name = "Sighting.State",
		kind = "event",
		direction = "S2C",
		-- { site, spot, district, alien, rarity, position, radius, endsAt, revealed, used, fresh, ended = false }
		-- or { site, ended = true }
		args = { { name = "state", type = "table" } },
	},
	{
		name = "Trace.State",
		kind = "event",
		direction = "S2C",
		-- { site, list = { { id, ground, habitat, position, endsAt, left } } }: always everything that moves on the site now
		args = { { name = "state", type = "table" } },
	},
	{
		name = "Meteor.State",
		kind = "event",
		direction = "S2C",
		-- { id, site, district, center, startsAt, endsAt, glow, touch, impacts = { { at, position, shards } }, taken = { index } }
		-- or { site, ended = true } on arrival when nothing is falling
		args = { { name = "shower", type = "table" } },
	},
	{
		name = "Meteor.Collected",
		kind = "event",
		direction = "S2C",
		args = { { name = "info", type = "table" } }, -- { id, index, amount }; only without a ShardService
	},
	{
		name = "Hidden.Found",
		kind = "event",
		direction = "S2C",
		args = { { name = "info", type = "table" } }, -- { spot, amount, found, total }
	},
	{
		name = "Stone.Read",
		kind = "event",
		direction = "S2C",
		args = { { name = "info", type = "table" } }, -- { stone }
	},
	{
		name = "Announce.Catch",
		kind = "event",
		direction = "S2All",
		args = { { name = "info", type = "table" } }, -- { player, userId, alien, rarity, z, sh, wv }
	},
	{
		name = "Guide.Step",
		kind = "event",
		direction = "S2C",
		args = { { name = "n", type = "integer", min = 0 } }, -- 0 = hide the guide
	},
}

local byName: { [string]: Types.RemoteDef } = {}
for _, def in list do
	byName[def.name] = def
end

return Freeze.deep({ list = list, byName = byName })
