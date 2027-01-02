-- python tools/sync.py --run tools/redo_signs.luau   after world/ was pushed: writes every sign and every mark over a catch spot
-- of Bubble Meadow again with the present Kit.sign and Kit.marks. Boards, models and ground stay as they are.
local copy = game.ServerStorage.StarPalsWorld:Clone()
copy.Name, copy.Parent = "StarPalsWorldRun", game.ServerStorage
local good, answer = xpcall(function()
	local Kit, Village = require(copy.Kit), require(copy.MeadowVillage)
	local icons = {}
	for _, post in Village.POSTS do
		for _, goal in post.goals do
			icons[goal.name] = goal.icon
		end
	end
	local out, signs, marks = {}, 0, 0
	for _, gui in workspace.World.pompom_meadow:GetDescendants() do
		if gui:IsA("SurfaceGui") and (gui.Name == "SignGui" or gui.Name == "OddsGui") then
			local plate, old = gui.Parent, gui:FindFirstChildWhichIsA("TextLabel", true)
			local text = if gui.Name == "OddsGui" then "ALIENS" else old.Text
			local how = nil
			if string.find(plate.Name, "^Plate_") then
				how = { icon = icons[text], size = 0.62, room = 0.94 }
				if how.icon == nil then table.insert(out, "no icon: " .. text) end
			elseif string.find(plate.Name, "^Page") then
				how = { size = 0.95 }
			elseif gui.Name == "OddsGui" then
				how = { room = 0.8 }
			end
			local far, influence, face, color = gui.MaxDistance, gui.LightInfluence, gui.Face, old.TextColor3
			local name = gui.Name
			gui:Destroy()
			local new = Kit.sign(plate, name, old.Name, text, color, how)
			new.MaxDistance, new.LightInfluence, new.Face = far, influence, face
			signs += 1
			local label = new:FindFirstChildWhichIsA("TextLabel", true)
			table.insert(out, string.format("%s: %s high %.2f of %.2f studs, %.2f of %.2f wide", plate.Name, string.gsub(text, "\n", "/"), label.TextSize / 40, plate.Size.Y, label.Size.X.Offset / 40, plate.Size.X))
		elseif gui:IsA("BillboardGui") and gui.Name == "NameTag" then
			Kit.marks(gui.Parent, gui:FindFirstChildWhichIsA("TextLabel", true).Text)
			marks += 1
		end
	end
	return signs .. " signs, " .. marks .. " marks\n" .. table.concat(out, "\n")
end, debug.traceback)
copy:Destroy()
return tostring(good) .. " " .. tostring(answer)
