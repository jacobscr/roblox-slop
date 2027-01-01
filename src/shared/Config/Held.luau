--!strict
-- Grips and poses of what players hold. WRITTEN BY tools/held.py config from world/held/*.json, do not edit by hand.
-- Everything is measured from the middle of the grip: up +Y, front -Z. Turns are degrees per bone.
-- `rest` is how it is carried, `open` how it works. `turns`: bones that go round by themselves, or to and fro when the limit is below 180 degrees. `swing`: loose parts, degrees at a run.
-- `ratio`: how often a bone turns while the main one turns once. `drift`: studs up and down. `gauge`: the hand that shows how full a backpack is, in degrees.
-- `ground`: how a treat lies as bait, height of its middle above the soil.

local V = Vector3.new

export type Turn = { axis: Vector3, limit: number, ratio: number }
export type Held = { tip: Vector3, rest: { [string]: Vector3 }, open: { [string]: Vector3 }, turns: { [string]: Turn }, swing: { [string]: Vector3 }, ground: { turn: Vector3, height: number }?, drift: { [string]: Vector3 }?, gauge: { bone: string, axis: Vector3, empty: number, full: number }? }

local Held: { [string]: Held } = {
	beamer_0 = {
		tip = V(0, 1.103, -0.288),
		rest = { },
		open = { },
		turns = { },
		swing = { },
	},
	beamer_1 = {
		tip = V(0, 1.468, -0.357),
		rest = { head = V(-17, 0, 0), },
		open = { },
		turns = { },
		swing = { },
	},
	beamer_2 = {
		tip = V(0, 1.301, -0.626),
		rest = { flap_top = V(-121, 0, 0), flap_left = V(0, 132, 0), flap_bottom = V(122, 0, 0), flap_right = V(0, -132, 0), },
		open = { },
		turns = { },
		swing = { },
	},
	beamer_3 = {
		tip = V(0, 1.624, 0),
		rest = { crank = V(-90, 0, 0), run_left = V(2.2, 23.5, -109.8), run_right = V(-2.2, -23.5, 109.8), },
		open = { },
		turns = { },
		swing = { },
	},
	beamer_4 = {
		tip = V(0, 1.189, -1.123),
		rest = { },
		open = { arm_1 = V(-21.8, 12.4, 3.5), lamp_1 = V(32, -8.8, 2.9), arm_2 = V(-14.8, -31.6, -6.1), lamp_2 = V(-13, 82.1, 23.2), arm_3 = V(7.7, -37.5, 2.5), lamp_3 = V(8.5, -11, -2.3), },
		turns = { },
		swing = { },
	},
	beamer_5 = {
		tip = V(0, 1.217, -0.463),
		rest = { blade_1 = V(55.3, -57.1, 31.8), push_1 = V(24.1, -37.5, 8.3), blade_2 = V(-5.2, -73.9, -3.9), push_2 = V(-0.9, -32.1, -0.3), blade_3 = V(-54.8, -53.7, -29.4), push_3 = V(-38.1, -45.7, -16.6), blade_4 = V(-78.5, -29, -23.9), push_4 = V(-64.4, -27, -17.2), blade_5 = V(-70, -0, -0), push_5 = V(-69.8, -0, -0), blade_6 = V(-78.5, 29, 23.9), push_6 = V(-64.4, 27, 17.2), blade_7 = V(-54.8, 53.7, 29.4), push_7 = V(-38.1, 45.7, 16.6), blade_8 = V(-5.2, 73.9, 3.9), push_8 = V(-0.9, 32.1, 0.3), blade_9 = V(55.3, 57.1, -31.8), push_9 = V(24.1, 37.5, -8.3), },
		open = { },
		turns = { },
		swing = { },
	},
	moon_cake = {
		tip = V(0, 0, 0),
		rest = { },
		open = { },
		turns = { },
		swing = { },
		ground = { turn = V(0, 0, 0), height = 0.582 },
	},
	pack_0 = {
		tip = V(0, 0, 0),
		rest = { cup = V(-2, 0, 8), rope_end_1 = V(-7, 0, 0), rope_end_2 = V(-6, 0, 0), },
		open = { },
		turns = { },
		swing = { cup = V(2, 0, 8), rope_end_1 = V(7, 0, 9), rope_end_2 = V(6, 0, -11), },
	},
	pack_1 = {
		tip = V(0, 0, 0),
		rest = { lid = V(-1.5, 0, 0), },
		open = { },
		turns = { },
		swing = { lid = V(-1.5, 0, 0), },
	},
	pack_2 = {
		tip = V(0, 0, 0),
		rest = { },
		open = { },
		turns = { },
		swing = { flag_1 = V(0, 26, 0), flag_2 = V(0, 30, 0), lamp = V(13, 0, 15), },
	},
	scanner_0 = {
		tip = V(0, 1.054, 0.037),
		rest = { },
		open = { antenna = V(-180, 24, -180), needle = V(0, 0, 50), },
		turns = { antenna = { axis = V(0, 1, 0), limit = 180, ratio = 1 }, },
		swing = { },
	},
	scanner_1 = {
		tip = V(0, 1.041, -0.025),
		rest = { },
		open = { antenna = V(0, 30, 0), rod_left = V(0, 0, 4), rod_right = V(0, 0, -4), },
		turns = { antenna = { axis = V(0, 1, 0), limit = 35, ratio = 1 }, },
		swing = { },
	},
	scanner_2 = {
		tip = V(0, 1.492, -0.035),
		rest = { },
		open = { antenna = V(0, -25, 0), },
		turns = { antenna = { axis = V(0, 1, 0), limit = 180, ratio = 1 }, },
		swing = { },
	},
	speedy_snack = {
		tip = V(0, 0, 0),
		rest = { },
		open = { },
		turns = { },
		swing = { },
		ground = { turn = V(79, 0, 24), height = 0.142 },
	},
	star_candy = {
		tip = V(0, 0, 0),
		rest = { },
		open = { },
		turns = { },
		swing = { },
		ground = { turn = V(0, 0, 0), height = 0.622 },
	},
}

return table.freeze(Held)
