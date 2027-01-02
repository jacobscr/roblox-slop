--!strict
-- Which places can be travelled to. A site with `open = false` in Config/Sites is shown on the star map with "Opens soon",
-- but neither the star map nor a gate in space leads there. Server and client both ask here; the server decides.
-- For playtests of a closed place: Workspace attribute SP_AllSitesOpen = true, set by the server. Only works in Studio.

local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Sites = require(script.Parent.Parent.Config.Sites)

local OVERRIDE = "SP_AllSitesOpen"

local SiteAccess = {}

function SiteAccess.isOpen(siteId: string): boolean
	local site = Sites.byId[siteId]
	if site == nil then
		return false
	end
	return site.open ~= false or (RunService:IsStudio() and Workspace:GetAttribute(OVERRIDE) == true)
end

return table.freeze(SiteAccess)
