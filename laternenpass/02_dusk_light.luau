local T=workspace.Terrain
local o={}
o.gl=tostring(select(2,pcall(function() T.GrassLength=0.25 return T.GrassLength end)))
o.dec=tostring(select(2,pcall(function() return T.Decoration end)))
-- dusk baseline: between the vault's Golden hour (3.3) and Readable night (3.4)
local L=game.Lighting
L.ClockTime=17.85 L.GeographicLatitude=30
L.Ambient=Color3.fromRGB(78,70,96) L.OutdoorAmbient=Color3.fromRGB(112,104,138)
L.Brightness=1.7 L.ColorShift_Top=Color3.fromRGB(255,180,120) L.ColorShift_Bottom=Color3.fromRGB(60,50,100)
L.EnvironmentDiffuseScale=0.35 L.EnvironmentSpecularScale=0.3 L.ExposureCompensation=0.1
local A=L.Atmosphere A.Density=0.33 A.Offset=0.1 A.Color=Color3.fromRGB(236,176,160) A.Decay=Color3.fromRGB(110,84,140) A.Glare=0.3 A.Haze=1.6
local B=L.Bloom B.Intensity=0.7 B.Size=30 B.Threshold=1.05
local S=L.SunRays S.Intensity=0.05 S.Spread=0.6
L.DepthOfField.Enabled=false
local C=L:FindFirstChild("Grade") or Instance.new("ColorCorrectionEffect") C.Name="Grade" C.Contrast=0.1 C.Saturation=0.08 C.TintColor=Color3.fromRGB(255,244,238) C.Parent=L
return o
