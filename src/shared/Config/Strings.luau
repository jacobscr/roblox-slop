--!strict
-- Every player-facing text except names and blurbs, which live next to their data
-- (Aliens, Gear, Treats, Sites, Rarities, Conditions, Economy.sizes).
-- {name} marks a value; {luck} expects Format.luck, {time} Format.time, {amount} Format.compact.
-- Use Strings.get(key, { name = ... }). Guide lines: 8 words at most.

local texts: { [string]: string } = {
	["game.title"] = "Star Pals",
	["common.ok"] = "OK",
	["common.close"] = "Close",
	["common.back"] = "Back",
	["common.yes"] = "Yes",
	["common.no"] = "No",
	["common.skip"] = "Skip",
	["common.sure"] = "Sure?",
	["common.max"] = "MAX",
	["common.owned"] = "Owned",
	["common.locked"] = "Locked",
	["common.new"] = "NEW!",
	["common.loading"] = "Loading...",
	["common.soon"] = "Coming soon!",

	-- Tutorial with Pip. guide.<step> matches Profile.tutorial and Guide.Step(n).
	["guide.1"] = "Walk to the glowing spot!",
	["guide.2"] = "Lure an alien!",
	["guide.3"] = "Hold the beam!",
	["guide.3.tap"] = "Tap to start the beam!",
	["guide.4"] = "Sell it at my kiosk!",
	["guide.5"] = "Buy a better Beamer!",
	["guide.6"] = "Great job! Fill your Alien Book!",
	["guide.release"] = "It looks shy! Let go!",
	["guide.rocket"] = "Use your rocket to find new places!",
	["guide.more"] = "Catch a few more aliens!",
	["guide.skip"] = "Skip tutorial",

	-- Catching
	["catch.lure"] = "Lure",
	["catch.waiting"] = "Shh... something is coming!",
	["catch.hold"] = "Hold!",
	["catch.tap"] = "Tap!",
	["catch.release"] = "Let go!",
	["catch.curious"] = "Curious",
	["catch.shy"] = "Shy",
	["catch.trust"] = "Trust",
	["catch.cancel"] = "Stop",
	["catch.fled"] = "It ran off! You keep your treat.",
	["catch.missed"] = "It got bored. Try again!",
	["catch.perfect"] = "Perfect! +{amount} Stardust",
	["catch.success"] = "{name} is your pal now!",
	["catch.quick"] = "Quick Catch",
	["catch.quick.unlocked"] = "Quick Catch unlocked for {name}!",
	["catch.auto"] = "Auto Catch",
	["catch.auto.unlocked"] = "Auto Catch unlocked!",
	["catch.auto.call"] = "Look! Something special is here!",
	["catch.keep"] = "Keep holding!",
	["catch.good"] = "Good!",
	["catch.ready"] = "Almost...",
	["catch.wait"] = "Wait...",
	["catch.tapRelease"] = "Tap to let go!",
	["catch.careful"] = "Careful",

	-- Reveal card
	["reveal.value"] = "Worth {amount}",
	["reveal.size"] = "Size: {size}",
	["reveal.shiny"] = "SHINY!",
	["reveal.record"] = "New record!",
	["reveal.keep"] = "Tap to go on",
	["reveal.keepKey"] = "Go on",
	["reveal.newSpecies"] = "New in your book!",

	-- HUD
	["hud.packFull"] = "FULL",
	["hud.chances"] = "Chances",
	["hud.treats"] = "Treats",
	["hud.treatOn"] = "{count} left",
	["treats.title"] = "Pick a treat",
	["treats.stop"] = "Stop",
	["treats.getMore"] = "Get it at Pip's kiosk.",

	-- Backpack
	["pack.title"] = "Bag",
	["pack.count"] = "{count} / {max}",
	["pack.full"] = "Bag full!\nSell at the kiosk.",
	["pack.empty"] = "No aliens yet. Go catch some!",
	["pack.sellHint"] = "Sell it at Pip's kiosk.",
	["pack.sort"] = "Sort:",
	["pack.sort.value"] = "Value",
	["pack.sort.rarity"] = "Rarity",
	["pack.sort.new"] = "Newest",
	["pack.follow"] = "Walk with me",
	["pack.unfollow"] = "Stay home",

	-- Kiosk
	["kiosk.title"] = "Pip's Kiosk",
	["kiosk.sell"] = "Sell",
	["kiosk.sellAll"] = "Sell all for {amount}",
	["kiosk.sellSelected"] = "Sell {count} for {amount}",
	["kiosk.sellRare"] = "Sell this {rarity} alien?",
	["kiosk.sold"] = "+{amount} Stardust",
	["kiosk.tools"] = "Tools",
	["kiosk.treats"] = "Treats",
	["kiosk.buy"] = "Buy",
	["kiosk.need"] = "{amount} more Stardust",
	["kiosk.bought"] = "You got the {name}!",
	["kiosk.use"] = "Use",
	["kiosk.using"] = "In use",
	["kiosk.stop"] = "Stop using",
	["kiosk.treatLeft"] = "{count} left",
	["kiosk.upgrade"] = "Upgrade",
	["kiosk.sellOne"] = "Sell 1: {amount}",
	["kiosk.sellSingle"] = "Sell: {amount}",
	["kiosk.sellGroup"] = "All {count}: {amount}",
	["kiosk.sureOne"] = "Sell your special one too?",
	["kiosk.sureAll"] = "Sell {count} special ones too?",
	["kiosk.next"] = "Next: {name}",
	["kiosk.companion"] = "Walks with you",
	["kiosk.inPack"] = "In your bag: {count} / {max}",
	["kiosk.precious"] = "Special ones inside: {count}",
	["kiosk.sellHint"] = "Your walking pal is never sold.",
	["stat.power"] = "Beam power",
	["stat.gentle"] = "Forgives",
	["stat.luck"] = "Luck",
	["stat.lure"] = "Lure speed",
	["stat.space"] = "Space",
	["stat.place"] = "New place: {name}",

	-- Alien book
	["book.title"] = "Alien Book",
	["book.found"] = "{found} / {total} found",
	["book.unknown"] = "???",
	["book.chance"] = "Chance now: {chance} · {one}",
	["book.found"] = "{found} / {total} found",
	["book.star.found"] = "Catch one",
	["book.star.big"] = "Catch a Big or Giant one",
	["book.star.special"] = "Catch a Shiny or {variant} one",
	["book.reward"] = "Reward: {reward}",
	["book.reward.short"] = "{amount} Stardust",
	["book.reward.shortLuck"] = "{amount} Stardust, {luck} luck",
	["book.hint.spot"] = "Lives at: {spot}",
	["book.hint.night"] = "Only at night",
	["book.hint.weather"] = "Only during {weather}",
	["book.caught"] = "Caught: {count}",
	["book.best"] = "Biggest: {size}",
	["book.shiny"] = "Shiny found",
	["book.variant"] = "{variant} found",
	["book.claim"] = "Claim",
	["book.claimed"] = "Claimed",
	["book.reward.spot"] = "{amount} Stardust",
	["book.reward.site"] = "{amount} Stardust and {luck} luck forever",
	["book.complete"] = "{name} complete!",
	["book.mythicBonus"] = "Mythics are extra. You don't need them.",

	-- Odds
	["odds.title"] = "Chances here",
	["odds.titleAt"] = "Chances: {name}",
	["odds.luck"] = "Your luck: {luck}",
	["odds.none"] = "Not here now",
	["odds.rounded"] = "Numbers are rounded.",
	["luck.scanner"] = "Scanner",
	["luck.treat"] = "Treat",
	["luck.weather"] = "Weather",
	["luck.buddy"] = "Buddy nearby",
	["hud.dayIn"] = "Day in {time}",
	["hud.nightIn"] = "Night in {time}",
	["hud.buddy"] = "Buddy nearby! {luck} luck",
	["luck.index"] = "Alien Book",

	-- Star map
	["map.title"] = "Star Map",
	["map.fly"] = "Fly",
	["map.here"] = "You are here",
	["map.hereShort"] = "Here",
	["map.found"] = "{found} / {total} pals found",
	["map.buyRocket"] = "Get the {name} at the kiosk",
	["map.weatherNow"] = "{name} now! {time}",
	["map.weatherNext"] = "{name} in {time}",
	["map.nextStop"] = "Next stop: {name}",
	["map.flying"] = "3... 2... 1... Lift off!",
	["map.welcome"] = "Welcome to {name}!",

	-- World
	["world.starMap"] = "Star Map",
	["world.kiosk"] = "Open Kiosk",
	["world.book"] = "Open Alien Book",
	["world.day"] = "Day",
	["world.night"] = "Night",
	["world.nightStart"] = "Night is here. New aliens wake up!",
	["world.dayStart"] = "Good morning!",
	["weather.bubble_rain.start"] = "Bubble Rain on Pompom! {luck} luck!",
	["weather.bubble_rain.end"] = "The bubbles are gone. See you soon!",
	["weather.aurora.start"] = "Aurora over Glimmer! {luck} luck!",
	["weather.aurora.end"] = "The aurora fades away.",
	["announce.legendary"] = "{player} found a Legendary {name}!",
	["announce.mythic"] = "WOW! {player} found the Mythic {name}!",

	-- Gifts and quests
	["gift.title"] = "Free gift",
	["gift.yours"] = "Your gift!",
	["gift.open"] = "Open!",
	["gift.ready"] = "Your gift is ready!",
	["gift.inside"] = "{glyph} + a treat",
	["gift.next"] = "Next gift in {time}",
	["gift.got"] = "You got {reward}!",
	["quest.title"] = "Pip's Tasks",
	["quest.claimed"] = "Done",
	["quest.going"] = "Not yet",
	["quest.wait"] = "Soon",
	["quest.doneShort"] = "Task done!",
	["quest.new"] = "New tasks in {time}",
	["quest.done"] = "Task done! +{amount} Stardust",
	["quest.catch"] = "Catch {goal} aliens",
	["quest.rare"] = "Catch {goal} Rare or better aliens",
	["quest.big"] = "Catch {goal} Big or Giant aliens",
	["quest.sell"] = "Sell {goal} aliens",
	["quest.perfect"] = "Make {goal} perfect catches",
	["quest.night"] = "Catch {goal} aliens at night",

	-- Settings
	["settings.title"] = "Settings",
	["settings.tapToggle"] = "Tap instead of hold",
	["settings.autoCatch"] = "Auto Catch",
	["settings.leftHanded"] = "Button on the left",
	["settings.music"] = "Music",
	["settings.sounds"] = "Sounds",
	["settings.calm"] = "Less motion",
	["settings.clickToggle"] = "Click instead of hold",
	["settings.clickToggle.note"] = "Click once to beam, click again to let go.",
	["settings.tapToggle.note"] = "Tap once to beam, tap again to let go.",
	["settings.autoCatch.note"] = "Stand at a spot. Common to Rare come by themselves.",
	["settings.autoLocked"] = "Catch {goal} aliens first: {count} / {goal}",
	["settings.leftHanded.note"] = "Moves the catch button to the left side.",
	["settings.music.note"] = "Songs in the background.",
	["settings.sounds.note"] = "Clicks, catches and alien noises.",
	["settings.calm.note"] = "No shaking, bouncing or flying things.",

	-- Menu buttons
	["menu.short.book"] = "Book",
	["menu.short.pack"] = "Bag",
	["menu.short.tasks"] = "Tasks",
	["menu.short.settings"] = "Settings",
	["menu.book"] = "Book",
	["menu.pack"] = "Bag",
	["menu.tasks"] = "Tasks",
	["menu.settings"] = "Settings",

	-- Errors. error.<code> matches the codes returned by the server.
	["error.full"] = "Bag full! Sell at the kiosk.",
	["error.far"] = "You are too far away. Go closer!",
	["error.busy"] = "One alien at a time!",
	["error.locked"] = "You can't do that yet.",
	["error.poor"] = "Not enough Stardust yet.",
	["error.maxed"] = "Already the best one!",
	["error.none"] = "You don't have that.",
	["error.invalid"] = "That didn't work. Try again!",
	["error.rate"] = "Slow down a little!",
	["error.early"] = "Too fast! Give it a moment.",
	["error.expired"] = "It already left. Try again!",
	["error.here"] = "You are already here!",
	["error.flying"] = "Hold on, you are flying!",
	-- World events
	["luck.hidden"] = "Hidden spot",
	["sighting.start"] = "A {rarity} alien is here! Follow the light!",
	["sighting.title"] = "{rarity} alien spotted!",
	["sighting.place"] = "{district}, {distance} studs",
	["sighting.time"] = "{time} left",
	["sighting.unknown"] = "???",
	["meteor.soon"] = "Look up! A star shower is coming!",
	["meteor.place"] = "Star shower: {district} in {time}",
	["meteor.now"] = "Stars are falling: {district}!",
	["hidden.found"] = "Secret spot found! +{amount} Stardust",
	["hidden.title"] = "You found {name}!",
	["hidden.count"] = "{found} / {total} secret spots",
	["hidden.unknown"] = "A secret spot",
	-- Living world
	["world.capsule"] = "Golden capsule {found}/{total}! {count}x {name}",
	["resident.talk"] = "Talk",
	["resident.ready"] = "You did it! Come here, I have something for you!",
	["resident.progress"] = "{text}: {progress} / {goal}",
	["resident.reward"] = "Thank you! +{amount} Stardust and {count}x {treat}",
	["resident.found"] = "Found it! Bring it back to {name}.",
	["resident.accept"] = "I'll help!",
	["resident.later"] = "Maybe later",
	["resident.handIn"] = "Here you go!",
	["resident.bye"] = "Bye!",
	["resident.back"] = "Done! Back to {name}",
	["sighting.named"] = "{name} spotted!",
	["sighting.short"] = "{rarity} alien!",
	["meteor.short"] = "Star shower soon!",
	["meteor.title"] = "A star shower is coming!",
	["meteor.falling"] = "Stars are falling!",
	["capsule.title"] = "Golden capsule!",
	["capsule.all"] = "All capsules found!",
	["capsule.count"] = "{found} / {total} today",
	["hud.capsules"] = "{found} / {total} capsules today",
	["error.closed"] = "This place isn't open yet.",
	["error.claimed"] = "You already got this one!",
	["error.loading"] = "Still loading. One moment!",
}

local Strings = {}

Strings.texts = table.freeze(texts)

-- Unknown keys return the key itself, so a missing text is visible but harmless.
function Strings.get(key: string, values: { [string]: string | number }?): string
	local text = texts[key]
	if text == nil then
		return key
	end
	if values == nil then
		return text
	end
	local given: { [string]: string | number } = values
	local filled = string.gsub(text, "{(%w+)}", function(name: string): string
		local value = given[name]
		if value == nil then
			return "{" .. name .. "}"
		end
		return tostring(value)
	end)
	return filled
end

return table.freeze(Strings)
