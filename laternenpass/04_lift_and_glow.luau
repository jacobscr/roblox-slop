-- PASS 2b: terrain surface sits at y=2, lift the build onto it; fix hero top, glow and light
local root=workspace.Laternenpass
for _,d in root:GetDescendants() do if d:IsA("BasePart") then d.CFrame=d.CFrame+Vector3.new(0,2,0) end end
for _,d in root:GetDescendants() do if d:IsA("Model") then d.WorldPivot=d.WorldPivot+Vector3.new(0,2,0) end end
local glow=Color3.fromRGB(255,122,34)
for _,d in root:GetDescendants() do if d:IsA("BasePart") and d.Material==Enum.Material.Neon then d.Color=glow end end
local lt=root["02_Primary"].Laternenturm.Leuchtfeuer
local top=lt.WorldPivot
for _,p in lt:GetChildren() do if p:IsA("BasePart") and p.Color==Color3.fromRGB(232,174,56) and p.Position.Y>top.Y+24 then p:Destroy() end end
local K=require(game.ServerStorage.LP_Kit:Clone())
K.part(lt,Vector3.new(3.4,3.4,3.4),top*CFrame.new(0,26.4,0),K.C.gold,{shape=Enum.PartType.Ball,name="Finial"})
K.cyl(lt,0.7,4.5,top*CFrame.new(0,27.5,0),K.C.gold,{name="Spike"})
for _,d in lt:GetDescendants() do if d:IsA("PointLight") then d.Brightness=1.1 d.Range=90 d.Color=Color3.fromRGB(255,190,120) end end
local T=workspace.Terrain local M=Enum.Material
T:SetMaterialColor(M.Grass,Color3.fromRGB(122,158,92)) T:SetMaterialColor(M.LeafyGrass,Color3.fromRGB(94,130,84)) T:SetMaterialColor(M.Ground,Color3.fromRGB(206,176,134))
T.GrassLength=0.12
local L=game.Lighting L.Ambient=Color3.fromRGB(112,100,128) L.OutdoorAmbient=Color3.fromRGB(158,146,178) L.Bloom.Intensity=0.5 L.Bloom.Threshold=1.2 L.Bloom.Size=26
return L.LightingStyle.Name
