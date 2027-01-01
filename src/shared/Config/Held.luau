--!strict
-- Grips and poses of what players hold. WRITTEN BY tools/held.py config from world/held/*.json, do not edit by hand.
-- Everything is measured from the middle of the grip: up +Y, front -Z. Turns are degrees per bone.
-- `rest` is how it is carried, `open` how it works. A model without bones has no turns.

local V = Vector3.new

export type Held = { tip: Vector3, rest: { [string]: Vector3 }, open: { [string]: Vector3 } }

local Held: { [string]: Held } = {
	beamer_0 = {
		tip = V(0, 1.185, -0.217),
		rest = { },
		open = { },
	},
	beamer_5 = {
		tip = V(0, 1.397, -0.532),
		rest = { blade_1 = V(55.3, -57.1, 31.8), push_1 = V(24.1, -37.5, 8.3), blade_2 = V(-5.2, -73.9, -3.9), push_2 = V(-0.9, -32.1, -0.3), blade_3 = V(-54.8, -53.7, -29.4), push_3 = V(-38.1, -45.7, -16.6), blade_4 = V(-78.5, -29, -23.9), push_4 = V(-64.4, -27, -17.2), blade_5 = V(-70, -0, -0), push_5 = V(-69.8, -0, -0), blade_6 = V(-78.5, 29, 23.9), push_6 = V(-64.4, 27, 17.2), blade_7 = V(-54.8, 53.7, 29.4), push_7 = V(-38.1, 45.7, 16.6), blade_8 = V(-5.2, 73.9, 3.9), push_8 = V(-0.9, 32.1, 0.3), blade_9 = V(55.3, 57.1, -31.8), push_9 = V(24.1, 37.5, -8.3), },
		open = { },
	},
}

return table.freeze(Held)
