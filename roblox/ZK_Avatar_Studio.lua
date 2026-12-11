-- ZK Avatar Studio 0.3 | Plugin local. No red propia, no subida automática.
-- Pure Lua rules used unchanged in the Studio plugin; no Roblox engine dependency.
local Audit={}
local function finite(x) return type(x)=='number' and x==x and x~=math.huge and x~=-math.huge end
local function integer(x) return finite(x) and x%1==0 end
local function nonempty(x) return type(x)=='string' and x:match('%S')~=nil end
local function digest(x) return type(x)=='string' and #x==64 and x:match('^[0-9a-fA-F]+$')~=nil end
function Audit.manifest(d)
 if type(d)~='table' or d.schema~='zk.fbx.package.1' or d.status~='EXPORTED_CANDIDATE' then return nil,'Esquema o estado FBX incorrecto' end
 local f=d.file_info
 if d.file~='Accessory.fbx' or type(f)~='table' or not integer(f.bytes) or f.bytes<64 or not digest(f.sha256) or not integer(f.fbx_version) or f.fbx_version<7000 or f.fbx_version>8000 then return nil,'Cabecera declarada o hash inválidos' end
 if not nonempty(d.garment) or not nonempty(d.armature) or type(d.cages)~='table' or #d.cages~=2 or d.cages[1]~=d.garment..'_InnerCage' or d.cages[2]~=d.garment..'_OuterCage' then return nil,'Nombres declarados de prenda/rig/jaulas inválidos' end
 if d.official_validation~=false or d.native_roundtrip_verified~=false then return nil,'Estado de verificación no corresponde a Beta 0.29' end
 if type(d.geometry)~='table' or d.geometry.accepted~=true or type(d.weights)~='table' or not digest(d.cage_uv_topology_sha256) then return nil,'Faltan controles declarados de preparación' end
 return {garment=d.garment,armature=d.armature,cages={d.cages[1],d.cages[2]},file=d.file,bytes=f.bytes,sha256=f.sha256,fbx_version=f.fbx_version,source_verified=false,official_validation=false}
end
function Audit.evaluate(s,mode)
 assert(mode=='layered' or mode=='rigid','Modo inválido')
 local r={name=s.name,mode=mode,issues={},official_validation=false,geometry_verified=false,pose_verified=false}
 local function issue(level,code,msg) table.insert(r.issues,{level=level,code=code,message=msg}) end
 if s.handle_count~=1 then issue('ERROR','HANDLE_COUNT','Debe existir un solo Handle directo.') end
 if s.handle_class~='MeshPart' then issue(mode=='layered' and 'ERROR' or 'WARN','HANDLE_CLASS','Handle no es MeshPart; revisar formato.') end
 if s.handle_class=='MeshPart' and not nonempty(s.mesh_id) then issue('WARN','MESH_ID','MeshId vacío o no legible; revisar malla importada.') end
 if s.attachment_count~=1 then issue('WARN','ATTACHMENTS','Revisar cantidad y nombre de Attachment directo con AFT.') end
 if s.unknown_type then issue('WARN','ACCESSORY_TYPE','AccessoryType no definido; configura AFT.') end
 if s.scripts>0 then issue('ERROR','SCRIPTS','Contiene scripts; no equipar sin revisión.') end
 if s.extra_parts>0 then issue('WARN','EXTRA_PARTS','Hay BaseParts adicionales; revisar jerarquía.') end
 if s.wrap_count>1 then issue('ERROR','WRAP_COUNT','Más de un WrapLayer directo.') end
 if mode=='layered' then
  if s.wrap_count==0 then issue('ERROR','WRAP_MISSING','Falta WrapLayer directo en Handle.') end
  if s.wrap_count==1 then
   if not nonempty(s.inner_id) then issue('WARN','INNER_ID','ID de jaula interna vacío o inaccesible; revisar ReferenceMeshId/Content.') end
   if not nonempty(s.outer_id) then issue('WARN','OUTER_ID','ID de jaula externa vacío o inaccesible; revisar CageMeshId/Content.') end
   if s.enabled==false then issue('ERROR','WRAP_DISABLED','WrapLayer deshabilitado.') elseif s.enabled~=true then issue('WARN','WRAP_UNKNOWN','No se pudo comprobar Enabled.') end
  end
  if s.rig=='R6' then issue('ERROR','R6_LAYERED','No usar esta prueba R6 para ropa en capas.') end
 elseif s.wrap_count>0 then issue('ERROR','MODE_MISMATCH','Tiene WrapLayer; selecciona modo capas.') end
 if s.anchored==true then issue('WARN','ANCHORED','Handle anclado; revisar antes de equipar.') end
 if s.can_collide==true then issue('WARN','COLLIDE','Handle con colisión activa; revisar.') end
 if s.texture_present~=true then issue('WARN','TEXTURE','No se detectó textura legible; revisar apariencia (material sólido puede ser intencional).') end
 if s.rig=='R15' and mode=='layered' and s.body_targets==0 then issue('WARN','BODY_CAGES','No se detectó WrapTarget en el cuerpo de prueba.') end
 local errors,warnings=0,0
 for _,i in ipairs(r.issues) do if i.level=='ERROR' then errors=errors+1 else warnings=warnings+1 end end
 r.errors=errors;r.warnings=warnings;r.status=errors>0 and 'BLOCKED_LOCAL' or (warnings>0 and 'REVIEW_REQUIRED' or 'STRUCTURE_REVIEW')
 return r
end

local Players = game:GetService('Players')
local Selection = game:GetService('Selection')
local History = game:GetService('ChangeHistoryService')
local Http = game:GetService('HttpService')
local RunService = game:GetService('RunService')
local toolbar = plugin:CreateToolbar('ZK Studio')
local toggle = toolbar:CreateButton('ZK Avatar Studio','Abrir probador de accesorios','')
local info = DockWidgetPluginGuiInfo.new(Enum.InitialDockState.Right,false,false,350,620,290,380)
local widget = plugin:CreateDockWidgetPluginGuiAsync('ZKAvatarStudio_Beta01',info)
widget.Title = 'ZK Avatar Studio | Beta 0.3'
local bg=Color3.fromRGB(27,25,23);local panel=Color3.fromRGB(47,41,35);local gold=Color3.fromRGB(217,177,119);local white=Color3.fromRGB(245,237,222)
local scroll=Instance.new('ScrollingFrame');scroll.Size=UDim2.fromScale(1,1);scroll.BackgroundColor3=bg;scroll.BorderSizePixel=0;scroll.AutomaticCanvasSize=Enum.AutomaticSize.Y;scroll.CanvasSize=UDim2.new();scroll.ScrollBarThickness=6;scroll.Parent=widget
local pad=Instance.new('UIPadding');pad.PaddingTop=UDim.new(0,12);pad.PaddingBottom=UDim.new(0,12);pad.PaddingLeft=UDim.new(0,12);pad.PaddingRight=UDim.new(0,12);pad.Parent=scroll
local layout=Instance.new('UIListLayout');layout.Padding=UDim.new(0,7);layout.SortOrder=Enum.SortOrder.LayoutOrder;layout.Parent=scroll
local order=0
local function add(obj,h)
 order=order+1;obj.LayoutOrder=order;obj.Size=UDim2.new(1,-2,0,h);obj.Parent=scroll;return obj
end
local function label(text,h)
 local t=Instance.new('TextLabel');t.BackgroundTransparency=1;t.Font=Enum.Font.Gotham;t.TextColor3=gold;t.TextSize=14;t.TextWrapped=true;t.TextXAlignment=Enum.TextXAlignment.Left;t.Text=text;return add(t,h or 26)
end
local function field(ph,h)
 local t=Instance.new('TextBox');t.BackgroundColor3=panel;t.TextColor3=white;t.Font=Enum.Font.Code;t.TextSize=13;t.PlaceholderText=ph;t.PlaceholderColor3=gold;t.Text='';t.ClearTextOnFocus=false;t.TextWrapped=true;t.TextXAlignment=Enum.TextXAlignment.Left;t.TextYAlignment=Enum.TextYAlignment.Top;t.MultiLine=h>40;return add(t,h)
end
label('ZK / ATELIER • PROBADOR Y PREVALIDACIÓN',42)
local log=field('Diagnóstico',200);log.TextEditable=false;log.Text='Importa una prenda mediante 3D Importer y usa Avatar Setup / Accessory Fitting Tool. Después selecciona el Accessory.'
local function say(t) log.Text=t;print('[ZK] '..t) end
local busy=false
local function button(text,fn)
 local t=Instance.new('TextButton');t.BackgroundColor3=panel;t.TextColor3=white;t.Font=Enum.Font.GothamMedium;t.TextSize=13;t.TextWrapped=true;t.Text=text;add(t,36)
 t.Activated:Connect(function()
  if busy then return end
  if RunService:IsRunning() then say('Detén Play antes de editar el lugar.');return end
  busy=true;local ok,err=xpcall(fn,debug.traceback);busy=false;if not ok then say('Error: '..tostring(err)) end
 end);return t
end
local preview=nil;local originals={}
local function record(name,fn)
 local id=History:TryBeginRecording('ZK_'..name,'ZK '..name)
 if not id then error('No se pudo iniciar la grabación de cambios. Cierra otras operaciones de Studio.') end
 local ok,result=xpcall(fn,debug.traceback)
 History:FinishRecording(id,ok and Enum.FinishRecordingOperation.Commit or Enum.FinishRecordingOperation.Cancel)
 if not ok then error(result) end
 return result
end
local function mannequin()
 if not preview or not preview.Parent then error('Crea un maniquí de prueba primero.') end
 return preview
end
local function makeRig(rig,shape,userId)
 local d=Instance.new('HumanoidDescription')
 if userId then d:Destroy();d=Players:GetHumanoidDescriptionFromUserIdAsync(userId)
 elseif rig==Enum.HumanoidRigType.R15 then
  if shape=='Slim' then d.WidthScale=.75;d.HeightScale=1.05;d.BodyTypeScale=1;d.ProportionScale=1
  elseif shape=='Wide' then d.WidthScale=1.1;d.HeightScale=1;d.DepthScale=1.1;d.BodyTypeScale=0;d.ProportionScale=0 end
 end
 local model=Players:CreateHumanoidModelFromDescriptionAsync(d,rig);d:Destroy()
 model.Name='ZK_Preview_'..shape;model:SetAttribute('ZKPreview',true)
 for _,x in ipairs(model:GetDescendants()) do
  if x:IsA('LuaSourceContainer') then x:Destroy()
  elseif x:IsA('BasePart') then x.CanCollide=false;x.CanTouch=false;x.CanQuery=false end
 end
 local root=model:FindFirstChild('HumanoidRootPart');if root then root.Anchored=true end
 local camera=workspace.CurrentCamera;local pos=camera and camera.CFrame.Position+camera.CFrame.LookVector*12 or Vector3.new(0,5,0)
 local old=preview
 record('CrearManiqui',function() model.Parent=workspace;model:PivotTo(CFrame.new(pos));if old and old.Parent then old:Destroy() end end)
 preview=model;originals={};Selection:Set({model});say('Maniquí '..shape..' creado. Selecciona el Accessory importado para equiparlo.')
end
label('01 / CUERPOS DE PRUEBA')
button('R15 · base',function() makeRig(Enum.HumanoidRigType.R15,'Base') end)
button('R15 · proporciones delgadas',function() makeRig(Enum.HumanoidRigType.R15,'Slim') end)
button('R15 · proporciones anchas',function() makeRig(Enum.HumanoidRigType.R15,'Wide') end)
button('R6 · ropa clásica y accesorios rígidos',function() makeRig(Enum.HumanoidRigType.R6,'R6') end)
local uid=field('ID numérico de usuario Roblox',34)
button('Cargar avatar público R15 por ID',function() local id=tonumber(uid.Text);if not id or id<1 or id%1~=0 then error('ID inválido') end;makeRig(Enum.HumanoidRigType.R15,'Usuario',id) end)
local function selectedAccessories()
 local out={};local seen={}
 for _,x in ipairs(Selection:Get()) do
  local a=x:IsA('Accessory') and x or x:FindFirstAncestorOfClass('Accessory')
  if a and not seen[a] then table.insert(out,a);seen[a]=true end
 end
 return out
end
local function inspect(a)
 local h=a:FindFirstChild('Handle');local wrap=h and h:FindFirstChildOfClass('WrapLayer');local attachments=0;local bones=0
 if h then for _,x in ipairs(h:GetDescendants()) do if x:IsA('Attachment') and not x:IsA('Bone') then attachments=attachments+1 end;if x:IsA('Bone') then bones=bones+1 end end end
 local lines={a.Name,'Tipo: '..a.AccessoryType.Name,'Handle: '..(h and h.ClassName or 'FALTA'),'Attachments: '..attachments,'Bones: '..bones,'WrapLayer: '..(wrap and 'presente' or 'no detectado')}
 if wrap then
  local ok,inner,outer=pcall(function() return wrap.ReferenceMeshId,wrap.CageMeshId end)
  table.insert(lines,ok and ('Inner ID: '..tostring(inner)..'\nOuter ID: '..tostring(outer)) or 'IDs de jaula inaccesibles')
  table.insert(lines,'Jaulas: presencia/IDs no validan topología ni ajuste.')
 else table.insert(lines,'Sin WrapLayer: comprobar si es rígido o falta preparación de ropa en capas.') end
 return table.concat(lines,'\n'),wrap
end
label('02 / ACCESORIOS')
button('Auditar accesorios seleccionados',function() local a=selectedAccessories();if #a==0 then error('Selecciona un Accessory o su Handle.') end;local out={};for _,x in ipairs(a) do local t=inspect(x);table.insert(out,t) end;say(table.concat(out,'\n\n')) end)
button('Equipar copia en maniquí',function()
 local m=mannequin();local hum=m:FindFirstChildOfClass('Humanoid');local items=selectedAccessories();if not hum or #items==0 then error('Selecciona al menos un Accessory.') end
 local copies={};local skipped=0
 for _,a in ipairs(items) do
  local _,wrap=inspect(a)
  if hum.RigType==Enum.HumanoidRigType.R6 and wrap then skipped=skipped+1
  else
   local copy=a:Clone();if copy then
    for _,x in ipairs(copy:GetDescendants()) do if x:IsA('LuaSourceContainer') or x:IsA('Weld') or x:IsA('WeldConstraint') then x:Destroy() end end
    copy:SetAttribute("ZKPreviewCopy",true);table.insert(copies,copy)
   end
  end
 end
 record('Equipar',function() for _,a in ipairs(copies) do hum:AddAccessory(a) end end)
 Selection:Set({m});say('Copias equipadas: '..#copies..' | Ropa en capas omitida en R6: '..skipped..'. Revisa visualmente el ajuste.')
end)
button('Copiar ropa clásica Shirt/Pants/Graphic',function()
 local m=mannequin();local items={}
 for _,x in ipairs(Selection:Get()) do if x:IsA('Shirt') or x:IsA('Pants') or x:IsA('ShirtGraphic') then table.insert(items,x:Clone()) end end
 if #items==0 then error('Selecciona objetos Shirt, Pants o ShirtGraphic.') end
 record('RopaClasica',function() for _,x in ipairs(items) do local old=m:FindFirstChildOfClass(x.ClassName);if old then old:Destroy() end;x.Parent=m end end);say('Ropa clásica copiada.')
end)
label('02B / CAPAS Y AJUSTE')
button('Inspeccionar accesorios equipados',function()
 local m=mannequin();local bodyAttachments={};local targets=0
 for _,x in ipairs(m:GetDescendants()) do
  if not x:FindFirstAncestorOfClass('Accessory') then
   if x:IsA('WrapTarget') then targets=targets+1 end
   if x:IsA('Attachment') and not x:IsA('Bone') then bodyAttachments[x.Name]=true end
  end
 end
 local lines={'WrapTarget del cuerpo: '..targets}
 for _,a in ipairs(m:GetChildren()) do if a:IsA('Accessory') then
  local h=a:FindFirstChild('Handle');local w=h and h:FindFirstChildOfClass('WrapLayer');local matches=0
  if h then for _,x in ipairs(h:GetChildren()) do if x:IsA('Attachment') and not x:IsA('Bone') and bodyAttachments[x.Name] then matches=matches+1 end end end
  local weld=h and h:FindFirstChild('AccessoryWeld');local linked=weld and weld:IsA('Weld') and weld.Part1 and weld.Part1:IsDescendantOf(m)
  local extra='';if w then local ok,t=pcall(function() return ' | orden '..w.Order..' | habilitada '..tostring(w.Enabled) end);if ok then extra=t end end
  table.insert(lines,a.Name..' | '..(w and 'capas' or 'rígido / sin capa')..' | coincidencias '..matches..' | weld '..tostring(not not linked)..extra)
 end end
 table.insert(lines,'Diagnóstico estructural; el ajuste visible y la topología de las jaulas requieren validación oficial.');say(table.concat(lines,'\n'))
end)
local layerOrder=field('Orden de capa (entero 0–20)',34)
button('Cambiar orden en copia seleccionada',function()
 local m=mannequin();local n=tonumber(layerOrder.Text);if not n or n%1~=0 or n<0 or n>20 then error('Orden fuera de rango (0–20)') end
 local wraps={};for _,a in ipairs(selectedAccessories()) do if a:IsDescendantOf(m) and a:GetAttribute('ZKPreviewCopy')==true then local h=a:FindFirstChild('Handle');local w=h and h:FindFirstChildOfClass('WrapLayer');if w then table.insert(wraps,w) end end end
 if #wraps==0 then error('Selecciona una copia de ropa en capas dentro del maniquí ZK.') end
 record('OrdenCapa',function() for _,w in ipairs(wraps) do w.Order=n end end);say('Orden cambiado en '..#wraps..' copias. Originales intactos.')
end)
button('Quitar solamente copias ZK equipadas',function()
 local m=mannequin();local count=0;record('LimpiarCopias',function() for _,a in ipairs(m:GetChildren()) do if a:IsA('Accessory') and a:GetAttribute('ZKPreviewCopy')==true then a:Destroy();count=count+1 end end end);say('Copias retiradas: '..count)
end)
label('03 / PRUEBA DE POSES (no animación oficial)')
local function pose(kind)
 local m=mannequin();record('Pose',function()
  for _,x in ipairs(m:GetDescendants()) do
   if x:IsA('Motor6D') then
    if not originals[x] then originals[x]=x.C0 end
    local rx,rz=0,0;local n=x.Name:gsub(' ',''):lower()
    if kind=='Arms' then if n=='leftshoulder' then rz=math.rad(-65) elseif n=='rightshoulder' then rz=math.rad(65) end
    elseif kind=='Walk' then if n=='lefthip' or n=='rightshoulder' then rx=math.rad(30) elseif n=='righthip' or n=='leftshoulder' then rx=math.rad(-30) end end
    x.C0=originals[x]*CFrame.Angles(rx,0,rz)
   end
  end
 end);say('Pose '..kind..'. Inspección visual; no medición automática de colisiones.')
end
button('Brazos elevados',function() pose('Arms') end)
button('Paso de caminata',function() pose('Walk') end)
button('Restaurar pose',function() pose('Rest') end)
button('Eliminar maniquí de esta sesión',function() local m=mannequin();record('Eliminar',function() m:Destroy() end);preview=nil;originals={};say('Maniquí eliminado.') end)
label('04 / BRIDGE DESDE BLENDER')
local bridge=field('Pega contenido del archivo .zkbridge.json',100)
button('Leer informe de Blender',function()
 if #bridge.Text>250000 then error('Informe demasiado grande') end
 local d=Http:JSONDecode(bridge.Text)
 if type(d)~='table' or (d.schema~='zk.bridge.1' and d.schema~='zk.bridge.2') or type(d.audit_evaluated_mesh)~='table' then error('Formato Bridge inválido') end
 local a=d.audit_evaluated_mesh
 if type(a.triangles)~='number' or type(a.boundary_edges_welded)~='number' then error('Informe incompleto') end
 local lines={'Origen: '..tostring(d.mesh),'Triángulos evaluados: '..a.triangles,'Bordes abiertos evaluados: '..a.boundary_edges_welded,'Prevalidación Blender: '..tostring(a.local_pass)}
 if d.schema=='zk.bridge.2' then
  local b=d.audit_exported_glb;if type(b)~='table' or type(d.sha256)~='string' or #d.sha256~=64 then error('Bridge 2 incompleto') end
  if b.error then table.insert(lines,'GLB sin auditoría compatible: '..tostring(b.error))
  else if type(b.triangulos)~='number' or type(b.bordes_abiertos)~='number' then error('Auditoría GLB incompleta') end
   table.insert(lines,'GLB real: '..b.triangulos..' tris | '..b.bordes_abiertos..' abiertos');table.insert(lines,'Hermeticidad local: '..tostring(b.hermeticidad_local))
  end
  table.insert(lines,'SHA256 declarado: '..d.sha256);table.insert(lines,'Verifica manualmente que el JSON corresponda al GLB importado.')
 end
 table.insert(lines,'No comprueba jaulas, deformación ni publicación. Usa 3D Importer + Avatar Setup.');say(table.concat(lines,'\n'))
end)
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

label('Beta local · No sube ni publica artículos · Validador oficial requerido',52)
toggle.Click:Connect(function() widget.Enabled=not widget.Enabled end)
widget:GetPropertyChangedSignal('Enabled'):Connect(function() toggle:SetActive(widget.Enabled) end)
