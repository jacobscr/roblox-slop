-- PASS 8: free the south-west stream exit
local n={} for _,m in workspace.Laternenpass["04_Detail"]:GetChildren() do if m.Name:match("^Boulder") then local p=m.WorldPivot.Position if (p-Vector3.new(-24,p.Y,80)).Magnitude<7 then n[#n+1]=tostring(p) m:Destroy() end end end
return n
