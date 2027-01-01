--!strict
-- Written by tools/placement.py feet: reach of the foot, its lowest point, reach of everything below seven studs (scale 1).

local Feet: { [string]: { foot: number, low: number, body: number } } = {
	boulder_medium = { foot = 7.5, low = -2.2, body = 7.7 },
	boulder_small = { foot = 3.8, low = -2.2, body = 3.8 },
	bush_broad = { foot = 0.3, low = -0.3, body = 3.3 },
	bush_cane = { foot = 0.2, low = -0.3, body = 3.8 },
	bush_dry = { foot = 1.1, low = -0.3, body = 4.1 },
	flower_nod = { foot = 1.1, low = -0.3, body = 1.7 },
	flower_umbel = { foot = 1.8, low = -0.3, body = 1.8 },
	giant = { foot = 5.8, low = -0.3, body = 16.4 },
	glow_reed = { foot = 1.3, low = 1.7, body = 1.3 },
	log = { foot = 8.1, low = -0.3, body = 8.0 },
	outcrop_a = { foot = 7.4, low = -2.2, body = 7.4 },
	outcrop_b = { foot = 4.8, low = -2.1, body = 4.9 },
	reeds = { foot = 1.1, low = -0.3, body = 2.4 },
	rubble_cluster = { foot = 6.7, low = -0.6, body = 6.9 },
	slab_tilted = { foot = 7.5, low = -2.2, body = 7.9 },
	tree_highland = { foot = 5.6, low = -0.4, body = 6.2 },
	tree_highland_olive = { foot = 5.3, low = -0.4, body = 5.4 },
	tree_highland_young = { foot = 1.6, low = -0.3, body = 4.1 },
	tree_moss = { foot = 6.0, low = -0.4, body = 6.8 },
	tree_moss_olive = { foot = 6.3, low = -0.4, body = 9.5 },
	tree_moss_young = { foot = 1.6, low = -0.3, body = 3.9 },
	tree_rust = { foot = 3.3, low = -0.3, body = 3.3 },
	tree_rust_young = { foot = 1.6, low = -0.3, body = 5.2 },
	water_plant = { foot = 3.3, low = 4.2, body = 3.2 },
}

return Feet
