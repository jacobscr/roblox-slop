--!strict
local Shared = script.Parent.Parent
local AlienBuilder = require(Shared.AlienBuilder)
local Aliens = require(Shared.Config.Aliens)

local MAX_PARTS = 28 -- "about 25"

return function(t: any)
	for _, alien in Aliens.list do
		local model = AlienBuilder.build(alien.look, {})
		local count = 0
		local clean = true
		for _, item in model:GetDescendants() do
			if item:IsA("BasePart") then
				count += 1
				clean = clean and item.Anchored and not item.CanCollide and not item.CanQuery and not item.CanTouch
			end
			clean = clean and not item:IsA("Humanoid")
		end
		t.ok(count <= MAX_PARTS, `{alien.id} has {count} parts`)
		t.ok(clean, alien.id .. " is anchored and free of collisions")
		t.eq(model:GetPivot(), CFrame.identity, alien.id .. " pivot at the feet")
		local center, size = model:GetBoundingBox()
		local bottom = (center.Position.Y - size.Y / 2) / alien.look.scale
		t.ok(bottom > -0.2 and bottom < 0.3, `{alien.id} stands on the ground ({bottom})`)
		t.ok(size.Y / alien.look.scale < 1.75, alien.id .. " height fits its scale")
		model:Destroy()
	end

	local look = Aliens.byId.glubbin.look
	local giant = AlienBuilder.build(look, { size = "giant", shiny = true, weatherVariant = "bubble_rain" })
	t.near(giant:GetAttribute("Height"), look.scale * 1.8, 1e-6, "giant height")
	t.ok(giant:FindFirstChild("Sparkles", true) ~= nil, "shiny sparkles")
	giant:Destroy()

	local hidden = AlienBuilder.build(look, { silhouette = true, shiny = true })
	local colors: { [string]: boolean } = {}
	local kinds = 0
	for _, item in hidden:GetDescendants() do
		if item:IsA("BasePart") and not colors[item.Color:ToHex()] then
			colors[item.Color:ToHex()] = true
			kinds += 1
		end
		t.ok(not item:IsA("ParticleEmitter") and not item:IsA("Light"), "silhouette has no effects")
	end
	t.eq(kinds, 1, "silhouette has one colour")
	hidden:Destroy()
end
