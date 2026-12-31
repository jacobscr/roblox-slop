-- Laternenpass kit: Studio-built stand-ins with the sizes and palette of LihFolk Asset Pack models.
-- Every model carries the attribute LF_Asset (catalogue path) so it can be swapped for the real mesh later.
-- Convention: cf = bottom centre, front = -Z. Edit time only.
local K = {}
local rgb = Color3.fromRGB
K.C = {
	stoneD = rgb(98,101,111), stone = rgb(148,151,163), stoneL = rgb(196,198,204), mortar = rgb(120,118,120),
	beam = rgb(90,56,38), timber = rgb(138,90,58), wood = rgb(169,120,74), woodL = rgb(210,165,106), woodD = rgb(110,74,44),
	plaster = rgb(243,227,190), ink = rgb(46,36,48), gold = rgb(232,174,56), teal = rgb(51,122,133), tealD = rgb(39,96,106),
	pine = rgb(62,112,66), pineL = rgb(84,138,72), moss = rgb(84,128,66), glow = rgb(255,150,52),
}
local C = K.C
local V, CF, A = Vector3.new, CFrame.new, CFrame.Angles
local rad = math.rad

function K.model(name, parent, cf, asset)
	local m = Instance.new("Model")
	m.Name = name
	if asset then m:SetAttribute("LF_Asset", asset) end
	m.Parent = parent
	m.WorldPivot = cf
	return m
end
function K.tint(c, rng, amt)
	local f = 1 + rng:NextNumber(-amt, amt)
	return Color3.new(math.clamp(c.R*f,0,1), math.clamp(c.G*f,0,1), math.clamp(c.B*f,0,1))
end
-- decor = no collision/touch/query, no shadow on tiny parts
function K.part(parent, size, cf, color, o)
	o = o or {}
	local p = Instance.new(o.class or "Part")
	if o.shape then p.Shape = o.shape end
	p.Anchored = true
	p.Size = size
	p.CFrame = cf
	p.Color = color
	p.Material = o.mat or Enum.Material.SmoothPlastic
	if o.decor then p.CanCollide = false; p.CanQuery = false end
	p.CanTouch = false
	if o.t then p.Transparency = o.t end
	if o.noShadow or math.max(size.X, size.Y, size.Z) < 1.2 or o.mat == Enum.Material.Neon then p.CastShadow = false end
	p.Name = o.name or "Part"
	p.Parent = parent
	return p
end
local P = K.part
-- upright cylinder: d = diameter, h = height, cf = bottom centre
function K.cyl(parent, d, h, cf, color, o)
	o = o or {}
	o.shape = Enum.PartType.Cylinder
	return P(parent, V(h, d, d), cf * CF(0, h/2, 0) * A(0, 0, rad(90)), color, o)
end

-- square pyramid from corner wedges (apex at +X -Z of the wedge)
local function pyr(list, s, h, base, yaw)
	for i = 0, 3 do
		local w = Instance.new("CornerWedgePart")
		w.Anchored = true
		w.Size = V(s/2, h, s/2)
		w.CFrame = base * A(0, rad(yaw + i*90), 0) * CF(-s/4, h/2, s/4)
		w.Parent = workspace
		table.insert(list, w)
	end
end
local function union(list)
	local first = table.remove(list, 1)
	local u = first:UnionAsync(list, Enum.CollisionFidelity.Box)
	first:Destroy()
	for _, w in list do w:Destroy() end
	u.Anchored = true
	u.UsePartColor = true
	u.Material = Enum.Material.SmoothPlastic
	u.CanTouch = false
	return u
end

-- shared CSG templates, built once and cloned so they batch
function K.templates()
	local ss = game:GetService("ServerStorage")
	local f = ss:FindFirstChild("LP_Templates")
	if f then return f end
	f = Instance.new("Folder")
	f.Name = "LP_Templates"
	-- star pyramid cap (lantern roofs), unit 1 wide x 0.5 high
	local l = {}
	pyr(l, 10, 5, CF(0,500,0), 0); pyr(l, 10, 5, CF(0,500,0), 45)
	local cap = union(l); cap.Name = "Cap"; cap.Parent = f
	-- pines: 3 variants, two tones each (kit: 6.2 wide, 10.2 high)
	for v = 1, 3 do
		local m = Instance.new("Model"); m.Name = "Pine"..v
		local n = v == 2 and 5 or 4
		local tones = {{}, {}}
		local H = 10.2
		for i = 0, n-1 do
			local t = i/n
			local w = (5.6 + (v-2)*0.5) * (1 - t*0.72)
			local h = H*0.42*(1 - t*0.35)
			local y = 1.3 + (H-1.3-H*0.42*0.72)*(i/(n-1))
			local b = CF(0, 500+y, 0) * A(0, rad(i*23+v*11), 0)
			local list = tones[i%2+1]
			pyr(list, w, h, b, 0); pyr(list, w, h, b, 45)
		end
		for i, list in tones do
			local u = union(list); u.Name = "Needles"..i
			u.Color = i == 1 and C.pine or C.pineL
			u.CanCollide = false; u.CanQuery = false
			u.Parent = m
		end
		K.cyl(m, 0.9, 2.6, CF(0,499.6,0), C.woodD, {name="Trunk"})
		m.WorldPivot = CF(0,500,0)
		m:SetAttribute("LF_Asset", "Models/Kits/Nature/PineTree_0"..v..".glb")
		m.Parent = f
	end
	-- faceted boulders: intersection of rotated blocks plus a moss top
	local rng = Random.new(7)
	local ids = {"01","07","20","23"}
	for v = 1, 4 do
		local m = Instance.new("Model"); m.Name = "Boulder"..v
		local function blocks(k)
			local r = Random.new(40+v)
			local t = {}
			for i = 1, 4 do
				local p = Instance.new("Part"); p.Anchored = true
				p.Size = V(r:NextNumber(5,6.6), r:NextNumber(3.6,4.6), r:NextNumber(4,5.4))*k
				p.CFrame = CF(0,500,0)*A(rad(r:NextNumber(-32,32)), rad(r:NextNumber(0,180)), rad(r:NextNumber(-32,32)))
				p.Parent = workspace
				t[i] = p
			end
			return t
		end
		local function inter(t)
			-- IntersectAsync joins its list first, so intersect one block at a time
			local u = table.remove(t, 1)
			for _, w in t do
				local nu = u:IntersectAsync({w}, Enum.CollisionFidelity.Hull)
				u:Destroy(); w:Destroy()
				nu.Parent = workspace
				u = nu
			end
			u.Anchored = true; u.UsePartColor = true; u.Material = Enum.Material.SmoothPlastic; u.CanTouch = false
			return u
		end
		local rock = inter(blocks(1)); rock.Name = "Rock"; rock.Color = C.stone; rock.Parent = m
		local t = blocks(1.025)
		local slab = Instance.new("Part"); slab.Anchored = true; slab.Size = V(14,3,14)
		slab.CFrame = CF(0,502.55,0)*A(rad(rng:NextNumber(-9,9)),0,rad(rng:NextNumber(-9,9))); slab.Parent = workspace
		table.insert(t, slab)
		local ok, moss = pcall(inter, t)
		if ok then moss.Name = "Moss"; moss.Color = C.moss; moss.CanCollide = false; moss.CanQuery = false; moss.Parent = m end
		m.WorldPivot = CF(0, 500 - rock.Size.Y/2 + 0.5, 0)
		m:SetAttribute("LF_Asset", "Models/Kits/Nature/Boulder_"..ids[v]..".glb")
		m.Parent = f
	end
	f.Parent = ss
	return f
end

function K.cap(parent, w, h, cf, color, o)
	local c = K.templates().Cap:Clone()
	c.Size = V(w * c.Size.X/10, h, w * c.Size.Z/10)
	c.CFrame = cf * CF(0, h/2, 0)
	c.Color = color
	c.CanCollide = not (o and o.decor)
	c.CanQuery = c.CanCollide
	c.CastShadow = w > 2
	c.Parent = parent
	return c
end
function K.clone(name, parent, cf, scale)
	local m = K.templates()[name]:Clone()
	m:ScaleTo(scale or 1)
	m:PivotTo(cf)
	m.Parent = parent
	return m
end

-- kit WallStraight stone: dark footing, staggered blocks, light cap. both = blocks on both faces
function K.stoneWall(parent, cf, w, h, d, rng, o)
	o = o or {}
	local m = K.model(o.name or "StoneWall", parent, cf, "Models/Kits/Modular/WallStraight_01.glb")
	local capH = o.noCap and 0 or 0.6
	P(m, V(w, h-capH, d-0.5), cf*CF(0,(h-capH)/2,0), C.mortar, {name="Core"})
	if capH > 0 then P(m, V(w+0.3, capH, d+0.4), cf*CF(0,h-capH/2,0), C.stoneL, {name="Cap"}) end
	for _, side in (o.both and {-1,1} or {-1}) do
		local y, row = 0, 0
		while y < h-capH-0.3 do
			local rh = row == 0 and 1.55 or math.min(2.35, h-capH-y)
			if h-capH-y-rh < 0.8 then rh = h-capH-y end
			local x = -w/2
			while x < w/2-0.05 do
				local bw = rng:NextNumber(1.9, 3.3)
				if w/2-x-bw < 1.2 then bw = w/2-x end
				local col = row == 0 and C.stoneD or (rng:NextNumber() < 0.5 and C.stone or C.stoneL)
				P(m, V(bw-0.08, rh-0.08, row == 0 and 0.45 or 0.35), cf*CF(x+bw/2, y+rh/2, side*(d/2-0.12)), K.tint(col, rng, 0.05), {decor=true, noShadow=true, name="Block"})
				x += bw
			end
			y += rh; row += 1
		end
	end
	return m
end

-- arch in the kit's look: jambs, voussoirs, gold keystone. ow/oh = opening, w/h/d = outer
function K.arch(parent, cf, w, h, d, ow, oh, rng)
	local m = K.model("Arch", parent, cf, "Models/Kits/Modular/Arch_02.glb")
	local r = ow/2
	local spring = oh - r
	local jw = (w-ow)/2
	for _, s in {-1,1} do
		local y, i = 0, 0
		local hs = {spring*0.2, spring*0.42, spring*0.38}
		local cs = {C.stoneD, C.stone, C.stoneL}
		for k = 1, 3 do
			local ins = k == 2 and 0 or 0.12
			P(m, V(jw-ins, hs[k]-0.06, d+0.3-ins), cf*CF(s*(ow/2+jw/2), y+hs[k]/2, 0), cs[k], {name="Jamb"})
			y += hs[k]
		end
		-- wall beside and over the curve
		local steps = 5
		for k = 0, steps-1 do
			local y0, y1 = r*k/steps, r*(k+1)/steps
			local xin = math.sqrt(math.max(0, r*r - y0*y0)) + 0.45
			P(m, V(w/2-xin, y1-y0, d-0.2), cf*CF(s*(xin+w/2)/2, spring+(y0+y1)/2, 0), C.stone, {name="Spandrel"})
		end
	end
	P(m, V(w, h-0.9-oh-0.3, d-0.2), cf*CF(0, (oh+0.3+h-0.9)/2, 0), C.stone, {name="Head"})
	P(m, V(w+0.6, 0.9, d+0.8), cf*CF(0, h-0.45, 0), C.stoneL, {name="Cap"})
	local n = 9
	local t = r*0.42
	for i = 0, n-1 do
		local a = math.pi*(i+0.5)/n
		local key = i == (n-1)/2
		local len = math.pi*(r+t/2)/n*0.98
		local rr = r + t/2 + (key and 0.25 or 0)
		P(m, V(key and len*1.1 or len, key and t*1.35 or t, d+(key and 0.9 or 0.5)), cf*CF(math.cos(a)*rr, spring+math.sin(a)*rr, 0)*A(0,0,a-math.pi/2), key and C.gold or (i%2==0 and C.stone or C.stoneL), {name="Voussoir", decor=true})
	end
	return m
end

-- kit Pillar_02 timber post
function K.post(parent, cf, h, w)
	local m = K.model("Post", parent, cf, "Models/Kits/Modular/Pillar_02.glb")
	P(m, V(w*1.5, h*0.08, w*1.5), cf*CF(0,h*0.04,0), C.stone)
	P(m, V(w, h*0.84, w), cf*CF(0,h*0.5,0), C.timber)
	P(m, V(w*1.5, h*0.08, w*1.5), cf*CF(0,h*0.96,0), C.beam)
	return m
end

-- kit Lantern_04 (1.2 wide, 2.5 high) at scale s. cf = bottom centre. lit adds the glow
function K.lantern(parent, cf, s, lit, light)
	local m = K.model("Lantern", parent, cf, "Models/Kits/Props/Lantern_04.glb")
	local big = s > 4
	local o = function() return {decor = not big} end
	K.cyl(m, 1.16*s, 0.16*s, cf, C.ink, o())
	K.cyl(m, 1.04*s, 0.12*s, cf*CF(0,0.16*s,0), C.gold, o())
	local go = o(); go.mat = lit and Enum.Material.Neon or nil; go.name = "Glass"
	local glass = K.cyl(m, 0.8*s, 1.2*s, cf*CF(0,0.28*s,0), lit and C.glow or rgb(120,92,70), go)
	for i = 0, 5 do
		local bar = cf*A(0,rad(i*60),0)*CF(0,0.88*s,-0.42*s)
		P(m, V(0.11*s,1.24*s,0.11*s), bar, C.ink, o())
	end
	K.cyl(m, 1.04*s, 0.1*s, cf*CF(0,1.46*s,0), C.gold, o())
	K.cap(m, 1.3*s, 0.56*s, cf*CF(0,1.56*s,0), C.ink, {decor=not big})
	P(m, V(0.12*s,0.34*s,0.12*s), cf*CF(0,2.2*s,0), C.gold, o())
	P(m, V(0.36*s,0.1*s,0.1*s), cf*CF(0,2.32*s,0), C.gold, o())
	if lit and light then
		local l = Instance.new("PointLight")
		l.Color = C.glow; l.Range = light.range; l.Brightness = light.b; l.Shadows = light.shadow or false
		l.Parent = glass
	end
	return m
end
-- lantern on a post with an arm; the arm points to -Z of cf
function K.lampPost(parent, cf, lit, light)
	local m = K.model("LampPost", parent, cf)
	P(m, V(1.5,0.9,1.5), cf*CF(0,0.45,0), C.stoneD)
	P(m, V(0.7,8.6,0.7), cf*CF(0,5.1,0), C.timber)
	P(m, V(1.0,0.5,1.0), cf*CF(0,9.5,0), C.beam, {decor=true})
	P(m, V(0.45,0.45,2.8), cf*CF(0,8.7,-1.3), C.beam, {decor=true})
	P(m, V(0.3,0.3,2.0), cf*CF(0,7.9,-0.85)*A(rad(42),0,0), C.beam, {decor=true})
	K.lantern(m, cf*CF(0,5.55,-2.2), 1.25, lit, light)
	return m
end

function K.crate(parent, cf, s, rng)
	s = s or 1
	local m = K.model("Crate", parent, cf, "Models/Kits/Props/Crate_03.glb")
	local w, h = 2.17*s, 1.95*s
	P(m, V(w-0.2,h-0.1,w-0.2), cf*CF(0,h/2,0), C.woodD)
	for f = 0, 3 do
		local b = cf*A(0,rad(f*90),0)
		for i = 0, 2 do P(m, V(w-0.3,h/3-0.12,0.1), b*CF(0,h*(i+0.5)/3,-w/2+0.08), f%2==0 and C.wood or C.woodL, {decor=true,noShadow=true}) end
		P(m, V(0.22,h,0.22), b*CF(w/2-0.1,h/2,-w/2+0.1), C.wood, {decor=true,noShadow=true})
	end
	for i = -1, 1 do P(m, V(w/3-0.08,0.1,w-0.2), cf*CF(i*w/3,h-0.02,0), i==0 and C.wood or C.woodL, {decor=true,noShadow=true}) end
	return m
end
function K.barrel(parent, cf, s)
	s = s or 1
	local m = K.model("Barrel", parent, cf, "Models/Kits/Props/Barrel_01.glb")
	K.cyl(m, 1.8*s, 2.7*s, cf, C.wood)
	K.cyl(m, 2.05*s, 1.5*s, cf*CF(0,0.6*s,0), C.woodL, {decor=true})
	K.cyl(m, 2.0*s, 0.25*s, cf*CF(0,0.35*s,0), C.ink, {decor=true})
	K.cyl(m, 2.0*s, 0.25*s, cf*CF(0,2.1*s,0), C.ink, {decor=true})
	K.cyl(m, 1.5*s, 0.05*s, cf*CF(0,2.68*s,0), C.woodD, {decor=true})
	return m
end
-- kit Fence_02 rail fence, 8 wide, starts at cf and runs along +X
function K.fence(parent, cf, len)
	local m = K.model("Fence", parent, cf, "Models/Kits/Modular/Fence_02.glb")
	P(m, V(0.7,3.4,0.7), cf*CF(0,1.7,0), C.woodD)
	P(m, V(0.5,0.5,0.5), cf*CF(0,3.62,0), C.gold, {decor=true, shape=Enum.PartType.Ball})
	for _, y in {1.1,2.1,3.0} do P(m, V(len,0.45,0.36), cf*CF(len/2,y,0), C.wood, {name="Rail"}) end
	return m
end
function K.sign(parent, cf)
	local m = K.model("Sign", parent, cf, "Models/Kits/Props/Sign_05.glb")
	P(m, V(0.5,5,0.5), cf*CF(0,2.5,0.2), C.timber)
	P(m, V(3.4,1.6,0.3), cf*CF(0.3,4,-0.1), C.timber, {decor=true})
	local face = P(m, V(3,1.2,0.12), cf*CF(0.3,4,-0.28), C.woodL, {decor=true, name="Face"})
	return m, face
end
-- kit Banner_01: pole banner, 7.6 high
function K.banner(parent, cf, s)
	s = s or 1
	local m = K.model("Banner", parent, cf, "Models/Kits/Furniture/Banner_01.glb")
	K.cyl(m, 1.96*s, 0.4*s, cf, C.woodD)
	K.cyl(m, 0.28*s, 7*s, cf*CF(0,0.3*s,0), C.timber, {decor=true})
	P(m, V(3*s,0.2*s,0.2*s), cf*CF(0,6.7*s,-0.2*s), C.beam, {decor=true})
	P(m, V(2.5*s,3*s,0.1*s), cf*CF(0,5.1*s,-0.3*s), C.teal, {decor=true})
	for _, x in {-1,1} do P(m, V(0.1*s,0.8*s,1.25*s), cf*CF(x*0.625*s,3.2*s,-0.3*s)*A(0,rad(x*90),0)*A(rad(180),0,0), C.teal, {decor=true, class="WedgePart"}) end
	P(m, V(1*s,1*s,0.08*s), cf*CF(0,5.2*s,-0.38*s)*A(0,0,rad(45)), C.gold, {decor=true})
	return m
end

-- timber frame on one house face. cf = bottom centre of the face, outward = -Z
local function frame(m, cf, w, h, o, rng)
	local d = {decor=true, noShadow=true}
	local function beam(sz, c, col) P(m, sz, cf*c, col, {decor=true, noShadow=true, name="Beam"}) end
	local x = -w/2
	while x < w/2-0.05 do
		local bw = rng:NextNumber(1.8,3)
		if w/2-x-bw < 1.2 then bw = w/2-x end
		if not (o.door and x+bw > o.door-2.3 and x < o.door+2.3) then
			P(m, V(bw-0.08,1.5,0.4), cf*CF(x+bw/2,0.75,-0.1), K.tint(C.stoneD,rng,0.07), d)
		end
		x += bw
	end
	beam(V(w+0.5,0.8,0.6), CF(0,h-0.4,-0.1), C.beam)
	local n = math.floor(w/4+0.5)
	for i = 0, n do
		local px = -w/2+0.25+(w-0.5)*i/n
		if not (o.door and math.abs(px-o.door) < 2) then beam(V(0.6,h-2.3,0.4), CF(px,1.5+(h-2.3)/2,-0.1), C.timber) end
	end
	for _, seg in (o.door and {{-w/2,o.door-2.1},{o.door+2.1,w/2}} or {{-w/2,w/2}}) do
		local a, b = seg[1], seg[2]
		if b-a > 0.5 then beam(V(b-a,0.55,0.4), CF((a+b)/2,1.8,-0.12), C.timber); beam(V(b-a,0.4,0.36), CF((a+b)/2,6.6,-0.1), C.timber) end
	end
	for _, bx in o.brace or {} do
		beam(V(0.5,5.6,0.3), CF(bx,4.2,-0.08)*A(0,0,rad(38)), C.wood)
		beam(V(0.5,5.6,0.28), CF(bx,4.2,-0.06)*A(0,0,rad(-38)), C.wood)
	end
	for _, wx in o.win or {} do
		P(m, V(2.4,3.2,0.2), cf*CF(wx,5.4,-0.12), C.glow, {decor=true, mat=Enum.Material.Neon, name="WindowGlow"})
		beam(V(3,0.4,0.6), CF(wx,3.7,-0.25), C.beam); beam(V(3,0.4,0.5), CF(wx,7.1,-0.2), C.beam)
		beam(V(0.35,3.4,0.5), CF(wx-1.3,5.4,-0.2), C.beam); beam(V(0.35,3.4,0.5), CF(wx+1.3,5.4,-0.2), C.beam)
		beam(V(0.18,3.2,0.35), CF(wx,5.4,-0.18), C.beam); beam(V(2.4,0.18,0.35), CF(wx,5.6,-0.18), C.beam)
	end
	if o.door then
		local dx = o.door
		P(m, V(3.8,7.6,0.3), cf*CF(dx,3.8,-0.05), C.woodD, {name="Door"})
		for i = -1, 1 do P(m, V(1.1,7.3,0.12), cf*CF(dx+i*1.2,3.75,-0.22), i==0 and C.wood or C.timber, d) end
		beam(V(0.6,7.9,0.7), CF(dx-2.1,3.95,-0.15), C.beam); beam(V(0.6,7.9,0.7), CF(dx+2.1,3.95,-0.15), C.beam)
		beam(V(5.2,0.7,0.8), CF(dx,8.1,-0.2), C.beam)
		P(m, V(0.3,0.3,0.3), cf*CF(dx+1.2,3.6,-0.4), C.gold, d)
		P(m, V(5,0.5,2), cf*CF(dx,0.25,-1.1), C.stone, {name="Step"})
	end
end

-- gable roof: ridge along Z, span along X. cf = bottom centre at eave height
function K.roof(m, cf, span, len, pitch, rng, color)
	local H = span/2*math.tan(rad(pitch))
	P(m, V(len-0.6,H,span/2), cf*CF(-span/4,H/2,0)*A(0,rad(90),0), C.plaster, {class="WedgePart", name="Gable"})
	P(m, V(len-0.6,H,span/2), cf*CF(span/4,H/2,0)*A(0,rad(-90),0), C.plaster, {class="WedgePart", name="Gable"})
	local over = 1.6
	local L = (span/2+over)/math.cos(rad(pitch))
	local n = 6
	for _, s in {-1,1} do
		local slope = cf*CF(0,H,0)*A(0,0,rad(-s*pitch))
		for i = 0, n-1 do
			local c = slope*CF(s*(L*(i+0.5)/n),0.35+0.0,0)*A(0,0,rad(s*4))
			P(m, V(L/n+0.35,0.5,len+2.4+(i%2)*0.2), c, K.tint(color, rng, 0.09), {name="Shingles"})
		end
		for _, z in {-1,1} do
			P(m, V(L,0.7,0.5), slope*CF(s*L/2,-0.05,z*(len/2+0.75)), C.beam, {decor=true, name="Rafter"})
		end
	end
	P(m, V(1.1,0.7,len+3), cf*CF(0,H+0.65,0), C.beam, {name="Ridge"})
	for _, z in {-1,1} do
		local g = cf*CF(0,0,z*(len/2-0.15))
		P(m, V(0.6,H-1,0.35), g*CF(0,(H-1)/2,0), C.timber, {decor=true, noShadow=true})
		P(m, V(span*0.5,0.5,0.35), g*CF(0,H*0.45,0), C.timber, {decor=true, noShadow=true})
	end
	return H
end

-- house: w along X, d along Z, front -Z. o.front/o.side/o.back = frame options, o.gableFront = ridge along Z
function K.house(parent, cf, w, d, rng, o)
	local m = K.model(o.name or "House", parent, cf, "Models/Kits/Modular/WallDoor_02.glb + WallStraight_10.glb")
	local h = 12
	P(m, V(w-0.3,h,d-0.3), cf*CF(0,h/2,0), C.plaster, {name="Walls"})
	frame(m, cf*CF(0,0,-d/2), w, h, o.front or {}, rng)
	frame(m, cf*CF(0,0,d/2)*A(0,rad(180),0), w, h, o.back or {}, rng)
	frame(m, cf*CF(-w/2,0,0)*A(0,rad(90),0), d, h, o.left or {}, rng)
	frame(m, cf*CF(w/2,0,0)*A(0,rad(-90),0), d, h, o.right or {}, rng)
	if o.gableFront then K.roof(m, cf*CF(0,h,0), w, d, 48, rng, o.roof or C.tealD)
	else K.roof(m, cf*CF(0,h,0)*A(0,rad(90),0), d, w, 48, rng, o.roof or C.tealD) end
	if o.chimney then
		local c = o.chimney
		P(m, V(2.6,h+13,2.6), cf*CF(c.X,(h+13)/2,c.Z), C.stoneD, {name="Chimney"})
		P(m, V(3.2,0.8,3.2), cf*CF(c.X,h+13,c.Z), C.stoneL, {name="ChimneyCap"})
	end
	return m
end
return K
