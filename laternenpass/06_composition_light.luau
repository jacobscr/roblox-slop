-- PASS 5: composition and light corrections
local root=workspace.Laternenpass local T=workspace.Terrain
local det,med,lay=root["04_Detail"],root["03_Medium"],root["01_Layout"]
local rp=RaycastParams.new() rp.FilterType=Enum.RaycastFilterType.Include rp.FilterDescendantsInstances={T}
local function gy(x,z) local r=workspace:Raycast(Vector3.new(x,110,z),Vector3.new(0,-160,0),rp) return r and r.Position.Y end
local rm,sunk=0,0
local rock=Color3.fromRGB(122,122,140)
for _,m in det:GetChildren() do
 local p=m:IsA("Model") and m.WorldPivot.Position
 if p and m.Name:match("^Pine") then
  if math.abs(p.X)<44 and p.Z<30 and p.Z>-56 then m:Destroy() rm+=1 end
 elseif p and m.Name:match("^Boulder") then
  m.Rock.Color=rock
  -- rest on the lowest ground under the footprint; drop the ones that hang on a cliff
  local lo,hi=1e9,-1e9 local r=m:GetScale()*2
  for a=0,7 do local y=gy(p.X+math.cos(a*0.785)*r,p.Z+math.sin(a*0.785)*r) or 0 lo=math.min(lo,y) hi=math.max(hi,y) end
  if hi-lo>3.2*m:GetScale() then m:Destroy() rm+=1 elseif lo<p.Y-0.1 then m:PivotTo(m.WorldPivot+Vector3.new(0,lo-p.Y,0)) sunk+=1 end
 end end
for _,d in med.Lager:GetDescendants() do if d.Name=="Rock" then d.Color=rock elseif d.Name=="Moss" then d:Destroy() end end
for _,d in med:GetDescendants() do if d:IsA("PointLight") then d.Brightness=0.6 d.Color=Color3.fromRGB(255,188,120) end end
lay.Spawn.Color=Color3.fromRGB(176,168,160) lay.SpawnRim.Color=Color3.fromRGB(120,116,118)
local L=game.Lighting L.Ambient=Color3.fromRGB(108,100,116) L.OutdoorAmbient=Color3.fromRGB(154,146,164) L.ColorShift_Bottom=Color3.fromRGB(50,44,70)
local c=T:FindFirstChildOfClass("Clouds") or Instance.new("Clouds") c.Cover=0.56 c.Density=0.35 c.Color=Color3.fromRGB(255,196,176) c.Parent=T
-- audit: floating / buried ground props, budget
local A={float={},steep={}}
local inc=RaycastParams.new() inc.FilterType=Enum.RaycastFilterType.Exclude
for _,f in {med,det} do for _,m in f:GetChildren() do if m:IsA("Model") and not m:GetAttribute("LF_AllowFloat") then
 local cf,s=m:GetBoundingBox() local b=1e9 for _,p in m:GetDescendants() do if p:IsA("BasePart") then local h=p.Size/2 local c=p.CFrame
  local ey=math.abs(c.RightVector.Y)*h.X+math.abs(c.UpVector.Y)*h.Y+math.abs(c.LookVector.Y)*h.Z b=math.min(b,c.Y-ey) end end
 inc.FilterDescendantsInstances={m} local r=workspace:Raycast(Vector3.new(cf.X,b+1.5,cf.Z),Vector3.new(0,-60,0),inc)
 local gap=r and b-r.Position.Y if not gap or gap>0.25 then table.insert(A.float,m.Name.." "..tostring(gap).." @"..math.floor(cf.X)..","..math.floor(cf.Z)) end end end end
local n,parts,un,coll=0,0,0,0 for _,d in root:GetDescendants() do n+=1 if d:IsA("BasePart") then parts+=1 if not d.Anchored then un+=1 end end end
A.n=n A.parts=parts A.unanchored=un A.rm=rm A.sunk=sunk return A
