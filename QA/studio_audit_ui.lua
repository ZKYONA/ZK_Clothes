-- Studio adapter. Audits only; never uploads or mutates audited objects.
label('05 / CONTROL DE IMPORTACIÓN FBX · BETA 0.3',44)
local manifestField=field('Pega ZK_Exportacion.json de Blender (Beta 0.29)',100)
local manifest=nil
button('Comprobar manifiesto FBX',function()
 manifest=nil
 if #manifestField.Text>250000 then error('Manifiesto demasiado grande') end
 local data=Http:JSONDecode(manifestField.Text)
 local m,err=Audit.manifest(data);if not m then error(err) end
 manifest=m;say('Manifiesto candidato: '..m.garment..'\nFBX '..m.fbx_version..' | '..m.bytes..' bytes\nSHA256 declarado: '..m.sha256..'\nNo se ha comprobado el archivo importado.')
end)
button('Olvidar manifiesto',function() manifest=nil;manifestField.Text='';say('Manifiesto olvidado.') end)
manifestField:GetPropertyChangedSignal('Text'):Connect(function() manifest=nil end)
local output=field('Informe JSON copiable (Ctrl+A, Ctrl+C)',190);output.TextEditable=false
local function read(obj,key)
 if not obj then return nil end
 local ok,v=pcall(function() return obj[key] end);if ok then return v end
 return nil
end
local function snapshot(a)
 local s={name=a.Name,handle_count=0,attachment_count=0,wrap_count=0,scripts=0,extra_parts=0}
 local h=nil
 for _,x in ipairs(a:GetChildren()) do if x.Name=='Handle' then s.handle_count=s.handle_count+1;if not h then h=x end end end
 for _,x in ipairs(a:GetDescendants()) do
  if x:IsA('LuaSourceContainer') then s.scripts=s.scripts+1 end
  if x:IsA('BasePart') and x~=h then s.extra_parts=s.extra_parts+1 end
 end
 s.unknown_type=a.AccessoryType==Enum.AccessoryType.Unknown
 if h then
  s.handle_class=h.ClassName
  if h:IsA('MeshPart') then s.mesh_id=read(h,'MeshId') end
  s.anchored=read(h,'Anchored');s.can_collide=read(h,'CanCollide')
  local tex=read(h,'TextureID');s.texture_present=type(tex)=='string' and tex~=''
  local w=nil
  for _,x in ipairs(h:GetChildren()) do
   if x:IsA('Attachment') and not x:IsA('Bone') then s.attachment_count=s.attachment_count+1 end
   if x:IsA('WrapLayer') then s.wrap_count=s.wrap_count+1;if not w then w=x end end
   if x:IsA('SurfaceAppearance') then local c=read(x,'ColorMap');if type(c)=='string' and c~='' then s.texture_present=true end end
   if x:IsA('SpecialMesh') then local c=read(x,'TextureId');if type(c)=='string' and c~='' then s.texture_present=true end end
  end
  s.inner_id=read(w,'ReferenceMeshId');s.outer_id=read(w,'CageMeshId');s.enabled=read(w,'Enabled')
 end
 local model=a:FindFirstAncestorOfClass('Model');local hum=model and model:FindFirstChildOfClass('Humanoid')
 if hum then
  s.rig=hum.RigType.Name;s.body_targets=0
  for _,x in ipairs(model:GetDescendants()) do if x:IsA('WrapTarget') and not x:FindFirstAncestorOfClass('Accessory') then s.body_targets=s.body_targets+1 end end
 end
 return s
end
local function collect()
 local result,seen={},{}
 local function addAccessory(a)
  if a and not seen[a] then seen[a]=true;table.insert(result,a);if #result>100 then error('Selecciona como máximo 100 accesorios por auditoría') end end
 end
 for _,x in ipairs(Selection:Get()) do
  if x:IsA('Accessory') then addAccessory(x) else
   addAccessory(x:FindFirstAncestorOfClass('Accessory'))
   if x:IsA('Folder') or x:IsA('Model') then for _,d in ipairs(x:GetDescendants()) do if d:IsA('Accessory') then addAccessory(d) end end end
  end
 end
 return result
end
local function auditMode(mode)
 output.Text=''
 local items=collect();if #items==0 then error('Selecciona Accessory, Handle, Model o Folder con accesorios convertidos por AFT.') end
 local report={schema='zk.studio.audit.1',mode=mode,official_validation=false,source_file_verified=false,items={},totals={errors=0,warnings=0,accessories=#items},manifest=manifest}
 local lines={'Auditoría local: '..#items..' accesorios | '..mode}
 for _,a in ipairs(items) do
  local s=snapshot(a);local r=Audit.evaluate(s,mode);r.observed=s;table.insert(report.items,r)
  report.totals.errors=report.totals.errors+r.errors;report.totals.warnings=report.totals.warnings+r.warnings
  table.insert(lines,a.Name..' | '..r.status..' | '..r.errors..' errores / '..r.warnings..' avisos')
  for _,i in ipairs(r.issues) do table.insert(lines,'  '..i.level..' '..i.code..': '..i.message) end
 end
 table.insert(lines,'No certifica Marketplace, correspondencia del FBX, UV, pesos, poses ni cobertura de jaulas.')
 output.Text=Http:JSONEncode(report);say(table.concat(lines,'\n'))
end
button('Auditar selección como ropa EN CAPAS',function() auditMode('layered') end)
button('Auditar selección como accesorios RÍGIDOS',function() auditMode('rigid') end)
