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
