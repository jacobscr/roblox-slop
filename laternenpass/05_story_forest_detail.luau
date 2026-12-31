-- PASS 3+4: story groups, lamps, forest, detail
local K=require(game.ServerStorage.LP_Kit:Clone())
K.C.glow=Color3.fromRGB(255,122,34)
local C,P=K.C,K.part
local V,CF,A,rad=Vector3.new,CFrame.new,CFrame.Angles,math.rad
local rng=Random.new(77)
local T=workspace.Terrain local M=Enum.Material
local root=workspace.Laternenpass
local med,det=root["03_Medium"],root["04_Detail"]
med:ClearAllChildren() det:ClearAllChildren()
-- plaza and gate floor: no grass blades through the paving
do local reg=Region3.new(V(-40,-4,-52),V(40,8,28)) local mt,oc=T:ReadVoxels(reg,4)
 for i=1,#mt do for j=1,#mt[1] do for k=1,#mt[1][1] do if mt[i][j][k]==M.Grass or mt[i][j][k]==M.Ground then
  local x,z=-40+(i-.5)*4,-52+(k-.5)*4 if (x*x+(z+8)^2)<37*37 then mt[i][j][k]=M.Ground end end end end end
 T:WriteVoxels(reg,4,mt,oc) end
local rp=RaycastParams.new() rp.FilterType=Enum.RaycastFilterType.Include rp.FilterDescendantsInstances={T,root["01_Layout"]}
local function ground(x,z) local r=workspace:Raycast(V(x,110,z),V(0,-160,0),rp) if r then return r.Position.Y,r.Normal,r.Material end end
local function G(x,z,yaw) return CF(x,(ground(x,z)),z)*A(0,rad(yaw or 0),0) end
local function look(x,z,tx,tz) local y=ground(x,z) return CFrame.lookAt(V(x,y,z),V(tx,y,tz)) end
local function pathX(z) local x=math.clamp((z-62)/78,0,1) return 18*x*x*(3-2*x) end
-- lamps: lit ones only along the way to the tower
local pl={range=26,b=1.1}
for _,a in {{136,-1},{118,1},{76,-1},{64,1}} do local x=pathX(a[1])+a[2]*12 K.lampPost(med,look(x,a[1],pathX(a[1]),a[1]),true,pl) end
for _,a in {{-24,18},{24,18},{-24,-34},{24,-34}} do K.lampPost(med,look(a[1],a[2],0,-8),true,pl) end
for _,s in {-1,1} do K.lantern(med,CF(s*13.3,6.6,-39.6),1.5,true,{range=24,b=1})  end
for _,s in {-1,1} do K.lampPost(med,look(s*13,-66,0,-66),true) end
do local m=K.lantern(med,CF(0,12.9,50),1.5,true,{range=28,b=1.2}) m.Name="GateLantern" P(m,V(0.15,1.2,0.15),CF(0,16.7,50),C.ink,{decor=true}) m:SetAttribute("LF_AllowFloat",true) end
-- story 1: abandoned camp by the spawn path (cold fire, one bedroll, unfinished note)
do local m=K.model("Lager",med,G(-12,134)) local c=G(-12,134,20)
 for i=0,7 do local r=K.clone("Boulder"..(i%4+1),m,c*A(0,rad(i*45),0)*CF(0,-0.15,-2)*A(0,i,0),0.24) end
 K.cyl(m,3,0.12,c*CF(0,-0.02,0),C.ink,{decor=true})
 for i=0,2 do P(m,V(0.45,0.45,2.6),c*A(0,rad(i*60),0)*CF(0,0.35,0)*A(rad(10),0,0),Color3.fromRGB(62,50,50),{decor=true}) end
 local b=c*CF(5.5,0,1)*A(0,rad(12),0)
 P(m,V(3,0.4,6.4),b*CF(0,0.2,0),C.tealD) P(m,V(3.1,0.5,3.6),b*CF(0,0.3,1.4),C.teal,{decor=true}) P(m,V(2.4,0.6,1.3),b*CF(0,0.6,-2.4),C.plaster,{decor=true})
 K.crate(m,c*CF(4.6,0,-5)*A(0,rad(8),0),0.9,rng) P(m,V(0.9,0.05,1.1),c*CF(4.6,1.8,-5)*A(0,rad(25),0),C.plaster,{decor=true}) P(m,V(0.08,0.08,0.7),c*CF(5.1,1.84,-4.8)*A(0,rad(60),0),C.ink,{decor=true})
 K.lantern(m,c*CF(1.6,0,-4.2),1,false)
end
do local m,f=K.sign(med,look(7,142,18,152)) m.Name="Wegweiser"
 local sg=Instance.new("SurfaceGui") sg.Face=Enum.NormalId.Front sg.SizingMode=Enum.SurfaceGuiSizingMode.PixelsPerStud sg.PixelsPerStud=60 sg.LightInfluence=0.6 sg.Parent=f
 local t=Instance.new("TextLabel") t.Size=UDim2.fromScale(1,1) t.BackgroundTransparency=1 t.Text="Laternenpass" t.Font=Enum.Font.FredokaOne t.TextScaled=true t.TextColor3=C.woodD t.Parent=sg end
-- story 2: lantern maker's table, one lantern still unfinished
local h2=root["02_Primary"].Haus_Laternenmacher.WorldPivot
do local c=h2*CF(4.6,0,-11.4) local m=K.model("Werktisch",med,c,"Models/Kits/Furniture/Table_05.glb")
 for i=0,3 do P(m,V(7,0.32,0.8),c*CF(0,2.7,-1.25+i*0.83),i%2==0 and C.wood or C.woodL,{name="Board"}) end
 for _,x in {-1,1} do for _,z in {-1,1} do P(m,V(0.4,2.6,0.4),c*CF(x*3,1.3,z*1.25),C.wood) end P(m,V(0.2,0.6,2.5),c*CF(x*3,2.2,0),C.woodD,{decor=true}) end
 K.lantern(m,c*CF(-2.4,2.86,0.1),1,true) K.lantern(m,c*CF(-0.6,2.86,0.4),0.85,true)
 K.cyl(m,1.16,0.16,c*CF(1.6,2.86,-0.2),C.ink,{decor=true}) K.cyl(m,1.04,0.12,c*CF(1.6,3.02,-0.2),C.gold,{decor=true}) for i=0,2 do P(m,V(0.11,1.24,0.11),c*CF(1.6,3.7,-0.2)*A(0,rad(i*60),0)*CF(0,0,-0.42),C.ink,{decor=true}) end
 K.cap(m,1.3,0.56,c*CF(2.8,2.86,0.5),C.ink,{decor=true})
 K.crate(med,h2*CF(10.6,0,-9.2)*A(0,rad(4),0),1.1,rng) K.crate(med,h2*CF(10.8,0,-6.6)*A(0,rad(-5),0),0.95,rng) K.crate(med,h2*CF(10.6,2.15,-9)*A(0,rad(14),0),0.8,rng) end
-- story 3: cart abandoned mid-unload at the store house
local h3=root["02_Primary"].Haus_Speicher.WorldPivot
do local c=h3*CF(-7.5,0,-14)*A(0,rad(78),0) local m=K.model("Karren",med,c)
 for i=-1,1 do P(m,V(1.5,0.35,8),c*CF(i*1.55,2.3,0),i==0 and C.woodL or C.wood,{name="Bed"}) end
 for _,s in {-1,1} do P(m,V(0.3,1.2,8),c*CF(s*2.3,2.9,0),C.timber) 
  K.cyl(m,3.8,0.5,c*CF(s*2.6+(s<0 and 0 or 0),1.9,1)*A(0,0,rad(-s*90)),C.woodD,{name="Wheel"}) K.cyl(m,2.8,0.56,c*CF(s*2.6,1.9,1)*A(0,0,rad(-s*90)),C.wood,{decor=true}) K.cyl(m,0.8,0.8,c*CF(s*2.6,1.9,1)*A(0,0,rad(-s*90)),C.gold,{decor=true})
  P(m,V(0.35,0.35,5.4),c*CF(s*1.6,1.25,-6.1)*A(rad(-22),0,0),C.beam,{decor=true}) end
 P(m,V(4.4,1.2,0.3),c*CF(0,2.9,3.9),C.timber) P(m,V(0.5,2.1,0.5),c*CF(0,1.05,-3.4),C.beam)
 K.crate(m,c*CF(-0.9,2.48,2.4),0.95,rng) K.crate(m,c*CF(1.1,2.48,2.3)*A(0,rad(6),0),0.85,rng) K.barrel(m,c*CF(0.2,2.48,-0.4),0.85)
 K.crate(med,h3*CF(-1.6,0,-10.5)*A(0,rad(9),0),1,rng) K.barrel(med,h3*CF(-4.4,0,-9.3),1) K.barrel(med,h3*CF(-6.7,0,-9.1),0.9) end
-- well at the plaza rim, with the one lamp nobody has lit yet and a ladder against it
do local c=G(-27,-18) local m=K.model("Brunnen",med,c)
 for i=0,9 do P(m,V(2.3,2.6,1),c*A(0,rad(i*36),0)*CF(0,1.3,-3.1),K.tint(i%2==0 and C.stone or C.stoneL,rng,0.05),{name="Ring"}) P(m,V(2.5,0.4,1.3),c*A(0,rad(i*36),0)*CF(0,2.8,-3.1),C.stoneD,{name="Rim"}) end
 K.cyl(m,5.2,0.4,c*CF(0,1.5,0),Color3.fromRGB(46,108,122),{name="Water"})
 for _,s in {-1,1} do P(m,V(0.6,7,0.6),c*CF(s*3.2,3.5,0),C.timber) end
 P(m,V(7,0.4,0.4),c*CF(0,5.6,0),C.beam,{decor=true}) K.cyl(m,1.1,1.1,c*CF(0,3.4,0),C.wood,{decor=true,name="Bucket"}) P(m,V(0.12,1.3,0.12),c*CF(0,5,0),C.woodL,{decor=true})
 for _,s in {-1,1} do for i=0,2 do P(m,V(8.4,0.35,1.5),c*CF(0,8-i*0.75,s*(0.5+i*1.05))*A(rad(s*36),0,0),K.tint(C.tealD,rng,0.08),{decor=true,name="Roof"}) end end
 local l=look(-36,-9,-20,-9) K.lampPost(med,l,false).Name="UnlitLamp"
 local ld=K.model("Leiter",med,l*CF(0,0,2.6)) local lc=l*CF(0,0,2.7)*A(rad(-17),0,0)
 for _,s in {-1,1} do P(ld,V(0.3,9,0.3),lc*CF(s*0.8,4.5,0),C.wood,{decor=true}) end for i=1,7 do P(ld,V(1.6,0.2,0.22),lc*CF(0,i*1.15,0),C.woodL,{decor=true}) end end
-- inn front: bench, table, fence garden
local h1=root["02_Primary"].Haus_Gasthof.WorldPivot
do local c=h1*CF(-7.6,0,-12.5) local m=K.model("Gasthoftisch",med,c,"Models/Kits/Furniture/Table_05.glb")
 for i=0,3 do P(m,V(6.4,0.32,0.8),c*CF(0,2.7,-1.25+i*0.83),i%2==0 and C.wood or C.woodL) end for _,x in {-1,1} do P(m,V(0.5,2.6,2.2),c*CF(x*2.4,1.3,0),C.woodD) end
 for _,z in {-1,1} do P(m,V(6,0.3,1.2),c*CF(0,1.6,z*3),C.wood) for _,x in {-1,1} do P(m,V(0.4,1.5,1),c*CF(x*2.3,0.75,z*3),C.woodD) end end
 for i,x in {-1.8,0.4,1.9} do K.cyl(m,0.55,0.8,c*CF(x,2.86,(i-2)*0.5),i==2 and C.teal or C.gold,{decor=true}) end
 K.barrel(med,h1*CF(7.6,0,-10),1.1) K.barrel(med,h1*CF(9.9,0,-9.2),0.95) end
for _,s in {-1,1} do -- fences lead the eye from the bridge to the gate
 for i=0,1 do local z=82-i*8 local x=pathX(z)+s*15 K.fence(med,CFrame.lookAt(V(x,(ground(x,z)),z),V(x+s*10,(ground(x,z)),z))*(s==1 and CF() or A(0,rad(180),0))*(s==1 and A(0,rad(180),0) or CF())*CF(0,0,0),8) end end
-- forest and rocks
local op=OverlapParams.new() op.FilterType=Enum.RaycastFilterType.Include op.FilterDescendantsInstances={root}
local function clear(x,y,z,r) for _,p in workspace:GetPartBoundsInBox(CF(x,y+6,z),V(r*2,11,r*2),op) do return false end return true end
local pts={}
local function far(x,z,r) for _,p in pts do local d=(p[1]-x)^2+(p[2]-z)^2 local q=(r+p[3]) if d<q*q then return false end end return true end
local nt,nb=0,0
local function tree(x,z,s) local y,n=ground(x,z) if not y or n.Y<0.82 or y<1.4 then return end
 if math.abs(x-pathX(z))<13 and z>-60 then return end if x*x+(z+8)^2<40*40 then return end
 local r=2.3*s if not far(x,z,r*0.8) or not clear(x,y,z,r*0.8) then return end
 K.clone("Pine"..rng:NextInteger(1,3),det,CF(x,y-0.3,z)*A(rad(rng:NextNumber(-3,3)),rng:NextNumber(0,6.28),rad(rng:NextNumber(-3,3))),s) pts[#pts+1]={x,z,r*0.8} nt+=1 end
-- framing trees placed by hand
for _,a in {{-12,170,2.6},{40,164,3},{-24,158,3.1},{46,140,2.8},{-34,142,2.9},{-38,118,2.5},{48,116,2.6},{-30,-100,3},{-38,-88,2.6},{-27,-118,2.4},{31,-102,3.1},{38,-88,2.5},{27,-120,2.6},{-62,-8,2.6},{62,-10,2.8},{-64,-46,2.7},{63,-48,2.5},{-32,40,2.3},{33,40,2.5}} do tree(a[1],a[2],a[3]) end
for i=1,520 do local cx,cz=rng:NextNumber(-128,128),rng:NextNumber(-172,215)
 if math.noise(cx/30,cz/30,21)>0.02 then tree(cx,cz,1.5+1.7*rng:NextNumber()^2) end if nt>=95 then break end if i%100==0 then task.wait() end end
local function rock(x,z,s) local y,n=ground(x,z) if not y or n.Y<0.6 then return end if math.abs(x-pathX(z))<11.5 and z>-60 or x*x+(z+8)^2<37*37 or (math.abs(x)<14 and z<-36) then return end
 if not far(x,z,2.6*s) or not clear(x,y,z,2.2*s) then return end
 K.clone("Boulder"..rng:NextInteger(1,4),det,CF(x,y-0.35*s,z)*A(rad(rng:NextNumber(-7,7)),rng:NextNumber(0,6.28),rad(rng:NextNumber(-7,7))),s) pts[#pts+1]={x,z,2.4*s} nb+=1 end
for _,a in {{32,132,1.7},{37,128,0.9},{30,126,0.6},{-26,108,1.5},{-21,111,0.7},{34,84,1.6},{29,86,0.8},{-24,80,1.4},{-20,-70,1.2},{-24,-73,0.6},{22,-72,1},{58,-26,1.5},{-60,34,1.7},{56,34,1.4}} do rock(a[1],a[2],a[3]) end
for i=1,260 do local x,z=rng:NextNumber(-70,70),rng:NextNumber(-134,185) local y,n=ground(x,z) if y and n.Y<0.95 and y<14 then rock(x,z,0.5+1.5*rng:NextNumber()^3) end if nb>=48 then break end end
-- flowers in clumps, on grass only, near nodes and edges
local fl=0
for _,c in {{6,128},{32,146},{-4,150},{-14,120},{30,112},{14,70},{-16,68},{-30,32},{29,30},{-36,-44},{34,-46},{18,-74},{-19,-80},{58,2},{-58,0},{22,-108}} do
 local col=({Color3.fromRGB(236,226,240),Color3.fromRGB(176,142,214),Color3.fromRGB(240,214,222)})[rng:NextInteger(1,3)]
 for i=1,rng:NextInteger(5,9) do local a,r=rng:NextNumber(0,6.28),5*rng:NextNumber()^0.7 local x,z=c[1]+math.cos(a)*r,c[2]+math.sin(a)*r
  local y,n,mt=ground(x,z) if y and (mt==M.Grass or mt==M.LeafyGrass) and clear(x,y,z,0.4) then
   local m=K.model("Blume",det,CF(x,y,z)) local h=rng:NextNumber(0.9,1.6) local b=CF(x,y-0.1,z)*A(rad(rng:NextNumber(-8,8)),a,0)
   P(m,V(0.12,h,0.12),b*CF(0,h/2,0),C.pine,{decor=true}) P(m,V(0.6,0.22,0.6),b*CF(0,h,0)*A(0.2,0,0),col,{decor=true}) P(m,V(0.24,0.3,0.24),b*CF(0,h+0.08,0)*A(0.2,0,0),C.woodL,{decor=true}) fl+=1 end end end
-- motion: chimney smoke and a few fireflies
local function att(pos,name) local p=P(det,V(1,1,1),CF(pos),C.stone,{decor=true,t=1,name=name}) p:SetAttribute("LF_AllowFloat",true) return p end
do local ch=root["02_Primary"].Haus_Gasthof.ChimneyCap local e=Instance.new("ParticleEmitter") e.Texture="rbxasset://textures/particles/smoke_main.dds" e.Rate=5 e.Lifetime=NumberRange.new(5,7) e.Speed=NumberRange.new(2,3) e.Size=NumberSequence.new({NumberSequenceKeypoint.new(0,1.2),NumberSequenceKeypoint.new(1,5)}) e.Transparency=NumberSequence.new({NumberSequenceKeypoint.new(0,0.6),NumberSequenceKeypoint.new(1,1)}) e.Color=ColorSequence.new(Color3.fromRGB(196,186,206)) e.Acceleration=V(0.6,0.2,0) e.LightInfluence=1 e.EmissionDirection=Enum.NormalId.Top e.Parent=ch end
for i,p in {V(-6,5,132),V(26,4,92),V(-26,5,-20)} do local a=att(p,"Fireflies") a.Size=V(16,5,16) local e=Instance.new("ParticleEmitter") e.Texture="rbxasset://textures/particles/sparkles_main.dds" e.Rate=2.5 e.Lifetime=NumberRange.new(3,5) e.Speed=NumberRange.new(0.3,0.9) e.SpreadAngle=Vector2.new(180,180) e.Size=NumberSequence.new({NumberSequenceKeypoint.new(0,0),NumberSequenceKeypoint.new(0.3,0.35),NumberSequenceKeypoint.new(1,0)}) e.Color=ColorSequence.new(Color3.fromRGB(255,214,120)) e.LightEmission=1 e.Parent=a end
local L=game.Lighting L.Atmosphere.Haze=2 L.Atmosphere.Density=0.3 L.Atmosphere.Color=Color3.fromRGB(255,186,150) L.Atmosphere.Glare=0.5
return {trees=nt,rocks=nb,flowers=fl,total=#root:GetDescendants()}
