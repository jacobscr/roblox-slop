-- PASS 1+2: layout surfaces and primary forms
local K=require(game.ServerStorage.LP_Kit:Clone())
local C,P=K.C,K.part
local V,CF,A,rad=Vector3.new,CFrame.new,CFrame.Angles,math.rad
local rng=Random.new(2026)
local T=workspace.Terrain
T:ReplaceMaterial(Region3.new(V(-140,-20,172),V(140,84,232)),4,Enum.Material.Ground,Enum.Material.LeafyGrass)
local old=workspace:FindFirstChild("Laternenpass") if old then old:Destroy() end
local root=Instance.new("Folder") root.Name="Laternenpass" root.Parent=workspace
local function F(n) local f=Instance.new("Folder") f.Name=n f.Parent=root return f end
local lay,pri,med,det=F("01_Layout"),F("02_Primary"),F("03_Medium"),F("04_Detail")
local function pathX(z) local x=math.clamp((z-62)/78,0,1) return 18*x*x*(3-2*x) end
-- spawn, facing the gate and tower
local sp=Instance.new("SpawnLocation") sp.Name="Spawn" sp.Anchored=true sp.Size=V(14,0.6,14) sp.Color=C.stone sp.Material=Enum.Material.SmoothPlastic
sp.CFrame=CFrame.lookAt(V(18,0.2,152),V(4,0.2,50)) sp.Duration=0 sp.Neutral=true sp.Parent=lay
for _,d in sp:GetChildren() do if d:IsA("Decal") then d:Destroy() end end
P(lay,V(15.2,0.4,15.2),sp.CFrame*CF(0,-0.1,0),C.stoneD,{name="SpawnRim"})
-- bridge over the stream (z~96), aligned to the path
do local z=99 local x=pathX(z)
 local m=K.model("Bridge",pri,CF(x,0,z))
 local yaw=math.atan2(pathX(z+16)-pathX(z-16),32)
 local b=CF(x,0,z)*A(0,yaw,0)
 local n=15
 for i=0,n-1 do local t=(i+0.5)/n*2-1 local y=1.5*(1-t*t)
  P(m,V(14,0.6,2.2),b*CF(0,y+0.1,t*15.5)*A(math.atan(2*1.5*t/15.5),0,0),K.tint(i%2==0 and C.wood or C.woodL,rng,0.06),{name="Plank"}) end
 for _,s in {-1,1} do
  for i=0,4 do local t=i/4*2-1 local y=1.5*(1-t*t)
   P(m,V(0.9,4.2,0.9),b*CF(s*7.2,y+1.6,t*14.6),C.beam,{name="RailPost"})
   P(m,V(0.6,0.6,0.6),b*CF(s*7.2,y+3.95,t*14.6),C.gold,{decor=true})
   if i<4 then local t2=(i+1)/4*2-1 local y2=1.5*(1-t2*t2)
    local a0,b0=(b*CF(s*7.2,y+3.1,t*14.6)).Position,(b*CF(s*7.2,y2+3.1,t2*14.6)).Position
    P(m,V(0.5,0.5,(a0-b0).Magnitude),CFrame.lookAt((a0+b0)/2,b0),C.timber,{name="Rail"})
    P(m,V(0.4,0.4,(a0-b0).Magnitude),CFrame.lookAt((a0+b0)/2,b0)*CF(0,-1.4,0),C.timber,{name="Rail"}) end end
  P(m,V(1.4,7,1.4),b*CF(s*5,-3,0),C.woodD,{name="Pier"}) end
end
-- gate at z=50: twin stone towers and an arch
do local g=K.model("Gate",pri,CF(0,0,50))
 K.arch(g,CF(0,0,50),18,24,5,10,15,rng)
 for _,s in {-1,1} do
  local tx=s*14
  for f=0,3 do K.stoneWall(g,CF(tx,0,50)*A(0,rad(f*90),0)*CF(0,0,-4.1),9.6,20,1.6,rng,{noCap=true,name="TowerFace"}) end
  P(g,V(7.6,20,7.6),CF(tx,10,50),C.mortar,{name="TowerCore"})
  P(g,V(11.4,1.2,11.4),CF(tx,20.6,50),C.stoneL,{name="Cornice"})
  for f=0,3 do for i=-1,1 do P(g,V(2.2,2,1.3),CF(tx,22.2,50)*A(0,rad(f*90),0)*CF(i*4.4,0,-5),i==0 and C.stone or C.stoneL,{name="Merlon"}) end end
  K.stoneWall(g,CF(s*24.5,0,51),12,13,3,rng,{name="WingWall",both=true})
  K.banner(g,CF(s*14,3.4,55.3)*A(0,rad(180),0),1.7).Name="GateBanner"
 end end
-- plaza
do local c=CF(0,0,-8)
 K.cyl(lay,66,0.5,c*CF(0,-0.2,0),C.stoneD,{name="PlazaRim"})
 K.cyl(lay,63,0.5,c*CF(0,-0.14,0),Color3.fromRGB(160,154,150),{name="Plaza"})
 K.cyl(lay,30,0.5,c*CF(0,-0.09,0),C.stoneD,{name="RingDark"})
 K.cyl(lay,28,0.5,c*CF(0,-0.05,0),Color3.fromRGB(182,176,168),{name="RingInner"})
 for i=0,7 do P(lay,V(1.6,0.5,i%2==0 and 11 or 6.5),c*A(0,rad(i*45),0)*CF(0,0.21,i%2==0 and -6.5 or -5),C.gold,{name="Star",decor=true,noShadow=true}) end
 for ring=1,2 do local r=ring==1 and 19 or 27 local n=ring==1 and 14 or 20
  for i=0,n-1 do if rng:NextNumber()<0.72 then local a=(i+rng:NextNumber(-.15,.15))/n*2*math.pi
   P(lay,V(rng:NextNumber(3.4,5.4),0.5,rng:NextNumber(3.2,4.6)),c*A(0,a,0)*CF(0,0.18,-r),K.tint(rng:NextNumber()<0.5 and Color3.fromRGB(148,144,146) or Color3.fromRGB(176,168,160),rng,0.05),{name="Flagstone",noShadow=true,decor=true}) end end end
end
-- terrace retaining wall (8 high at z=-56) and grand stairs
do for _,s in {-1,1} do for i=0,4 do K.stoneWall(pri,CF(s*(14.5+4.5+i*9),-0.3,-55.4)*A(0,rad(180),0),9,9.8,3,rng,{name="Retaining"}) end end
 local m=K.model("GrandStairs",pri,CF(0,0,-48),"Models/Kits/Modular/Stairs_11.glb")
 for i=1,8 do local z=-40-i*2
  P(m,V(24,i,2.05),CF(0,i/2,z),C.stoneD,{name="StepCore"})
  local x=-12 while x<11.9 do local w=rng:NextNumber(3,5) if 12-x-w<2 then w=12-x end
   P(m,V(w-0.08,0.3,2.3),CF(x+w/2,i-0.12,z+0.1),K.tint(rng:NextNumber()<0.5 and C.stone or C.stoneL,rng,0.04),{name="Tread",decor=true,noShadow=true}) x+=w end end
 for _,s in {-1,1} do
  P(m,V(2.6,8,16),CF(s*13.3,4,-49),C.stone,{class="WedgePart",name="Cheek"}).CFrame=CF(s*13.3,4+1.4,-49)*A(0,rad(180),0)
  P(m,V(2.6,1.6,16.4),CF(s*13.3,0.7,-49),C.stoneD,{name="CheekFoot"})
  P(m,V(3.6,4,3.6),CF(s*13.3,2,-39.6),C.stoneD,{name="Newel"}) P(m,V(4.2,0.6,4.2),CF(s*13.3,4.3,-39.6),C.stoneL,{name="NewelCap"})
 end end
-- hero: the lantern tower on the terrace
do local b=CF(0,8,-95) local m=K.model("Laternenturm",pri,b) m:SetAttribute("Hero",true)
 P(m,V(27,1.6,27),b*CF(0,0.6,0),C.stoneD,{name="Plinth"}) P(m,V(23.5,1.2,23.5),b*CF(0,1.8,0),C.stone,{name="Plinth2"})
 local y=2.2
 -- stone storey
 for f=0,3 do local fc=b*CF(0,y,0)*A(0,rad(f*90),0) if f~=2 then K.stoneWall(m,fc*CF(0,0,-8.2),17,20,1.8,rng,{noCap=true,name="TowerStone"}) end end
 -- entrance side (+Z, towards the stairs)
 local e=b*CF(0,y,0)*A(0,rad(180),0)
 for _,s in {-1,1} do K.stoneWall(m,e*CF(s*6,0,-8.2),5,20,1.8,rng,{noCap=true,name="TowerStone"}) end
 K.stoneWall(m,e*CF(0,12,-8.2),7,8,1.8,rng,{noCap=true,name="TowerStone"})
 K.arch(m,e*CF(0,0,-8.6),8.4,13,2,5,9.4,rng)
 P(m,V(4.9,9.3,0.6),e*CF(0,4.65,-7.6),C.woodD,{name="Door"})
 for i=-1,1 do P(m,V(1.5,9,0.2),e*CF(i*1.6,4.5,-7.95),i==0 and C.wood or C.timber,{decor=true}) end
 P(m,V(14.6,20,14.6),b*CF(0,y+10,0),C.mortar,{name="Core"})
 for _,x in {-1,1} do for _,z in {-1,1} do
  P(m,V(2.8,20.4,2.8),b*CF(x*8.3,y+10.2,z*8.3),C.stoneD,{name="Buttress"}) P(m,V(3.4,0.9,3.4),b*CF(x*8.3,y+20.6,z*8.3),C.stoneL,{name="ButtressCap"}) end end
 y+=20 P(m,V(19.4,1.1,19.4),b*CF(0,y+0.5,0),C.stoneL,{name="Band"}) y+=1.1
 -- timber storey, slightly jettied
 local w,h=18,13
 P(m,V(w,h,w),b*CF(0,y+h/2,0),C.plaster,{name="Plaster"})
 for f=0,3 do local fc=b*CF(0,y,0)*A(0,rad(f*90),0)*CF(0,0,-w/2)
  local function bm(s,c,col) P(m,s,fc*c,col,{decor=true,noShadow=true,name="Beam"}) end
  bm(V(w+1,1,0.8),CF(0,0.5,-0.2),C.beam) bm(V(w+1,1,0.8),CF(0,h-0.5,-0.2),C.beam)
  for _,x in {-8.6,-4.3,4.3,8.6} do bm(V(0.9,h,0.6),CF(x,h/2,-0.15),C.timber) end
  for _,s in {-1,1} do bm(V(0.6,9.6,0.4),CF(s*6.45,h/2,-0.1)*A(0,0,rad(s*20)),C.wood) end
  P(m,V(4.4,6.4,0.3),fc*CF(0,6.4,-0.1),C.glow,{decor=true,mat=Enum.Material.Neon,name="WindowGlow"})
  bm(V(5.6,0.6,0.9),CF(0,3,-0.3),C.beam) bm(V(5.6,0.6,0.9),CF(0,9.8,-0.3),C.beam) bm(V(0.6,7,0.8),CF(-2.4,6.4,-0.25),C.beam) bm(V(0.6,7,0.8),CF(2.4,6.4,-0.25),C.beam)
  bm(V(0.3,6.4,0.6),CF(0,6.4,-0.2),C.beam) bm(V(4.4,0.3,0.6),CF(0,6.8,-0.2),C.beam)
  for _,x in {-6.5,0,6.5} do bm(V(0.8,0.8,3.4),CF(x,h+0.2,-1.2),C.beam) end end
 y+=h
 -- gallery
 P(m,V(24,0.9,24),b*CF(0,y+0.9,0),C.timber,{name="Gallery"}) P(m,V(24.8,0.5,24.8),b*CF(0,y+0.5,0),C.beam,{name="GalleryRim"})
 for f=0,3 do local fc=b*CF(0,y+1.3,0)*A(0,rad(f*90),0)*CF(0,0,-11.5)
  for i=-2,2 do P(m,V(0.6,3.2,0.6),fc*CF(i*5.6,1.6,0),C.beam,{decor=true}) end
  P(m,V(23.6,0.5,0.7),fc*CF(0,3.2,0),C.timber,{decor=true}) P(m,V(23.4,0.35,0.4),fc*CF(0,1.7,0),C.wood,{decor=true}) end
 y+=1.35
 K.lantern(m,b*CF(0,y,0),12,true,{range=110,b=2.2,shadow=false}).Name="Leuchtfeuer"
 m.ModelStreamingMode=Enum.ModelStreamingMode.Persistent
end
-- houses facing the plaza; gables and ridges alternate for a stepped skyline
local function face(x,z) return CFrame.lookAt(V(x,0,z),V(0,0,-8)) end
K.house(pri,face(-45,14),18,16,rng,{name="Haus_Gasthof",gableFront=true,front={door=0,win={-5.6,5.6}},left={win={-3,3}},right={win={0},brace={-5.5,5.5}},back={brace={-4,4}},chimney=V(-6,0,4)})
K.house(pri,face(45,12),20,15,rng,{name="Haus_Laternenmacher",front={door=-5,win={1.5,6.5}},left={brace={0}},right={win={0}},back={brace={-6,6}},chimney=V(6.5,0,2),roof=Color3.fromRGB(96,62,72)})
K.house(pri,face(-47,-30),16,14,rng,{name="Haus_Speicher",front={door=4,win={-3.5}},left={win={0}},right={brace={-3,3}},back={brace={0}},roof=Color3.fromRGB(96,62,72)})
K.house(pri,face(47,-32),16,16,rng,{name="Haus_Wache",gableFront=true,front={door=-3.5,win={4}},left={win={-3}},right={win={3}},back={brace={0}},chimney=V(5,0,3)})
local L=game.Lighting L.ClockTime=17.35 L.Brightness=2.2 L.Ambient=Color3.fromRGB(96,84,110) L.OutdoorAmbient=Color3.fromRGB(138,124,156) L.ExposureCompensation=0.25
return #root:GetDescendants()
