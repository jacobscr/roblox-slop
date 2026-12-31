--!strict
-- Number, odds and time formatting. Every screen uses these functions.

local Format = {}

local UNITS: { { size: number, suffix: string } } = {
	{ size = 1e12, suffix = "T" },
	{ size = 1e9, suffix = "B" },
	{ size = 1e6, suffix = "M" },
	{ size = 1e3, suffix = "K" },
}

-- "12.0" -> "12", "1.5" -> "1.5"
local function trimZeros(text: string): string
	if string.find(text, ".", 1, true) == nil then
		return text
	end
	local noZeros = string.gsub(text, "0+$", "")
	local noDot = string.gsub(noZeros, "%.$", "")
	return noDot
end

-- 999 -> "999", 1200 -> "1.2K", 999950 -> "999.9K". Rounds down, so it never promises too much.
function Format.compact(value: number): string
	local sign = if value < 0 then "-" else ""
	local amount = math.abs(value)
	for _, unit in UNITS do
		if amount >= unit.size then
			local tenths = math.floor(amount / (unit.size / 10))
			return sign .. trimZeros(string.format("%.1f", tenths / 10)) .. unit.suffix
		end
	end
	return sign .. string.format("%d", math.floor(amount))
end

-- 1234567 -> "1,234,567"
function Format.commas(value: number): string
	local sign = if value < 0 then "-" else ""
	local digits = string.format("%d", math.floor(math.abs(value)))
	local result = ""
	while #digits > 3 do
		result = "," .. string.sub(digits, -3) .. result
		digits = string.sub(digits, 1, -4)
	end
	return sign .. digits .. result
end

-- chance 0..1. 0.004 -> "1 in 250", 0.6 -> "1 in 1.7", 0 -> "-"
function Format.oneIn(chance: number): string
	if chance <= 0 then
		return "-"
	end
	local n = 1 / chance
	if n < 9.95 then
		return "1 in " .. trimZeros(string.format("%.1f", n))
	end
	return "1 in " .. Format.commas(math.floor(n + 0.5))
end

-- chance 0..1. 0.253 -> "25.3%", 0.009 -> "0.9%", 0.00012 -> "0.012%", 0 -> "0%"
function Format.percent(chance: number): string
	local value = chance * 100
	local pattern = "%.1f"
	if value < 0.1 then
		pattern = "%.3f"
	elseif value < 1 then
		pattern = "%.2f"
	end
	return trimZeros(string.format(pattern, value)) .. "%"
end

-- 0.35 -> "+35%"
function Format.luck(luck: number): string
	return string.format("+%d%%", math.floor(luck * 100 + 0.5))
end

-- 75 -> "01:15", 3725 -> "1:02:05". Rounds up, so a countdown shows 00:00 only when it is over.
function Format.time(seconds: number): string
	local total = math.max(0, math.ceil(seconds))
	local hours = math.floor(total / 3600)
	local minutes = math.floor(total / 60) % 60
	local rest = total % 60
	if hours > 0 then
		return string.format("%d:%02d:%02d", hours, minutes, rest)
	end
	return string.format("%02d:%02d", minutes, rest)
end

return table.freeze(Format)
