--!strict
-- Idle motions as pure offsets. Models are moved by their owner (AlienPresenter, CompanionController),
-- so nothing here fights with their own PivotTo. AlienBuilder.animate is for models that stand still.

local GuiService = game:GetService("GuiService")

local Motion = {}

local wanted = false -- the setting of our own menu

function Motion.isReduced(): boolean
	return wanted or GuiService.ReducedMotionEnabled
end

function Motion.setReduced(on: boolean)
	wanted = on
end

-- Offset to apply on the right side of a standing pivot. amount 1 = normal, more = livelier.
function Motion.offset(motion: string, clock: number, amount: number): CFrame
	if amount <= 0 then
		return CFrame.identity
	end
	if motion == "bounce" then
		return CFrame.new(0, math.abs(math.sin(clock * 4)) * 0.35 * amount, 0)
	elseif motion == "float" then
		return CFrame.new(0, (0.35 + math.sin(clock * 1.8) * 0.25) * amount, 0)
	elseif motion == "hover" then
		return CFrame.new(math.sin(clock * 1.1) * 0.12 * amount, (0.5 + math.sin(clock * 2.4) * 0.18) * amount, 0)
	elseif motion == "waddle" then
		return CFrame.new(0, math.abs(math.sin(clock * 5)) * 0.12 * amount, 0)
			* CFrame.Angles(0, 0, math.sin(clock * 5) * 0.12 * amount)
	end
	-- "wobble" and anything unknown
	return CFrame.Angles(math.sin(clock * 2.3) * 0.05 * amount, 0, math.sin(clock * 3.1) * 0.09 * amount)
end

return table.freeze(Motion)
