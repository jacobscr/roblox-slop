--!strict
-- Which piece of music comes next, and how long it stays quiet before. Pure; MusicController plays it.

local Sounds = require(script.Parent.Parent.Config.Sounds)

local Playlist = {}

Playlist.FIRST = NumberRange.new(20, 45) -- seconds of silence after joining
Playlist.PAUSE = NumberRange.new(80, 200) -- between two pieces

export type Playlist = {
	random: Random,
	silence: number, -- seconds left
	track: Sounds.Track?, -- plays right now
	last: number?, -- id, not twice in a row
	leaving: boolean, -- the piece does not belong here any more, fade it out
}

function Playlist.new(random: Random): Playlist
	return { random = random, silence = random:NextNumber(Playlist.FIRST.Min, Playlist.FIRST.Max), track = nil, last = nil, leaving = false }
end

local function belongs(track: Sounds.Track, place: string?): boolean
	return place ~= nil and table.find(track.places, place) ~= nil
end

-- All pieces for this place and time; at least one piece per place has to be without `when` or there is one for both.
function Playlist.choices(place: string?, night: boolean): { Sounds.Track }
	local found: { Sounds.Track } = {}
	for _, track: Sounds.Track in Sounds.music :: any do
		if belongs(track, place) and (track.when == nil or (track.when == "night") == night) then
			table.insert(found, track)
		end
	end
	return found
end

-- isPlaying: of the player, for the piece that was returned last. Returns a piece when it has to start now.
-- A piece ends by itself at nightfall, but stops when the player leaves the place.
function Playlist.step(self: Playlist, deltaTime: number, place: string?, night: boolean, isPlaying: boolean): Sounds.Track?
	local current = self.track
	if current then
		if isPlaying then
			if place ~= nil then
				self.leaving = not belongs(current, place)
			end
			return nil
		end
		self.track, self.leaving = nil, false
		self.silence = self.random:NextNumber(Playlist.PAUSE.Min, Playlist.PAUSE.Max)
	end
	self.silence -= deltaTime
	if self.silence > 0 then
		return nil
	end
	local found = Playlist.choices(place, night)
	if #found > 1 then
		for index, track in found do
			if track.id == self.last then
				table.remove(found, index)
				break
			end
		end
	end
	if #found == 0 then
		return nil
	end
	local track = found[self.random:NextInteger(1, #found)]
	self.track, self.last = track, track.id
	return track
end

return Playlist
