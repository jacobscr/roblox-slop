-- PASS 7: spawn stone inlay as a ring
local lay=workspace.Laternenpass["01_Layout"] local K=require(game.ServerStorage.LP_Kit:Clone())
for _,p in lay:GetChildren() do if p.Name=="SpawnStar" then p:Destroy() end end
local cf=lay.Spawn.CFrame
K.cyl(lay,7,0.5,cf*CFrame.new(0,-0.19,0),K.C.gold,{name="SpawnRing"}) K.cyl(lay,6,0.5,cf*CFrame.new(0,-0.16,0),Color3.fromRGB(176,168,160),{name="SpawnInner"})
return 1
