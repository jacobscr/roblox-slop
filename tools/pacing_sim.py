#!/usr/bin/env python3
"""Monte-Carlo pacing model for Star Pals (standard library only).

Run:  python3 tools/pacing_sim.py [--runs 300] [--seed 1]

SOURCE OF TRUTH IS src/shared/Config/*.luau. The block "COPY OF CONFIG" below is a hand-kept
copy of those numbers. Change Config first, then this block, then run again.
The PLAYER MODEL block is an assumption, not measured with real people.
"""
import argparse
import functools
import random
import statistics

# ==== COPY OF CONFIG (Config/*.luau is the source of truth) ==================
RARITIES = ["common", "uncommon", "rare", "epic", "legendary", "mythic"]
BASE_WEIGHT = [60, 25, 10, 4, 0.9, 0.1]
LUCK_SHARE = [0, 0.5, 1, 1, 1, 1]
BASE_VALUE = [10, 25, 80, 300, 1500, 10000]
# curiousMin, curiousMax, shyMin, shyMax, fill, drain, patience
CATCH = [
    (2.2, 3.2, 0.7, 0.9, 30, 8, 20),
    (1.9, 2.8, 0.8, 1.0, 26, 12, 20),
    (1.6, 2.4, 0.9, 1.2, 22, 20, 22),
    (1.4, 2.0, 1.0, 1.3, 18, 32, 24),
    (1.2, 1.8, 1.2, 1.35, 15, 22.8, 26),
    (1.1, 1.6, 1.2, 1.5, 13, 48, 28),
]
SIZES = [(0.10, 0.6), (0.70, 1.0), (0.16, 1.6), (0.04, 3.0)]
SHINY = (1 / 40, 3)
WEATHER_VARIANT = (1 / 8, 2)
WEATHER_LUCK, SITE_LUCK, LUCK_CAP = 0.35, 0.05, 3.0
DAY, NIGHT, WEATHER_INTERVAL, WEATHER_DURATION = 600, 300, 600, 180
LURE = (2, 6, 1)  # min, max, floor
PERFECT_BONUS = 0.15

# Per site: value factors of c1 c2 c3 u1 u2 r1 r2 e1 e2 l (m); index of the night-only epic.
SITES = [
    ([0.8, 0.85, 0.9, 0.85, 0.9, 0.9, 0.95, 1.0, 0.95, 1.0], 7),
    ([0.95, 1.0, 0.95, 1.0, 1.0, 1.0, 1.05, 1.0, 1.1, 1.1, 1.0], 8),
    ([1.1, 1.1, 1.15, 1.1, 1.15, 1.15, 1.2, 1.15, 1.25, 1.25], 8),
    ([1.25, 1.25, 1.3, 1.25, 1.3, 1.3, 1.35, 1.4, 1.3, 1.4, 1.3], 7),
]
SLOT_TIER = [0, 0, 0, 1, 1, 2, 2, 3, 3, 4, 5]
SPOT_SLOTS = [[0, 1, 3, 5, 7, 9], [1, 2, 4, 6, 8, 9, 10]]  # spot A, spot B
# Bubble Meadow: slot -> home weight per spot (MEADOW_WEIGHTS in Config/Sites.luau). The last two are hidden.
MEADOW = [
    {0: .25, 1: .75, 3: 1, 5: .75, 7: .75, 9: 1},
    {1: .25, 2: .75, 4: 1, 6: .75, 8: .75, 9: 1},
    {0: .75, 1: .25, 3: .75, 5: 1.25, 7: .75, 9: 1},
    {0: .5, 1: .5, 3: .5, 4: .5, 5: .5, 6: .5, 7: 1.25, 9: 1},
    {0: .5, 1: .5, 3: .75, 5: .75, 7: .5, 8: .5, 9: 1.5},
    {1: .5, 2: .5, 4: .75, 6: 1.25, 8: 1.25, 9: 1},
]
# The open world, everything times WORLD_MULT except the discoveries
# (world/MeadowLife.luau, Config/Shards, WorldEvents, Residents).
WORLD_MULT = [1, 1.5, 2, 3]
SHARD_SUPPLY, SHARD_RESPAWN = 54 + 36 + 36, 720   # clusters + singles + trails, worth of one full round
METEOR_PERIOD, METEOR_WORTH = 900, 12 * 4 * 2     # impacts, shards each, value
CAPSULES = [10, 10, 10, 10, 30]                   # per day
RESIDENTS = [80, 70, 60, 60, 150, 60]           # once per player
DISCOVERIES = [150, 400, 1000, 2000]              # per hidden spot, two per site

BEAMER = [(1.0, 0.40, 1.0), (1.1, 0.44, 1.18), (1.2, 0.48, 1.36),
          (1.35, 0.52, 1.67), (1.55, 0.56, 1.82), (1.8, 0.60, 2.21)]  # power, grace, drainMult
SCANNER = [(0.0, 0.0), (0.15, 0.10), (0.35, 0.20), (0.60, 0.30), (1.0, 0.45), (1.5, 0.60)]  # luck, lureSpeed
PACK = [15, 25, 40, 60, 90, 150]
PRICES = {
    "beamer": [60, 500, 3000, 36000, 110000],
    "scanner": [250, 1200, 7500, 45000, 160000],
    "pack": [100, 800, 4500, 38000, 80000],
    "rocket": [750, 6500, 32000],
    "suit": [900, 7000, 33000],
}
TREATS = {"speedy_snack": (10, 0, 0.5), "star_candy": (10, 0.2, 1), "moon_cake": (25, 0.5, 1)}

SPOT_REWARD = [300, 800, 2000, 4000]
MEADOW_REWARD = [300, 300, 150, 150]
SITE_REWARD = [1000, 2500, 6000, 12000]
GIFT_INTERVAL = 600
GIFTS = [50, 100, 50, 150, 100]
QUEST_REWARD_AVG, QUESTS_PER_DAY = 163, 3
ROCKET_MULT = [1, 2, 4, 6]
QUICK_AFTER, QUICK_TIME = 5, 0.8

# ==== PLAYER MODEL (assumptions) =============================================
REACTION = (0.25, 0.60)      # seconds to follow a mood change
THROW, RESULT, RESULT_NEW, RESULT_QUICK = 0.6, 1.2, 3.0, 0.6
FIRST_WALK = (25, 45)        # join, look around, walk 30 studs, first throw
LEARN_CATCHES, LEARN_EXTRA = 4, 14.0   # extra seconds per catch while learning
IDLE = 2.0                   # mean pause between two catches
BREAK_SHARE = 0.18           # looking around, chatting, changing spots, menus
SELL_TRIP = (25, 45)         # walk to the kiosk, sell, walk back
BUY_TIME = 8.0
TRAVEL, EXPLORE_NEW_SITE = 15.0, 60.0
PERFECT_SHARE = 0.6
# Share of the open world a player takes. "casual" picks up what lies on the way, "keen" does everything they can find.
# The other sites are counted as if they were already as rich as Bubble Meadow.
WORLD = {
    #          shards, star showers, capsules, residents done after (minutes each), hidden spots found
    "none": (0, 0, 0, None, 0),
    "casual": (0.25, 0.25, 2, 12, 0),
    "keen": (0.6, 0.6, 5, 5, 2),
}
SESSION = 2700               # one real-life day of play = one set of daily quests
DT = 1 / 60


def beam_sim(rng, tier, beamer, never_release=False):
    """Mirror of CatchSim: returns (success, seconds)."""
    cmin, cmax, smin, smax, fill, drain, patience = CATCH[tier]
    power, grace, drain_mult = BEAMER[beamer]
    fill, drain = fill * power * DT, drain * drain_mult * DT
    progress, step, end_step, curious = 25.0, 0, 0, False
    limit = round(patience / DT)
    while True:
        curious = not curious
        duration = rng.uniform(cmin, cmax) if curious else rng.uniform(smin, smax)
        reaction = 0 if step == 0 else rng.uniform(*REACTION)
        begin, end_step = end_step, round((end_step * DT + duration) / DT)
        shy_held = 0
        for step in range(begin, end_step):
            since = (step - begin) * DT
            if curious:
                holding = never_release or since >= reaction
                progress += fill if holding else 0
            else:
                # the 0.5 s warning already ran, so only slow reactions hold into the shy phase
                holding = never_release or since < reaction - 0.5
                if holding:
                    shy_held += 1
                    if shy_held * DT > grace + 1e-6:
                        progress -= drain
            if progress >= 100 - 1e-6:
                return True, (step + 1) * DT
            if progress <= 0 or step + 1 >= limit:
                return False, (step + 1) * DT


def build_beam_table(rng, samples=150):
    return [[[beam_sim(rng, t, b) for _ in range(samples)] for b in range(6)] for t in range(6)]


@functools.lru_cache(maxsize=None)
def odds(site, spot, night, weather, luck):
    """Mirror of Luck.odds: list of (slot, chance)."""
    factors, night_slot = SITES[site]
    members, shares = {}, MEADOW[spot] if site == 0 else None
    for slot in shares or SPOT_SLOTS[spot]:
        if slot >= len(factors) or (slot == night_slot and not night):
            continue
        if slot == 10 and not (night if site == 1 else weather):
            continue
        members.setdefault(SLOT_TIER[slot], []).append(slot)
    part = {t: [shares[s] if shares else 1 / len(m) for s in m] for t, m in members.items()}
    weights = {t: BASE_WEIGHT[t] * (1 + luck * LUCK_SHARE[t]) for t in members}
    total = sum(weights[t] * sum(part[t]) for t in members)
    return tuple((s, weights[t] * p / total) for t, m in members.items() for s, p in zip(m, part[t]))


MEAN_MULT = sum(c * m for c, m in SIZES) * (1 + SHINY[0] * (SHINY[1] - 1))


def expected_value(site, luck, night=False):
    return sum(BASE_VALUE[SLOT_TIER[s]] * SITES[site][0][s] * p
               for spot in (0, 1) for s, p in odds(site, spot, night, False, luck)) / 2 * MEAN_MULT


def play(rng, beams, max_hours=40, world="none"):
    t, dust, value_in_pack, in_pack = 0.0, 0.0, 0.0, 0
    level = {"beamer": 0, "scanner": 0, "pack": 0, "rocket": 0, "suit": 0}
    site = spot = 0
    counts, claimed, done_sites = {}, set(), 0
    marks, bought_at_catch = {}, None
    catches = gifts = quest_days = 0
    side_income = 0.0
    shard_share, meteor_share, capsules, resident_minutes, secrets = WORLD[world]
    caught = world_income = seen = 0.0
    arrived, quests_done, found, day = 0.0, 0, 0, -1
    ledger = {}  # time -> (worth of all catches, stardust from the open world)
    t += rng.uniform(*FIRST_WALK)

    def next_goal():
        options = [(PRICES[k][v], k) for k, v in level.items() if v < len(PRICES[k])]
        return min(options) if options else None

    while t < max_hours * 3600:
        # one catch
        cycle = int(t // WEATHER_INTERVAL)
        weather = t % WEATHER_INTERVAL < WEATHER_DURATION and cycle > 0 and cycle % 2 == site // 2
        night = t % (DAY + NIGHT) >= DAY
        scan_luck, lure_speed = SCANNER[level["scanner"]]
        luck = min(LUCK_CAP, scan_luck + (WEATHER_LUCK if weather else 0) + SITE_LUCK * done_sites)
        t += THROW
        if catches == 0:
            slot, lure = rng.choice([0, 1]), 1.0
        else:
            pick, slot = rng.random(), 0
            for slot, chance in odds(site, spot, night, weather, luck):
                pick -= chance
                if pick < 0:
                    break
            lure = max(LURE[2], rng.uniform(LURE[0], LURE[1]) * (1 - lure_speed))
        t += lure
        tier, key = SLOT_TIER[slot], (site, slot)
        if tier <= 1 and counts.get(key, 0) >= QUICK_AFTER:
            t += QUICK_TIME + RESULT_QUICK
            success, perfect = True, False
        else:
            success, seconds = rng.choice(beams[tier][level["beamer"]])
            t += rng.uniform(*REACTION) + seconds + (RESULT if key in counts else RESULT_NEW)
            perfect = success and rng.random() < PERFECT_SHARE
        if success:
            if catches == 0:
                marks["first catch"] = t
            catches += 1
            counts[key] = counts.get(key, 0) + 1
            pick, mult = rng.random(), 1.0
            for chance, mult in SIZES:
                pick -= chance
                if pick < 0:
                    break
            if catches == 1:
                mult = 1.0
            elif rng.random() < SHINY[0]:
                mult *= SHINY[1]
            if weather and rng.random() < WEATHER_VARIANT[0]:
                mult *= WEATHER_VARIANT[1]
            value = round(BASE_VALUE[tier] * SITES[site][0][slot] * mult)
            value_in_pack += value
            caught += value
            in_pack += 1
            if perfect:
                dust += round(value * PERFECT_BONUS)
                caught += round(value * PERFECT_BONUS)
        if catches <= LEARN_CATCHES:
            t += LEARN_EXTRA
        t += rng.expovariate(1 / IDLE)
        if rng.random() < 0.05:  # wander off; 5 % of catches, sized to match BREAK_SHARE
            t += rng.expovariate(1 / (BREAK_SHARE / (1 - BREAK_SHARE) * 11 / 0.05))
            spot = rng.choice([s for s in range(4 if site == 0 else 2) if s != spot])

        # book, gifts, quests
        for s in range(4 if site == 0 else 2):  # without the hidden ones
            if ("spot", site, s) not in claimed and all((site, k) in counts for k in (MEADOW if site == 0 else SPOT_SLOTS)[s] if k != 10):
                claimed.add(("spot", site, s))
                reward = MEADOW_REWARD[s] if site == 0 else SPOT_REWARD[site]
                side_income += reward
                dust += reward
        if ("site", site) not in claimed and all((site, k) in counts for k in range(10)):
            claimed.add(("site", site))
            done_sites += 1
            side_income += SITE_REWARD[site]
            dust += SITE_REWARD[site]
        while t >= (gifts + 1) * GIFT_INTERVAL:
            amount = GIFTS[gifts % len(GIFTS)] * ROCKET_MULT[level["rocket"]]
            gifts += 1
            dust += amount
            side_income += amount
        if t >= quest_days * SESSION + 1500:  # the day's quests are done after about 25 minutes
            amount = QUESTS_PER_DAY * QUEST_REWARD_AVG * ROCKET_MULT[level["rocket"]]
            quest_days += 1
            dust += amount
            side_income += amount

        # the open world
        mult, before = WORLD_MULT[level["rocket"]], world_income
        world_income += (t - seen) * mult * (shard_share * SHARD_SUPPLY / SHARD_RESPAWN + meteor_share * METEOR_WORTH / METEOR_PERIOD)
        seen = t
        if int(t // SESSION) > day:
            day = int(t // SESSION)
            world_income += mult * sum(CAPSULES[:capsules])
        if resident_minutes and quests_done < len(RESIDENTS) and t - arrived > (quests_done + 1) * resident_minutes * 60:
            world_income += mult * RESIDENTS[quests_done]
            quests_done += 1
        if found < secrets and t - arrived > (found + 1) * 600:
            world_income += DISCOVERIES[site]
            found += 1
        dust += world_income - before
        for minute in (15, 45, 120, 600):
            if t >= minute * 60 and minute not in ledger:
                ledger[minute] = (caught, world_income)

        # sell and buy
        goal = next_goal()
        if goal is None:
            break
        if in_pack >= PACK[level["pack"]] or (in_pack > 0 and dust + value_in_pack >= goal[0]) or dust >= goal[0]:
            t += rng.uniform(*SELL_TRIP)
            dust, value_in_pack, in_pack = dust + value_in_pack, 0.0, 0
            while goal and dust >= goal[0]:
                price, line = goal
                dust -= price
                level[line] += 1
                t += BUY_TIME
                if bought_at_catch is None:
                    bought_at_catch = catches
                    marks["first upgrade"] = t
                elif "second upgrade" not in marks:
                    marks["second upgrade"] = t
                if line == "rocket":
                    marks[["Pink Dunes", "Crystal Hollow", "Frost Lake"][level["rocket"] - 1]] = t
                    site, spot = level["rocket"], 0
                    t += TRAVEL + EXPLORE_NEW_SITE
                    arrived, quests_done, found = t, 0, 0
                goal = next_goal()
            if goal is None:
                marks["all gear max"] = t
                break
    book = t if len(counts) >= 42 else None
    return marks, {"catches": catches, "species": len(counts), "book": book, "first buy after catches": bought_at_catch,
                   "side income": side_income, "hours": t / 3600, "ledger": ledger}


TARGETS = [  # name, low, high in seconds (docs/KONZEPT.md section 7)
    ("first catch", 0, 60), ("first upgrade", 300, 300), ("second upgrade", None, None), ("Pink Dunes", 900, 900),
    # "first upgrade" is early on purpose: KONZEPT section 9 wants it after 3 to 4 catches.
    ("Crystal Hollow", 2700, 3600), ("Frost Lake", 7200, 7200), ("all gear max", 36000, 54000),
]


def clock(s):
    return f"{int(s // 3600)}h{int(s % 3600 // 60):02d}m" if s >= 3600 else f"{int(s // 60)}m{int(s % 60):02d}s"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=int, default=300)
    parser.add_argument("--seed", type=int, default=1)
    args = parser.parse_args()
    rng = random.Random(args.seed)
    beams = build_beam_table(rng)
    runs = [play(rng, beams) for _ in range(args.runs)]

    print(f"{'milestone':16}{'p10':>9}{'median':>9}{'p90':>9}   target (+-20 %)")
    for name, low, high in TARGETS:
        values = sorted(r[0].get(name, 9e9) for r in runs)
        med = statistics.median(values)
        if low is None:
            print(f"{name:16}{clock(values[len(values) // 10]):>9}{clock(med):>9}{clock(values[len(values) * 9 // 10]):>9}   (no target)")
            continue
        ok = "ok" if low * 0.8 <= med <= high * 1.2 else "MISS"
        target = clock(high) if low in (0, high) else f"{clock(low)} - {clock(high)}"
        print(f"{name:16}{clock(values[len(values) // 10]):>9}{clock(med):>9}{clock(values[len(values) * 9 // 10]):>9}   {target:18}{ok}")

    def med(key):
        return statistics.median(r[1][key] for r in runs)
    print(f"\nfirst buy after {med('first buy after catches'):.0f} catches; at max gear: {med('catches'):.0f} catches, "
          f"{med('species'):.0f}/42 species, {med('side income'):.0f} Stardust from book/gifts/quests, "
          f"total prices {sum(map(sum, PRICES.values()))}")

    print("\nopen world, share of what catching brings in the same time (aim: about 25 % at most, also for keen players)")
    for world in ("casual", "keen"):
        sample = [play(rng, beams, world=world) for _ in range(max(20, args.runs // 4))]
        cells = []
        for minute in (15, 45, 120, 600):
            shares = [r[1]["ledger"][minute][1] / r[1]["ledger"][minute][0] for r in sample if minute in r[1]["ledger"]]
            cells.append(f"{minute} min {statistics.median(shares) * 100:3.0f} %")
        marks = [statistics.median(r[0].get(name, 9e9) for r in sample) for name in ("Pink Dunes", "Crystal Hollow", "Frost Lake", "all gear max")]
        print(f"  {world:7} " + "  ".join(cells) + "   sites after " + " / ".join(map(clock, marks)))

    print("\nexpected value per catch (day, no weather):")
    for site in range(4):
        print("  site", site, " ".join(f"L+{int(l * 100)}%={expected_value(site, l):.0f}" for l in (0, 0.35, 0.6, 1, 1.5)))
    print("\ntreat: price vs. extra value per catch (site with its usual scanner)")
    for name, (price, extra, lure_mult) in TREATS.items():
        gains = []
        for level, s in ((0, 0), (1, 1), (2, 2), (4, 3)):
            luck, speed = SCANNER[level]
            saved = 4 * (1 - speed) * (1 - lure_mult) / 13  # share of a ~13 s catch cycle
            gains.append(expected_value(s, luck + extra) - expected_value(s, luck) + saved * expected_value(s, luck))
        print(f"  {name:13}{price:4}  " + " ".join(f"{g:.1f}" for g in gains))

    print("\nbeam per beamer 0 to 5: never release wins (seconds) / reacting player (seconds)")
    for t, name in enumerate(RARITIES):
        cells = []
        for b in range(6):
            held = [beam_sim(rng, t, b, True) for _ in range(400)]
            good = [beam_sim(rng, t, b) for _ in range(200)]
            wins = [s for ok, s in held if ok]
            cells.append(f"{len(wins) / 4:3.0f}% {statistics.mean(wins) if wins else 0:4.1f}/{statistics.mean(s for _, s in good):4.1f}")
        print(f"  {name:10} " + " | ".join(cells))


if __name__ == "__main__":
    main()
