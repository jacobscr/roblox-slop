-- Studio half of the sync. tools/sync.py replaces PAYLOAD with JSON and runs this in Edit mode.
-- Payload: { placeId, prune = { roots to scan for orphans }, files = { { path = {..}, class, source } } }
-- Creates or updates scripts, never deletes. Scripts without a file in the repo are reported as orphans.

local HttpService = game:GetService("HttpService")
local ScriptEditorService = game:GetService("ScriptEditorService")

local payload = HttpService:JSONDecode([==========[PAYLOAD]==========])
assert(game.PlaceId == payload.placeId, "sync: wrong place " .. game.PlaceId)

local created, updated, same, replaced = 0, 0, 0, {}
local known = {}

local function container(parent, name)
	local child = parent:FindFirstChild(name)
	if not child then
		child = Instance.new("Folder")
		child.Name = name
		child.Parent = parent
	end
	return child
end

local function resolve(path, last)
	local node = game:GetService(path[1])
	for i = 2, last do
		-- StarterPlayerScripts and other built-in containers already exist and are found by name.
		node = container(node, path[i])
	end
	return node
end

for index, file in payload.files do
	local path = file.path
	local parent = resolve(path, #path - 1)
	local name = path[#path]
	local item = parent:FindFirstChild(name)
	if item and item.ClassName ~= file.class then
		-- A folder that becomes an init module (or the other way round) keeps its children.
		local new = Instance.new(file.class)
		new.Name = name
		for _, child in item:GetChildren() do
			child.Parent = new
		end
		item.Name = name .. "_old"
		item.Parent = nil
		table.insert(replaced, table.concat(path, "."))
		new.Parent = parent
		item = new
	end
	if not item then
		item = Instance.new(file.class)
		item.Name = name
		item.Source = file.source
		item.Parent = parent
		created += 1
	elseif item.Source ~= file.source then
		ScriptEditorService:UpdateSourceAsync(item, function()
			return file.source
		end)
		updated += 1
	else
		same += 1
	end
	assert(item.Source == file.source, "sync: source differs after writing " .. item:GetFullName())
	known[item] = true
	if index % 20 == 0 then
		task.wait()
	end
end

local orphans = {}
for _, root in payload.prune do
	local node = game:GetService(root[1])
	for i = 2, #root do
		node = node and node:FindFirstChild(root[i])
	end
	if node then
		for _, item in node:GetDescendants() do
			if item:IsA("LuaSourceContainer") and not known[item] then
				table.insert(orphans, item:GetFullName())
			end
		end
	end
end

return HttpService:JSONEncode({
	created = created,
	updated = updated,
	same = same,
	replaced = replaced,
	orphans = orphans,
})
