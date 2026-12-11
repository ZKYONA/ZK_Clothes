"""Local candidate packaging. A binary header and hash do not certify FBX content."""
import hashlib, json, os, re, shutil, struct
from pathlib import Path

MAGIC = b'Kaydara FBX Binary  \x00\x1a\x00'

def options():
    return dict(use_selection=True, object_types={'ARMATURE','MESH','EMPTY'},
                apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS',
                axis_forward='-Z', axis_up='Y', add_leaf_bones=False,
                bake_anim=False, use_mesh_modifiers=False, path_mode='COPY',
                embed_textures=True, use_armature_deform_only=False)

def candidate_names(name):
    if not isinstance(name,str) or not name or len((name+'_OuterCage').encode('utf8'))>63:
        raise ValueError('Nombre de prenda inválido o demasiado largo')
    return [name+'_InnerCage',name+'_OuterCage']

def binary_info(path):
    p=Path(path)
    with p.open('rb') as f:
        h=f.read(len(MAGIC)+4)
        if len(h)!=len(MAGIC)+4 or not h.startswith(MAGIC):raise ValueError('Cabecera FBX binaria no válida')
        version=struct.unpack('<I',h[-4:])[0]
        if not 7000<=version<=8000 or p.stat().st_size<64:raise ValueError('Archivo FBX truncado o versión inesperada')
        f.seek(0); digest=hashlib.sha256()
        for chunk in iter(lambda:f.read(1024*1024),b''):digest.update(chunk)
    return {'bytes':p.stat().st_size,'sha256':digest.hexdigest(),'fbx_version':version}

def package(destination,writer,report):
    """Create a new directory exclusively; clean it on failure, never overwrite.
    writer(path, options) must raise on failure. No validation beyond header/hash.
    """
    dest=Path(destination)
    if not dest.name or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,79}',dest.name):raise ValueError('Nombre de paquete: letras ASCII, números, guiones y guiones bajos')
    dest.mkdir(exist_ok=False)
    try:
        f=dest/'Accessory.fbx'; opts=options();writer(str(f),opts)
        info=binary_info(f)
        manifest={**report,'schema':'zk.fbx.package.1','status':'EXPORTED_CANDIDATE','official_validation':False,'native_roundtrip_verified':False,'file':f.name,'file_info':info,'settings':{k:sorted(v) if isinstance(v,set) else v for k,v in opts.items()}}
        (dest/'ZK_Exportacion.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False,allow_nan=False),encoding='utf8')
        return manifest
    except BaseException:
        shutil.rmtree(dest)
        raise
