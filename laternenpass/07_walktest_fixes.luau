-- PASS 6: fixes from the walk test
local K=require(game.ServerStorage.LP_Kit:Clone()) local C,P=K.C,K.part
local root=workspace.Laternenpass local lay,pri,med,det=root["01_Layout"],root["02_Primary"],root["03_Medium"],root["04_Detail"]
local V,CF=Vector3.new,CFrame.new
-- fences by the stream hung over the bank
for _,f in med:GetChildren() do if f.Name=="Fence" then f:Destroy() end end
-- keep the spawn view open
local gone=0 for _,m in det:GetChildren() do if m.Name:match("^Pine") then local p=m.WorldPivot.Position if p.Z>108 and p.Z<186 and math.abs(p.X-18)<25 and p.Y<12 then m:Destroy() gone+=1 end end end
for _,a in {{50,150,2.7},{44,170,2.4},{-10,172,2.4}} do local rp=RaycastParams.new() rp.FilterType=Enum.RaycastFilterType.Include rp.FilterDescendantsInstances={workspace.Terrain}
 local r=workspace:Raycast(V(a[1],110,a[2]),V(0,-160,0),rp) if r and r.Normal.Y>0.8 then K.clone("Pine"..(a[1]%3+1),det,CF(a[1],r.Position.Y-0.3,a[2])*CFrame.Angles(0,a[1],0),a[3]) end end
-- sign clear of the lamp post
med.Wegweiser:PivotTo(CFrame.lookAt(V(6.5,2,130),V(16,2,150)))
-- round, smaller spawn stone
lay.Spawn.Size=V(9,0.6,9) lay.Spawn.Transparency=1 lay.SpawnRim:Destroy()
K.cyl(lay,14,0.5,lay.Spawn.CFrame*CF(0,-0.35,0),C.stoneD,{name="SpawnRim"}) K.cyl(lay,12.6,0.5,lay.Spawn.CFrame*CF(0,-0.22,0),Color3.fromRGB(176,168,160),{name="SpawnStone"})
P(lay,V(5,0.5,1.4),lay.Spawn.CFrame*CF(0,0.06,0)*CFrame.Angles(0,math.rad(45),0),C.gold,{decor=true,name="SpawnStar",noShadow=true}) P(lay,V(1.4,0.5,5),lay.Spawn.CFrame*CF(0,0.07,0)*CFrame.Angles(0,math.rad(45),0),C.gold,{decor=true,name="SpawnStar",noShadow=true})
-- step up to the tower door
P(pri.Laternenturm,V(9,0.9,3),CF(0,10.35,-80.2),C.stone,{name="DoorStep"})
-- invisible map border so nobody can fall off
local b=Instance.new("Folder") b.Name="Border" b.Parent=lay
for _,w in {{V(2,200,416),V(-137,60,24)},{V(2,200,416),V(137,60,24)},{V(276,200,2),V(0,60,-181)},{V(276,200,2),V(0,60,229)}} do local p=P(b,w[1],CF(w[2]),C.stone,{t=1,name="Wall"}) p.CastShadow=false p.CanQuery=false end
for _,n in {"LF_Ground"} do for _,p in lay:GetChildren() do if p:IsA("BasePart") then game:GetService("CollectionService"):AddTag(p,n) end end end
local n,parts,tri=0,0,0 for _,d in root:GetDescendants() do n+=1 if d:IsA("BasePart") then parts+=1 end end
game.Lighting.GlobalShadows=true
return {gone=gone,n=n,parts=parts}
