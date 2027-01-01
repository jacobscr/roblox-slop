"""Which animals belong to which place, common to mythic. Files that do not exist yet are skipped."""
import importlib.util

PLACES = {  # key: (title, file name of the overview sheet, animals)
    "meadow": ("Bubble Meadow: alle Arten, dazu das mythische Razkorn", "sammelblatt", "tuftle blibbo wadlo blumsy lillop hummbo glubbin noctulip pearlo solmellow razkorn"),
    "dunes": ("Pink Dunes: alle Arten", "sammelblatt_pink_dunes", "sandoo pebbo breezlo palmoo boldozy fennip kitelo melodune duskaboo mirajoo razkorn"),
    "hollow": ("Crystal Hollow: alle Arten", "sammelblatt_crystal_hollow", "prizzle glintle fungloo chimbo flapsi opalou lumello quartzel starloom kaleidoo"),
    "lake": ("Frost Lake: alle Arten", "sammelblatt_frost_lake", "chillop flurrbo mittsy plungo glissy sealumi hushoo lunafin auroo polaroo glaskrag"),
    "starsea": ("Starsea: alle Arten", "sammelblatt_starsea", "twinkip moofin crumbit zippet glimsy snoozle floofel orbitoo cometot noodlune nebbit flarepup shelluna wispern mooncalf saturnip veiloo novabun eclipsoo vastara"),
}


def animals(place):
    return [n for n in PLACES[place][2].split() if importlib.util.find_spec("species." + n)]


ORDER = animals("meadow")
