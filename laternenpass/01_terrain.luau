-- PASS 0+1: terrain, layout, lighting baseline
local kt=workspace:FindFirstChild("KitTest") if kt then kt:Destroy() end
local tp=game.ServerStorage:FindFirstChild("LP_Templates") if tp then tp:Destroy() end
for _,n in {"Baseplate","SpawnLocation"} do local b=workspace:FindFirstChild(n) if b then b:Destroy() end end
local T=workspace.Terrain
T:Clear()
local M=Enum.Material
T:SetMaterialColor(M.Grass,Color3.fromRGB(86,120,72))
T:SetMaterialColor(M.LeafyGrass,Color3.fromRGB(66,98,64))
T:SetMaterialColor(M.Rock,Color3.fromRGB(104,106,122))
T:SetMaterialColor(M.Slate,Color3.fromRGB(84,86,102))
T:SetMaterialColor(M.Ground,Color3.fromRGB(176,146,108))
T:SetMaterialColor(M.Pavement,Color3.fromRGB(160,152,146))
T.WaterColor=Color3.fromRGB(46,108,122) T.WaterTransparency=0.55 T.WaterReflectance=0.25 T.WaterWaveSize=0.08 T.WaterWaveSpeed=8
local function ss(a,b,x) x=math.clamp((x-a)/(b-a),0,1) return x*x*(3-2*x) end
local L={}
function L.pathX(z) return 18*ss(62,140,z) end
function L.streamZ(x) return 96+7*math.sin(x/28) end
-- half width of the valley
local function halfW(z)
 local w=52
 w=w+(24-w)*ss(78,58,z)           -- squeeze into the gate
 w=w+(72-w)*ss(44,22,z)           -- open to the village
 w=w+(46-w)*ss(-48,-70,z)         -- terrace
 return w
end
local function height(x,z)
 local n=math.noise(x/38,z/38,3.1)*9+math.noise(x/14,z/14,8.2)*3.5
 local d=math.abs(x)-halfW(z)-n*0.45
 local dz=math.max(z-188,-138-z)
 d=math.max(d,dz-n*0.45)
 local h=0
 -- terrace (behind the retaining wall at z=-56)
 if z<-57 then h=8 end
 if d>0 then
  local top=34+n*1.6
  if z<-60 then top=30+n*1.5 end
  h=h+top*ss(0,26,d)+math.max(0,d-26)*0.28
 end
 -- gentle ground swell away from the path
 if d<=0 and z>66 then h=h+math.max(0,math.noise(x/30,z/30,5)*3)*ss(12,26,math.abs(x-L.pathX(z))) end
 -- stream bed
 local sd=math.abs(z-L.streamZ(x))
 if sd<15 then h=math.min(h,-7+ss(6,14,sd)*7+ (d>0 and h*ss(7,14,sd) or 0)) end
 return h,d,sd
end
local R=4
local x0,x1,y0,y1,z0,z1=-140,140,-20,84,-184,232
local ny=(y1-y0)/R
for zs=z0,z1-32,32 do
 local reg=Region3.new(Vector3.new(x0,y0,zs),Vector3.new(x1,y1,zs+32))
 local nx,nz=(x1-x0)/R,8
 local mat,occ=table.create(nx),table.create(nx)
 for i=1,nx do mat[i]={} occ[i]={} local x=x0+(i-0.5)*R
  for j=1,ny do mat[i][j]={} occ[i][j]={} end
  for k=1,nz do local z=zs+(k-0.5)*R
   local h,d,sd=height(x,z)
   local hx=height(x+2,z) local hz=height(x,z+2)
   local slope=math.max(math.abs(hx-h),math.abs(hz-h))/2
   local surf=M.Grass
   local wob=math.noise(x/9,z/9,1)*2.2
   if d>-9+wob*1.5 then surf=M.LeafyGrass end
   if slope>0.95 then surf=M.Rock end
   if slope>0.95 and math.noise(x/20,z/20,11)>0.25 then surf=M.Slate end
   local pd=math.abs(x-L.pathX(z))
   if z>-56 and pd<9.5+wob*0.7 and slope<0.95 then surf=M.Ground end
   if z<=-56 and z>-80 and math.abs(x)<9.5+wob*0.7 then surf=M.Ground end
   if sd<13 and h<-0.6 then surf=M.Slate end
   for j=1,ny do local yb=y0+(j-1)*R
    local o=math.clamp((h-yb)/R,0,1)
    local m=surf
    if o<=0 then m=M.Air
     if sd<16 and yb< -2 and h<yb+R and d<20 then m=M.Water o=math.clamp((-2.2-yb)/R,0,1) if o<=0 then m=M.Air end end
    elseif yb+R<h-6 then m=M.Rock end
    mat[i][j][k]=m occ[i][j][k]=o
   end
  end
 end
 T:WriteVoxels(reg,R,mat,occ)
 task.wait()
end
return "ok"
