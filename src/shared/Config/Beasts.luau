--!strict
-- Poses of the animals with bones. WRITTEN BY tools/beasts.py config from world/rigs/*.json, do not edit by hand.
-- Degrees in the axes of the animal (right +X, up +Y, front -Z): Bone.Transform = CFrame.new(move) * CFrame.Angles(rad x, rad y, rad z).
-- `lift` moves the root bone. All in studs at the height the animal was modelled with.

local V = Vector3.new

export type Pose = { lift: Vector3, turns: { [string]: Vector3 }, moves: { [string]: Vector3 } }
export type Beast = { height: number, rest: Pose, curious: Pose, shy: Pose, step: Pose, blink: { [string]: Vector3 } }

local Beasts: { [string]: Beast } = {
	blibbo = {
		height = 1.7,
		rest = { lift = V(0, 0, 0), turns = { }, moves = { sac_front = V(0, 0, 0.05), sac_l = V(0.07, 0, 0), sac_r = V(-0.07, 0, 0), sac_low = V(0, 0.06, 0), } },
		curious = { lift = V(0, -0.002, 0), turns = { body = V(6, 0, 0), head = V(6, 8, 5), thigh_l = V(-6, 0, 0), thigh_r = V(-6, 0, 0), tail = V(-4, 0, 0), }, moves = { sac_front = V(0, 0, -0.09), sac_l = V(-0.09, 0, 0), sac_r = V(0.09, 0, 0), sac_low = V(0, -0.06, 0), } },
		shy = { lift = V(0, -0.254, 0), turns = { body = V(-16, 0, 0), head = V(14, 0, 0), thigh_l = V(30, 0, -6), thigh_r = V(30, 0, 6), shank_l = V(-32, 0, 0), shank_r = V(-32, 0, 0), foot_l = V(18, 0, 0), foot_r = V(18, 0, 0), tail = V(-16, 0, 0), lid_l = V(-17.4, -12.9, 21.8), lid_r = V(-17.4, 12.9, -21.8), }, moves = { sac_front = V(0, 0.06, 0.34), sac_l = V(0.16, 0.05, 0.06), sac_r = V(-0.16, 0.05, 0.06), sac_low = V(0, 0.34, 0.14), } },
		step = { lift = V(0, 1.325, 0), turns = { body = V(-26, 0, 0), head = V(20, 0, 0), sac = V(9, 0, 0), thigh_l = V(-78, 0, 0), thigh_r = V(-70, 0, 0), shank_l = V(66, 0, 0), shank_r = V(58, 0, 0), foot_l = V(-62, 0, 0), foot_r = V(-54, 0, 0), toes_l = V(-22, 0, 0), toes_r = V(-16, 0, 0), tail = V(-22, 0, 0), }, moves = { sac_front = V(0, 0.02, 0.18), sac_l = V(0.12, 0, 0.02), sac_r = V(-0.12, 0, 0.02), sac_low = V(0, 0.16, 0.04), } },
		blink = { lid_l = V(-33.4, -38.7, 47.8), lid_r = V(-33.4, 38.7, -47.8), },
	},
	blumsy = {
		height = 2.1,
		rest = { lift = V(0, 0, 0), turns = { fan_1 = V(9, 0, -0), fan_2 = V(12.6, 13.4, 3.6), fan_3 = V(7.8, -7.9, -2.5), fan_4 = V(-0.5, 6, 2.4), fan_5 = V(-2.1, -15.7, -6.4), fan_6 = V(-15.6, 11.7, 6.5), fan_7 = V(-7.5, -6.2, -2.9), trunk_2 = V(4, 0, 0), }, moves = { } },
		curious = { lift = V(0, 0.021, 0), turns = { body = V(6, 0, 0), head = V(-2, 12, 6), fan_1 = V(-8, 0, -0), fan_2 = V(-2.8, -2.7, -1.1), fan_3 = V(-4.9, 4.6, 2), fan_4 = V(0.2, -8.4, -3.2), fan_5 = V(0.3, 4.5, 1.7), fan_6 = V(2.7, -2.3, -0.8), fan_7 = V(5.5, 4.9, 1.6), trunk_1 = V(22, 6, 0), trunk_2 = V(26, 0, 0), trunk_3 = V(30, 0, 0), eye_l = V(-6, 0, -8), eye_r = V(-6, 0, 8), thigh_l = V(-6, 0, 0), thigh_r = V(-6, 0, 0), thigh_b = V(-6, 0, 0), }, moves = { } },
		shy = { lift = V(0, -0.072, 0), turns = { body = V(-6, 0, 0), head = V(-20, 0, 0), fan_1 = V(-54, 0, -0), fan_2 = V(-41.3, -27.3, -24.5), fan_3 = V(-50.1, 29, 30.1), fan_4 = V(-8.5, -49.6, -24.8), fan_5 = V(-10.7, 54.9, 29.1), fan_6 = V(44.2, -37.2, 0.6), fan_7 = V(40.7, 36.1, 0.5), eye_l = V(-34, 0, 14), eye_r = V(-34, 0, -14), trunk_1 = V(-34, 0, 0), trunk_2 = V(-34, 0, 0), trunk_3 = V(-20, 0, 0), lid_l = V(-33.4, -21.3, 20.4), lid_r = V(-33.4, 21.3, -20.4), thigh_l = V(26, 0, 6), shin_l = V(-20, 0, -6), thigh_r = V(26, 0, -6), shin_r = V(-20, 0, 6), thigh_b = V(-14, 0, 0), shin_b = V(20, 0, 0), }, moves = { } },
		step = { lift = V(0, 0.115, 0), turns = { body = V(-5, 0, -5), head = V(6, -6, 7), fan_1 = V(-2, 0, -0), fan_2 = V(14.6, 15.6, 3.9), fan_3 = V(2.8, -2.7, -1), fan_4 = V(0.2, -7.5, -2.9), fan_5 = V(-2.1, -15.9, -6.5), fan_6 = V(-19.3, 14, 8.4), fan_7 = V(-0.3, -0.3, -0.1), trunk_1 = V(8, 14, 0), trunk_2 = V(14, 0, 10), trunk_3 = V(10, 0, 0), thigh_l = V(52, -10, 4), shin_l = V(-22, 0, 2), thigh_r = V(-8, 0, 2), shin_r = V(-6, 0, 2), thigh_b = V(-4, 0, 6), shin_b = V(-4, 0, 0), }, moves = { } },
		blink = { lid_l = V(-59.6, -44.4, 27.1), lid_r = V(-59.6, 44.4, -27.1), },
	},
	glubbin = {
		height = 2.3,
		rest = { lift = V(0, 0, 0), turns = { chest = V(0, 5, 0), head = V(3, 8, 6), hips = V(0, 7, 0), tail_1 = V(2, 12, 0), tail_2 = V(2, 14, 0), tail_3 = V(2, 14, 0), arm_l = V(0, -8, 0), arm_r = V(0, 8, 0), leg_l = V(0, 6, 0), leg_r = V(0, -6, 0), }, moves = { } },
		curious = { lift = V(0, 0, 0), turns = { body = V(3, 0, 0), chest = V(6, 0, 0), head = V(8, -6, 16), jaw = V(-13, 0, 0), hips = V(-2, -5, 0), tail_1 = V(4, -9, 0), tail_2 = V(6, -12, 0), tail_3 = V(8, -14, 0), gill_top_l = V(-41.3, -19.3, 6), gill_top_r = V(-41.3, 19.3, -6), gill_mid_l = V(-43.3, -49.1, -5.6), gill_mid_r = V(-43.3, 49.1, 5.6), gill_low_l = V(-15.4, -73.4, -8.5), gill_low_r = V(-15.4, 73.4, 8.5), arm_l = V(0, 0, 4), arm_r = V(0, 0, -4), forearm_l = V(0, 0, -4), forearm_r = V(0, 0, 4), }, moves = { } },
		shy = { lift = V(0, -0.12, 0.05), turns = { chest = V(-3, -7, 0), head = V(-5, -10, 0), hips = V(0, 12, 0), tail_1 = V(0, 22, 0), tail_2 = V(0, 26, 0), tail_3 = V(0, 28, 0), gill_top_l = V(36.1, 5, -2.3), gill_top_r = V(36.1, -5, 2.3), gill_mid_l = V(21.6, 11.7, -1.1), gill_mid_r = V(21.6, -11.7, 1.1), gill_low_l = V(5.4, 17.3, 0.2), gill_low_r = V(5.4, -17.3, -0.2), arm_l = V(0, 26, -20), arm_r = V(0, -26, 20), forearm_l = V(0, 6, 4), forearm_r = V(0, -6, -4), hand_l = V(0, -20, 16), hand_r = V(0, 20, -16), leg_l = V(0, -14, -20), leg_r = V(0, 14, 20), shank_l = V(0, 0, 4), shank_r = V(0, 0, -4), foot_l = V(0, 0, 16), foot_r = V(0, 0, -16), }, moves = { } },
		step = { lift = V(0, 0, 0), turns = { chest = V(0, 12, 0), head = V(2, -14, 0), hips = V(0, -13, 0), tail_1 = V(0, -10, 0), tail_2 = V(0, 12, 0), tail_3 = V(0, 18, 0), arm_l = V(0, 30, 0), forearm_l = V(0, 6, 0), hand_l = V(0, -20, 0), arm_r = V(0, 24, 0), forearm_r = V(0, 8, 0), hand_r = V(0, -12, 0), leg_l = V(0, -26, 0), shank_l = V(0, -6, 0), foot_l = V(0, 16, 0), leg_r = V(0, -28, 0), shank_r = V(0, -4, 0), foot_r = V(0, 16, 0), gill_top_l = V(5.2, -2.4, 4.1), gill_top_r = V(5.2, 2.4, -4.1), gill_mid_l = V(6.6, -5.4, 5.8), gill_mid_r = V(6.6, 5.4, -5.8), }, moves = { } },
		blink = { },
	},
	hummbo = {
		height = 2.2,
		rest = { lift = V(0, 0, 0), turns = { body = V(4, 0, 0), head = V(-8, 6, 5), belly_1 = V(-3, 0, 0), wing_front_l = V(0, 0, -6), wing_front_r = V(0, 0, 6), wing_hind_l = V(0, 0, 4), wing_hind_r = V(0, 0, -4), feeler_r = V(6, 0, 8), }, moves = { } },
		curious = { lift = V(0, 0.05, 0), turns = { body = V(10, 0, 0), head = V(-4, -8, 15), trunk = V(26, 0, 0), feeler_l = V(-12, 10, 0), feeler_r = V(14, -6, 0), belly_1 = V(16, 0, 0), belly_2 = V(8, 0, 0), belly_3 = V(10, 0, 0), wing_front_l = V(0, 8, -24), wing_front_r = V(0, -8, 24), wing_hind_l = V(0, 6, -20), wing_hind_r = V(0, -6, 20), leg_front_l = V(26, 0, 0), leg_front_r = V(26, 0, 0), shin_front_l = V(18, 0, 0), shin_front_r = V(18, 0, 0), leg_mid_l = V(10, 0, 0), leg_mid_r = V(10, 0, 0), leg_hind_l = V(-8, 0, 0), leg_hind_r = V(-8, 0, 0), }, moves = { } },
		shy = { lift = V(0, 0, 0), turns = { body = V(-14, 145, 0), head = V(-24, 0, 0), trunk = V(-30, 0, 0), feeler_l = V(-46, 0, 0), feeler_r = V(-46, 0, 0), belly_1 = V(14, 0, 0), belly_2 = V(12, 0, 0), belly_3 = V(22, 0, 0), wing_front_l = V(0, -52, 26), wing_front_r = V(0, 52, -26), wing_hind_l = V(0, -28, 20), wing_hind_r = V(0, 28, -20), leg_front_l = V(30, 0, 20), leg_front_r = V(30, 0, -20), shin_front_l = V(60, 0, 0), shin_front_r = V(60, 0, 0), leg_mid_l = V(0, 0, -45), leg_mid_r = V(0, 0, 45), shin_mid_l = V(10, 0, 85), shin_mid_r = V(10, 0, -85), leg_hind_l = V(0, 0, -40), leg_hind_r = V(0, 0, 40), shin_hind_l = V(0, 0, 95), shin_hind_r = V(0, 0, -95), }, moves = { } },
		step = { lift = V(0, 0, 0), turns = { body = V(-16, 0, 0), head = V(12, 0, 0), feeler_l = V(24, 0, 0), feeler_r = V(24, 0, 0), belly_1 = V(-20, 0, 0), belly_2 = V(-8, 0, 0), belly_3 = V(-6, 0, 0), wing_front_l = V(0, 10, 44), wing_front_r = V(0, -10, -44), wing_hind_l = V(0, 0, 30), wing_hind_r = V(0, 0, -30), leg_front_l = V(-20, 0, 0), leg_front_r = V(-20, 0, 0), shin_front_l = V(-18, 0, 0), shin_front_r = V(-18, 0, 0), leg_mid_l = V(-26, 0, 0), leg_mid_r = V(-26, 0, 0), shin_mid_l = V(-16, 0, 0), shin_mid_r = V(-16, 0, 0), leg_hind_l = V(-30, 0, 0), leg_hind_r = V(-30, 0, 0), shin_hind_l = V(-20, 0, 0), shin_hind_r = V(-20, 0, 0), }, moves = { } },
		blink = { },
	},
	lillop = {
		height = 2.0,
		rest = { lift = V(0, -0.003, 0), turns = { head = V(0, 5, 3), arm_f_l = V(7, 0, 0), shin_f_l = V(-7, 0, 0), arm_h_r = V(-7, 0, 0), shin_h_r = V(7, 0, 0), }, moves = { } },
		curious = { lift = V(0, 0.022, 0), turns = { body = V(4, 0, 0), shield = V(20, 0, 3), head = V(12, 10, 4), tube_2 = V(-14, 0, 0), arm_f_l = V(-4, 0, 0), arm_f_r = V(-4, 0, 0), arm_h_l = V(-4, 0, 0), arm_h_r = V(-4, 0, 0), }, moves = { } },
		shy = { lift = V(0, -0.396, 0), turns = { shield = V(-8, 0, 0), head = V(-10, 0, 0), lid_l = V(-24.8, -15.3, 27.4), lid_r = V(-24.8, 15.3, -27.4), arm_f_l = V(6, 0, -4), arm_f_r = V(6, 0, 4), shin_f_l = V(-88, 0, 34), shin_f_r = V(-88, 0, -34), paddle_f_l = V(80, 0, -20), paddle_f_r = V(80, 0, 20), arm_h_l = V(40, 0, -4), arm_h_r = V(40, 0, 4), shin_h_l = V(-118, 0, 40), shin_h_r = V(-118, 0, -40), paddle_h_l = V(76, 0, -20), paddle_h_r = V(76, 0, 20), }, moves = { head = V(0, -0.06, 0.22), } },
		step = { lift = V(0, 0.464, 0), turns = { body = V(7, 0, 0), shield = V(-5, 0, 0), head = V(4, 0, 0), tube_1 = V(-8, 0, 0), tube_2 = V(-16, 0, 0), arm_f_l = V(-34, 0, -10), arm_f_r = V(-34, 0, 10), shin_f_l = V(18, 0, 0), shin_f_r = V(18, 0, 0), paddle_f_l = V(-40, 0, 0), paddle_f_r = V(-40, 0, 0), arm_h_l = V(-42, 0, -10), arm_h_r = V(-42, 0, 10), shin_h_l = V(22, 0, 0), shin_h_r = V(22, 0, 0), paddle_h_l = V(-46, 0, 0), paddle_h_r = V(-46, 0, 0), }, moves = { } },
		blink = { lid_l = V(-42.1, -38.3, 48.6), lid_r = V(-42.1, 38.3, -48.6), },
	},
	noctulip = {
		height = 2.5,
		rest = { lift = V(0, 0, 0), turns = { neck_1 = V(0, 0, -3), neck_2 = V(-4, 4, -3), neck_3 = V(-4, 4, 4), head = V(-4, 5, 4), lobe_1 = V(-6, 0, 0), lobe_2 = V(-3.5, 11.2, -2), lobe_2_tip = V(-2.4, 7.5, -1.4), lobe_3 = V(20.1, 13, -5.3), lobe_3_tip = V(9.8, 6.7, -2), lobe_4 = V(11.5, -7.8, 2.5), lobe_4_tip = V(4.9, -3.4, 0.9), lobe_5 = V(-0.6, -1.9, 0.4), lobe_5_tip = V(1.3, 3.7, -0.8), }, moves = { } },
		curious = { lift = V(0, 0, 0), turns = { neck_1 = V(-8, 0, 0), neck_2 = V(-8, 0, 6), neck_3 = V(6, 0, 8), head = V(10, 0, 10), lobe_1 = V(12, 0, 0), lobe_1_tip = V(12, 0, 0), lobe_2 = V(3.3, -9.2, 2.2), lobe_2_tip = V(5.5, -14.7, 3.9), lobe_3 = V(-11.3, -8.2, 0.9), lobe_3_tip = V(-9.7, -7, 0.9), lobe_4 = V(-6.4, 4.6, -0.7), lobe_4_tip = V(-14.5, 10.5, -0.9), lobe_5 = V(4, 11.1, -2.7), lobe_5_tip = V(4.7, 12.9, -3.3), root_1 = V(0, 8, 0), root_2 = V(0, -8, 0), }, moves = { } },
		shy = { lift = V(0, -0.09, 0), turns = { neck_1 = V(14, 0, 0), neck_2 = V(-16, 0, 0), neck_3 = V(-26, 0, 0), head = V(-22, 0, 0), lobe_1 = V(-39, 0, 0), lobe_1_tip = V(-22, 0, 0), lobe_2 = V(-11.7, 38.7, -4.3), lobe_2_tip = V(-6.8, 22.6, -3.4), lobe_3 = V(34.9, 20.3, -11.5), lobe_3_tip = V(17.5, 11.5, -4.3), lobe_4 = V(35.8, -20.7, 11.9), lobe_4_tip = V(20.1, -13, 5.3), lobe_5 = V(-11.4, -37.8, 4.3), lobe_5_tip = V(-6.3, -20.7, 3.2), root_1 = V(4.7, 0.4, 8.8), root_1_low = V(-2.8, 0.1, -5.3), root_2 = V(4.7, -0.4, -8.8), root_2_low = V(-2.8, -0.1, 5.3), root_3 = V(-4.7, -0.4, 8.8), root_3_low = V(2.8, -0.1, -5.3), root_4 = V(-4.4, 0.3, -9), root_4_low = V(2.6, 0.1, 5.4), root_5 = V(9.8, 0.2, 2.1), root_5_low = V(-5.9, 0.1, -1.2), root_6 = V(-9.8, 0.1, -1.7), root_6_low = V(5.9, 0.1, 1), }, moves = { } },
		step = { lift = V(0, 0, 0), turns = { neck_1 = V(-4, 0, 0), neck_2 = V(3, 0, 0), head = V(2, 0, 0), lobe_1 = V(-10, 0, 0), lobe_1_tip = V(-4, 0, 0), lobe_2 = V(-3.5, 11.2, -2), lobe_2_tip = V(-1.2, 3.7, -0.7), lobe_3 = V(13.2, 8.9, -3), lobe_3_tip = V(3.2, 2.3, -0.5), lobe_4 = V(9.8, -6.7, 2), lobe_4_tip = V(3.2, -2.3, 0.5), lobe_5 = V(-2.4, -7.5, 1.4), lobe_5_tip = V(-1.2, -3.7, 0.7), root_1 = V(0, 18, 0), root_2 = V(7.7, 14.9, -16.2), root_2_low = V(-4.5, -0.3, 8.5), root_3 = V(-7.9, -18.8, 11.7), root_3_low = V(4.5, -0.3, -8.5), root_4 = V(0, -16, 0), root_5 = V(16.1, 13.9, -0.6), root_5_low = V(-9.4, 0.2, -2), root_6 = V(0, -14, 0), }, moves = { } },
		blink = { },
	},
	pearlo = {
		height = 2.4,
		rest = { lift = V(0, 0, 0), turns = { eye_r = V(4, 0, -6), arm_r = V(0, 14, 6), forearm_r = V(0, 18, 0), }, moves = { } },
		curious = { lift = V(0, 0, 0), turns = { shell = V(16.9, -2, 0.3), stalk_l = V(-5, 0, 6), eye_l = V(-4, 0, 4), stalk_r = V(-9, 0, 0), eye_r = V(-8, 0, 4), arm_l = V(0, -6, 10), arm_r = V(0, 6, -10), forearm_l = V(0, 0, 10), forearm_r = V(0, 0, -10), brush_l = V(10, 0, 0), brush_r = V(10, 0, 0), }, moves = { } },
		shy = { lift = V(0, 0, 0), turns = { shell = V(-47.8, 5.2, 2.3), stalk_l = V(-9.9, 70.6, 56.3), eye_l = V(70.9, -11.2, 52), arm_l = V(-41.1, -42.1, -12.6), forearm_l = V(23.1, 8.4, -57.8), brush_l = V(-23.4, 34.8, 53.4), stalk_r = V(-48.9, -62.6, -92.1), eye_r = V(86.8, 11.3, -65.3), arm_r = V(-38.7, 45.1, 16.7), forearm_r = V(30.3, -10.3, 45.2), brush_r = V(-31.9, -29.1, -49.7), }, moves = { } },
		step = { lift = V(0, 0, 0), turns = { shell = V(-5, 0.6, 0), leg_front_l = V(0, 14, -16), shin_front_l = V(0, 0, 10), shin_front_r = V(0, 0, -10), leg_front_r = V(0, 12, 0), leg_hind_l = V(0, 12, 0), leg_hind_r = V(0, 14, 16), shin_hind_r = V(0, 0, -10), stalk_l = V(0, 0, 7), stalk_r = V(0, 0, 7), }, moves = { } },
		blink = { },
	},
	solmellow = {
		height = 3.4,
		rest = { lift = V(0, 0.14, 0), turns = { head = V(-4, 7, 5), belly = V(3, 0, 0), tail_1 = V(4, 0, 3), tail_2 = V(6, 0, 3), tail_3 = V(8, 0, 0), arm_l = V(6.5, -3.2, 22), forearm_l = V(-3.7, -4.7, 5.1), hand_l = V(-2.9, 2.7, -0.9), fingers_l = V(-2.6, 4.4, 2), arm_r = V(3.1, -0.5, -26.8), forearm_r = V(-7, 3.9, -3.2), hand_r = V(-2.6, -1.7, 3.9), fingers_r = V(3.7, 2, -3.2), }, moves = { } },
		curious = { lift = V(0, 0, 0), turns = { body = V(6, 0, 0), head = V(-2, -6, 12), jaw = V(-7, 0, 0), lids = V(16, 0, 0), belly = V(-8, 0, 0), tail_1 = V(-8, 0, 0), tail_2 = V(-8, 0, 0), tail_3 = V(-10, 0, 0), ray_1 = V(-13.8, -0.9, -0.2), ray_2 = V(-11.5, -8, -1.8), ray_3 = V(-5.8, -10.3, -1.8), ray_4 = V(0.1, -12.1, -1.5), ray_5 = V(-17.7, 22, 18.8), ray_6 = V(-18.3, 8.5, 10.6), ray_7 = V(-11.1, 5.5, 1.2), ray_8 = V(-8.8, 12.7, 2.5), ray_9 = V(-0.5, 10.8, 1.3), ray_10 = V(-13.4, -22, -15.9), ray_11 = V(-24, -11.1, -14.9), arm_l = V(-1.6, -22.5, -37.8), forearm_l = V(22.6, 3.6, -6.1), hand_l = V(16.7, 4.4, -2.1), fingers_l = V(4.2, 7.3, 13.7), arm_r = V(-0.9, 19.1, 30.9), forearm_r = V(20.3, -1.2, 7.1), hand_r = V(19.7, -1.8, 2.6), fingers_r = V(3.9, -7, -13.6), }, moves = { } },
		shy = { lift = V(0, 0, 0), turns = { body = V(-4, 0, 0), head = V(-16, 0, 0), lids = V(-22, 0, 0), belly = V(12, 0, 0), tail_1 = V(18, 0, 0), tail_2 = V(24, 0, 0), tail_3 = V(30, 0, 0), ray_1 = V(32.4, 2.1, -1.4), ray_2 = V(43.4, 22.3, -17.8), ray_3 = V(19, 29.2, -14.6), ray_4 = V(15.5, 51.8, -24.9), ray_5 = V(-27.6, 58.7, -3.2), ray_6 = V(-49, 40.2, 5.7), ray_7 = V(39.8, -15.5, 11.5), ray_8 = V(28.6, -33.5, 20.5), ray_9 = V(11.2, -43, 18.4), ray_10 = V(-16.9, -51.5, 8), ray_11 = V(-68.8, -51.3, -17.4), arm_l = V(35.6, -19.2, 34.7), forearm_l = V(75.1, -42.2, 60), hand_l = V(-16, 72.4, 78.2), fingers_l = V(39.3, 73.8, -25.9), arm_r = V(30.1, 15.3, -34.1), forearm_r = V(60.2, 31.6, -64.6), hand_r = V(3, -47.7, -34), fingers_r = V(-53.9, -82.6, -68.8), }, moves = { } },
		step = { lift = V(0, 0, 0), turns = { body = V(-14, 0, 0), head = V(12, 0, 0), belly = V(-10, 0, 0), tail_1 = V(-12, 0, 0), tail_2 = V(-14, 0, 0), tail_3 = V(-16, 0, 0), ray_1 = V(14.1, 1, -0.5), ray_2 = V(17.7, 11.3, -5.4), ray_3 = V(7.1, 13.3, -4.9), ray_4 = V(2.9, 23.3, -7.7), ray_5 = V(-10.8, 25.5, -5.2), ray_6 = V(-19.5, 18, -2.2), ray_7 = V(16.8, -7.7, 3.6), ray_8 = V(10.4, -15.8, 6.4), ray_9 = V(2.7, -19.2, 6.3), ray_10 = V(-7.6, -22.3, 5.2), ray_11 = V(-24.4, -24.1, 1.9), arm_l = V(-1.5, 16.1, 19.1), forearm_l = V(-20.5, 9.6, 4), hand_l = V(-10.8, 0, -2.8), fingers_l = V(-8.6, 1.3, 0.6), arm_r = V(33.8, 16.6, -18.3), forearm_r = V(1, 1.9, -0.9), hand_r = V(1.4, -3.1, 0.3), fingers_r = V(-12, -11.6, -11), }, moves = { } },
		blink = { },
	},
	tuftle = {
		height = 1.86,
		rest = { lift = V(0, 0.009, 0), turns = { head = V(2, 7, 4), leg_f_l = V(7, 0, 0), leg_f_r = V(-5, 0, 0), leg_h_l = V(-4, 0, 0), leg_h_r = V(4, 0, 0), }, moves = { } },
		curious = { lift = V(0, 0, 0), turns = { chest = V(5, 0, 0), head = V(16, 10, 4), lip = V(16, 6, 0), fringe = V(24, 0, 0), mane_l = V(0, 0, -7), mane_r = V(0, 0, 7), leg_f_l = V(-6, 0, 0), }, moves = { } },
		shy = { lift = V(0, -0.25, 0), turns = { head = V(-5, 0, 0), lip = V(-4, 0, 0), fringe = V(-20, 0, 0), lid_l = V(-16.4, -3.9, 26.8), lid_r = V(-16.4, 3.9, -26.8), mane_l = V(0, 0, -8), mane_r = V(0, 0, 8), mat_l = V(0, 0, -8), mat_r = V(0, 0, 8), leg_f_l = V(0, 0, -10), foot_f_l = V(0, 0, 10), leg_f_r = V(0, 0, 10), foot_f_r = V(0, 0, -10), leg_h_l = V(0, 0, -10), foot_h_l = V(0, 0, 10), leg_h_r = V(0, 0, 10), foot_h_r = V(0, 0, -10), }, moves = { leg_f_l = V(0, 0.25, 0), leg_f_r = V(0, 0.25, 0), leg_h_l = V(0, 0.25, 0), leg_h_r = V(0, 0.25, 0), } },
		step = { lift = V(0, 0.09, 0), turns = { body = V(0, 0, 2), head = V(-9, 4, 0), leg_f_l = V(28, 0, 0), foot_f_l = V(-16, 0, 0), leg_h_r = V(26, 0, 0), foot_h_r = V(-16, 0, 0), leg_f_r = V(-24, 0, 0), foot_f_r = V(-4, 0, 0), leg_h_l = V(-24, 0, 0), foot_h_l = V(-4, 0, 0), mat_l = V(0, 0, 4), mat_r = V(0, 0, 5), }, moves = { } },
		blink = { lid_l = V(-30.5, -15.9, 54.3), lid_r = V(-30.5, 15.9, -54.3), },
	},
	wadlo = {
		height = 1.8,
		rest = { lift = V(0, -0.008, 0), turns = { }, moves = { } },
		curious = { lift = V(0, -0.011, 0), turns = { body = V(-4, 0, 0), neck = V(-52, 0, 0), head = V(50, 12, 8), jaw = V(-14, 0, 0), tail = V(16, 0, 0), flap_l = V(0, 0, -14), flap_r = V(0, 0, 14), thigh_l = V(4, 0, 0), thigh_r = V(4, 0, 0), }, moves = { } },
		shy = { lift = V(0, -0.016, 0), turns = { body = V(6, 0, -4), neck = V(34, 24, 0), head = V(-46, 96, 0), flap_l = V(0, -12, -22), thigh_r = V(62, 0, 4), shank_r = V(-128, 0, 0), foot_r = V(60, 0, 0), toes_r = V(-30, 0, 0), thigh_l = V(-6, 0, 10), foot_l = V(0, 0, -6), tail = V(-12, 0, 0), }, moves = { } },
		step = { lift = V(0, -0.017, 0), turns = { body = V(0, 0, 6), neck = V(-8, 0, -4), head = V(6, -14, -3), thigh_r = V(44, 0, 0), shank_r = V(-52, 0, 0), foot_r = V(20, 0, 0), toes_r = V(-20, 0, 0), thigh_l = V(-20, 0, 0), shank_l = V(2, 0, 0), foot_l = V(18, 0, -6), flap_l = V(0, 0, -18), flap_r = V(0, 0, 26), tail = V(6, 0, 0), }, moves = { } },
		blink = { lid_l = V(-29.2, -29.8, 60.1), lid_r = V(-29.2, 29.8, -60.1), },
	},
}

return Beasts
