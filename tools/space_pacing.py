#!/usr/bin/env python3
"""Pacing of the Starsea against the landing sites (standard library only).

Run:  python3 tools/space_pacing.py [--runs 60] [--hours 60] [--seed 1]

Species, zone weights, rockets, tides and rewards are READ from src/shared/Config/SpaceAliens.luau and SpaceZones.luau.
Prices, land pools and the minigame come from tools/pacing_sim.py. Land and space run through the same loop here, so the
two numbers can be compared; only what differs is written down below. The PLAYER MODEL is an assumption.
"""
import argparse
import math
import pathlib
import random
import re
import statistics

import pacing_sim as ps

CONFIG = pathlib.Path(__file__).resolve().parent.parent / "src" / "shared" / "Config"

# ==== PLAYER MODEL (assumptions, on top of the one in pacing_sim) =============
BLOCK = 1200                  # a mixed player changes between land and space about every 20 minutes
SHOAL_SHARE = 0.30            # share of the space catches made inside a shoal
SPACE_IDLE = ps.IDLE + 0.6    # the ship brakes by itself, that costs a moment
BUOY_DISTANCE = 300           # studs from a usual catching place to the sales buoy
DOCK_TIME = 8                 # open the window, sell, close
LAUNCH, LANDING = 12, 18      # through the clouds and back, one of them each time a block changes
HOP = 0.35                    # chance that a break in space ends in another zone
RACE_MINUTES = 40             # one ring race per so many minutes in space (casual)
FIRST_FLIGHT_CATCHES = 12     # Pip offers the first flight after so many catches

GEAR = [  # usual gear while a rocket tier is the newest: beamer, scanner, pack
    ("start", 0, (1, 0, 1)), ("Dune Skipper", 1, (2, 1, 1)), ("Star Jumper", 2, (3, 2, 2)),
    ("Aurora Express", 3, (3, 3, 3)), ("all gear max", 3, (5, 5, 5)),
]


# ==== CONFIG =================================================================
def load():
    text = (CONFIG / "SpaceAliens.luau").read_text(encoding="utf-8")
    aliens = {}
    for block in re.split(r"\n\t\{\n", text)[1:]:
        find = lambda pattern: re.search(pattern, block)[1]
        aliens[find(r'id = "(\w+)"')] = (ps.RARITIES.index(find(r'rarity = "(\w+)"')), float(find(r"valueFactor = ([\d.]+)")))
    tides = dict(re.findall(r'\n\t(\w+) = "(\w+)",', text[text.index("local tides"):]))
    zones = (CONFIG / "SpaceZones.luau").read_text(encoding="utf-8")
    part = zones[zones.index("local weights"):zones.index("local zoneById")]
    weights = {zone: {a: float(v) for a, v in re.findall(r"(\w+) = ([\d.]+)", body)}
               for zone, body in re.findall(r"\n\t(space_\w+) = \{\n((?:\t\t.*\n)+)\t\},", part)}
    need = {"space_open": 0}
    for block in re.findall(r'\{\n\t\tid = "space_.*?\n\t\},', zones, re.S):
        need[re.search(r'id = "(\w+)"', block)[1]] = int(re.search(r"minRocket = (\d)", block)[1])
    cruise = [int(v) for v in re.findall(r"cruise = (\d+), boost", zones)]
    tide_list = re.findall(r'id = "(\w+)",\n\t\tname = "[^"]+",\n\t\tluck = ([\d.]+)', zones)
    tide_list = [(name, float(luck)) for name, luck in tide_list]
    rewards = {k: int(v) for k, v in re.findall(r"\t\t(space_\w+) = (\d+),", zones[zones.index("local rewards"):])}
    site_reward = int(re.search(r"\tsite = (\d+),", zones[zones.index("local rewards"):])[1])
    fields = re.findall(r"\t(space_\w+) = \{ trails = (\d), clusters = (\d) \}", zones)
    shard_worth = [sum(6 * (int(t) + int(c)) for zone, t, c in fields if need[zone] <= tier) for tier in range(4)]
    assert len(aliens) == 20 and len(weights) == 10 and len(need) == 10 and len(cruise) == 4 and len(tide_list) == 3 and len(fields) == 8
    return aliens, tides, weights, need, cruise, tide_list, rewards, site_reward, shard_worth


ALIENS, TIDES, WEIGHTS, NEED, CRUISE, TIDE_LIST, REWARDS, SITE_REWARD, SHARD_WORTH = load()
MYTHIC = [a for a, (tier, _) in ALIENS.items() if tier == 5][0]
BOOK = [a for a in ALIENS if a != MYTHIC]
SHOAL_LUCK, SHOAL_MULT = 0.25, 2
SHOAL_TIERS = [(1, 50), (2, 38), (3, 12)]
COMET_DUST, RACE_DUST = 30, 25


def tide_at(t):
    slot, inside = int(t // 600), t % 600
    return TIDE_LIST[slot % 3] if 300 <= inside < 540 else (None, 0.0)


def zone_odds(zone, tide, luck, featured=None):
    """Mirror of Luck.odds plus SpaceZones.withTide and withShoal."""
    members = {}
    for alien, share in WEIGHTS[zone].items():
        tier = ALIENS[alien][0]
        if tier < 5 or tide == "comet_pass":
            members.setdefault(tier, {})[alien] = share * (3 if TIDES.get(alien) == tide and tide else 1)
    tier_weight = {t: ps.BASE_WEIGHT[t] * (1 + luck * ps.LUCK_SHARE[t]) for t in members}
    total = sum(tier_weight.values())
    odds = {a: tier_weight[t] / total * w / sum(m.values()) for t, m in members.items() for a, w in m.items()}
    if featured:
        before = odds[featured]
        after = max(before, min(before * SHOAL_MULT, 0.8))
        odds = {a: after if a == featured else p * (1 - after) / (1 - before) for a, p in odds.items()}
    return odds


def pick(rng, pairs):
    left, last = rng.random(), None
    for last, chance in pairs:
        left -= chance
        if left < 0:
            break
    return last


def pick_shoal(rng, zone):
    tier = rng.choices([t for t, _ in SHOAL_TIERS], [w for _, w in SHOAL_TIERS])[0]
    return rng.choice([a for a in WEIGHTS[zone] if ALIENS[a][0] == tier])


# ==== ONE LOOP FOR LAND AND SPACE =============================================
class Player:
    def __init__(self, rng, beams, level=None):
        self.rng, self.beams = rng, beams
        self.level = dict(level or {"beamer": 0, "scanner": 0, "pack": 0, "rocket": 0})
        self.t = self.dust = self.pack_value = self.earned = self.world = 0.0
        self.in_pack = self.catches = 0
        self.counts, self.first, self.claimed, self.sites_done = {}, {}, set(), 0
        self.site, self.spot, self.zone = self.level["rocket"], 0, "space_open"
        self.shoal = None

    def best_zones(self):
        top = max(n for n in NEED.values() if n <= self.level["rocket"])
        return [z for z, n in NEED.items() if n == top and z not in ("space_open", "space_lost_moon")]

    def pick_zone(self):
        # Book hunters go where something is missing, else to the newest zones.
        open_zones = [z for z, n in NEED.items() if n <= self.level["rocket"]]
        missing = [z for z in open_zones if z != "space_lost_moon" and any(a in BOOK and ("s", a) not in self.counts for a in WEIGHTS[z])]
        best = self.best_zones()
        choice = [z for z in best if z in missing] or (missing if self.rng.random() < 0.5 else None) or best
        self.zone = self.rng.choice(choice)

    def catch(self, space, shoal_share=SHOAL_SHARE):
        rng, level = self.rng, self.level
        luck, speed = ps.SCANNER[level["scanner"]]
        luck += ps.SITE_LUCK * self.sites_done
        if space:
            tide, tide_luck = tide_at(self.t)
            inside = rng.random() < shoal_share
            featured = pick_shoal(rng, self.zone) if inside else None
            luck = min(ps.LUCK_CAP, luck + tide_luck + (SHOAL_LUCK if inside else 0))
            alien = pick(rng, zone_odds(self.zone, tide, luck, featured).items())
            (tier, factor), key, variant = ALIENS[alien], ("s", alien), tide == "comet_pass"
        else:
            cycle = int(self.t // ps.WEATHER_INTERVAL)
            variant = self.t % ps.WEATHER_INTERVAL < ps.WEATHER_DURATION and cycle % 2 == self.site // 2
            night = self.t % (ps.DAY + ps.NIGHT) >= ps.DAY
            luck = min(ps.LUCK_CAP, luck + (ps.WEATHER_LUCK if variant else 0))
            slot = pick(rng, ps.odds(self.site, self.spot, night, variant, round(luck, 4)))
            tier, factor, key = ps.SLOT_TIER[slot], ps.SITES[self.site][0][slot], (self.site, slot)
        self.t += ps.THROW + max(ps.LURE[2], rng.uniform(ps.LURE[0], ps.LURE[1]) * (1 - speed))
        if tier <= 1 and self.counts.get(key, 0) >= ps.QUICK_AFTER:
            self.t += ps.QUICK_TIME + ps.RESULT_QUICK
            success, perfect = True, False
        else:
            success, seconds = rng.choice(self.beams[tier][level["beamer"]])
            self.t += rng.uniform(*ps.REACTION) + seconds + (ps.RESULT if key in self.counts else ps.RESULT_NEW)
            perfect = success and rng.random() < ps.PERFECT_SHARE
        if success:
            self.catches += 1
            self.counts[key] = self.counts.get(key, 0) + 1
            self.first.setdefault(key, self.t)
            mult = pick(rng, [(m, c) for c, m in ps.SIZES])
            mult *= ps.SHINY[1] if rng.random() < ps.SHINY[0] else 1
            mult *= ps.WEATHER_VARIANT[1] if variant and rng.random() < ps.WEATHER_VARIANT[0] else 1
            value = round(ps.BASE_VALUE[tier] * factor * mult)
            bonus = round(value * ps.PERFECT_BONUS) if perfect else 0
            self.pack_value += value
            self.dust += bonus
            self.earned += value + bonus
            self.in_pack += 1
        self.t += rng.expovariate(1 / (SPACE_IDLE if space else ps.IDLE))
        if rng.random() < 0.05:
            self.t += rng.expovariate(1 / (ps.BREAK_SHARE / (1 - ps.BREAK_SHARE) * 11 / 0.05))
            if space and rng.random() < HOP:
                self.t += 1500 / CRUISE[level["rocket"]]
                self.pick_zone()
            elif not space:
                self.spot = rng.choice([s for s in range(4 if self.site == 0 else 2) if s != self.spot])

    def world_income(self, seconds, space):
        """What a casual player picks up on the way, per second (shards, showers or comet, races)."""
        tier = self.level["rocket"]
        mult = ps.WORLD_MULT[tier]
        if space:
            rate = 0.25 * SHARD_WORTH[tier] / ps.SHARD_RESPAWN + 0.25 * COMET_DUST / 1800 + RACE_DUST / (RACE_MINUTES * 60)
        else:
            rate = 0.25 * ps.SHARD_SUPPLY / ps.SHARD_RESPAWN + 0.25 * ps.METEOR_WORTH / ps.METEOR_PERIOD
        amount = rate * mult * seconds
        self.dust += amount
        self.world += amount

    def sell(self, space):
        if space:
            self.t += DOCK_TIME + 2 * BUOY_DISTANCE / CRUISE[self.level["rocket"]] * self.rng.uniform(0.7, 1.5)
        else:
            self.t += self.rng.uniform(*ps.SELL_TRIP)
        self.dust += self.pack_value
        self.pack_value, self.in_pack = 0.0, 0


def steady(rng, beams, space, tier, gear, hours, shoal_share=SHOAL_SHARE, zone=None, world=True):
    """Income per minute with fixed gear, after the learning phase."""
    player = Player(rng, beams, dict(zip(("beamer", "scanner", "pack"), gear), rocket=tier))
    player.counts = {k: 5 for k in [("s", a) for a in ALIENS] + [(tier, s) for s in range(11)]}
    if space:
        player.zone = zone or player.rng.choice(player.best_zones())
    while player.t < hours * 3600:
        before = player.t
        player.catch(space, shoal_share)
        if zone:
            player.zone = zone
        if player.in_pack >= ps.PACK[player.level["pack"]]:
            player.sell(space)
        if world:
            player.world_income(player.t - before, space)
    return (player.earned + player.world) / (player.t / 60)


def career(rng, beams, space_share, max_hours):
    """A whole life from the first catch on. space_share: 0 = only land, 1 = space whenever possible."""
    player = Player(rng, beams)
    marks, gifts, days = {}, 0, 0
    player.t = rng.uniform(*ps.FIRST_WALK)
    space, block_end = False, None
    while player.t < max_hours * 3600:
        before = player.t
        if block_end is None and player.catches >= FIRST_FLIGHT_CATCHES and space_share > 0:
            block_end = player.t
            marks["first flight"] = player.t
        if block_end is not None and player.t >= block_end:
            wants_space = rng.random() < space_share
            if wants_space != space:
                player.t += LAUNCH if wants_space else LANDING
            space, block_end = wants_space, player.t + BLOCK
            if space:
                player.pick_zone()
        player.catch(space)
        if player.catches <= ps.LEARN_CATCHES:
            player.t += ps.LEARN_EXTRA

        # book of the sites and of the Starsea
        for s in range(4 if player.site == 0 else 2):
            slots = (ps.MEADOW if player.site == 0 else ps.SPOT_SLOTS)[s]
            key = (player.site, "spot", s)
            if key not in player.claimed and all((player.site, k) in player.counts for k in slots if k != 10):
                player.claimed.add(key)
                player.dust += ps.MEADOW_REWARD[s] if player.site == 0 else ps.SPOT_REWARD[player.site]
        if (player.site, "site") not in player.claimed and all((player.site, k) in player.counts for k in range(10)):
            player.claimed.add((player.site, "site"))
            player.sites_done += 1
            player.dust += ps.SITE_REWARD[player.site]
        if space:
            for zone, pool in WEIGHTS.items():
                if zone not in player.claimed and NEED[zone] <= player.level["rocket"] and all(("s", a) in player.counts for a in pool if a != MYTHIC):
                    player.claimed.add(zone)
                    player.dust += REWARDS[zone]
            if "starsea" not in player.claimed and all(("s", a) in player.counts for a in BOOK):
                player.claimed.add("starsea")
                player.sites_done += 1
                player.dust += SITE_REWARD
        while player.t >= (gifts + 1) * ps.GIFT_INTERVAL:
            player.dust += ps.GIFTS[gifts % len(ps.GIFTS)] * ps.ROCKET_MULT[player.level["rocket"]]
            gifts += 1
        if player.t >= days * ps.SESSION + 1500:
            player.dust += ps.QUESTS_PER_DAY * ps.QUEST_REWARD_AVG * ps.ROCKET_MULT[player.level["rocket"]]
            days += 1
        player.world_income(player.t - before, space)

        options = [(ps.PRICES[k][v], k) for k, v in player.level.items() if v < len(ps.PRICES[k])]
        goal = min(options) if options else None
        ready = goal and player.dust + player.pack_value >= goal[0]
        if player.in_pack >= ps.PACK[player.level["pack"]] or ready:
            player.sell(space)
            while goal and player.dust >= goal[0]:
                if space:  # tools are sold at the station
                    player.t += 1200 / CRUISE[player.level["rocket"]]
                player.dust -= goal[0]
                player.level[goal[1]] += 1
                player.t += ps.BUY_TIME
                if goal[1] == "rocket":
                    tier = player.level["rocket"]
                    marks[f"rocket {tier}"] = player.t
                    player.site, player.spot = tier, 0
                    player.t += (LANDING if not space else 0) + ps.EXPLORE_NEW_SITE
                    if space:
                        player.pick_zone()
                options = [(ps.PRICES[k][v], k) for k, v in player.level.items() if v < len(ps.PRICES[k])]
                goal = min(options) if options else None
            if goal is None and "all gear max" not in marks:
                marks["all gear max"] = player.t
        if space_share > 0 and "space book" not in marks and all(("s", a) in player.first for a in BOOK):
            marks["space book"] = player.t
        if ("s", MYTHIC) in player.first and "mythic" not in marks:
            marks["mythic"] = player.t
        if "all gear max" in marks and (space_share == 0 or ("space book" in marks and "mythic" in marks)):
            break
    for count in (5, 10, 15):
        times = sorted(v for (kind, _), v in player.first.items() if kind == "s")
        if len(times) >= count:
            marks[f"{count} space species"] = times[count - 1]
    return marks


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=int, default=60)
    parser.add_argument("--hours", type=float, default=60, help="simulated hours per steady value")
    parser.add_argument("--seed", type=int, default=1)
    args = parser.parse_args()
    rng = random.Random(args.seed)
    beams = ps.build_beam_table(rng)

    print("Stardust per minute with the usual gear (catching plus casual shards; no book, gifts, tasks)")
    print(f"  {'progress':16}{'land':>8}{'space':>8}{'ratio':>8}{'no shoals':>11}{'ratio':>8}")
    worst = 0.0
    for name, tier, gear in GEAR:
        land = steady(rng, beams, False, tier, gear, args.hours * 3)
        space = steady(rng, beams, True, tier, gear, args.hours * 3)
        plain = steady(rng, beams, True, tier, gear, args.hours * 3, 0.0)
        worst = max(worst, abs(space / land - 1))
        print(f"  {name:16}{land:8.0f}{space:8.0f}{space / land:8.2f}{plain:11.0f}{plain / land:8.2f}")
    print(f"  largest gap {worst * 100:.0f} % (aim: 15 % at most) {'ok' if worst <= 0.15 else 'MISS'}")

    print("\nper zone, gear of the rocket it needs")
    for zone, need in sorted(NEED.items(), key=lambda z: z[1]):
        print(f"  {zone:22} rocket {need}  {steady(rng, beams, True, need, GEAR[need][2], args.hours, zone=zone):5.0f} / min")

    print("\nmedian play time until ...")
    names = ["first flight", "rocket 1", "rocket 2", "rocket 3", "5 space species", "10 space species", "15 space species",
             "space book", "mythic", "all gear max"]
    shares = (0.0, 0.3, 0.5, 1.0)
    table = {s: [career(rng, beams, s, 80) for _ in range(args.runs)] for s in shares}
    print("  " + f"{'share of time in space':22}" + "".join(f"{s * 100:9.0f} %" for s in shares))
    for name in names:
        cells = []
        for share in shares:
            values = [m.get(name, math.inf) for m in table[share]]
            middle = statistics.median(values)
            cells.append(f"{ps.clock(middle) if middle < math.inf else '-':>11}")
        print(f"  {name:22}" + "".join(cells))


if __name__ == "__main__":
    main()
