"""Cycles selected-to-active PBR lab. Original objects and materials are read-only.
Native execution pending; pure UV preflight independently tested.
"""
import bpy, json, tempfile, shutil, hashlib
from pathlib import Path
from bpy.props import StringProperty
from bpy_extras.io_utils import ExportHelper
from .bake_lab import uv_report
from .glb_audit import auditar


def snapshot(c,o,name):
    dg=c.evaluated_depsgraph_get();ev=o.evaluated_get(dg)
    m=bpy.data.meshes.new_from_object(ev,preserve_all_data_layers=True,depsgraph=dg)
    try:
        obj=bpy.data.objects.new(name,m);c.collection.objects.link(obj);obj.matrix_world=ev.matrix_world.copy();return obj
    except Exception:
        if not m.users:bpy.data.meshes.remove(m)
        raise


def remove_obj(o):
    if o is not None:
        m=o.data;bpy.data.objects.remove(o,do_unlink=True)
        if not m.users:bpy.data.meshes.remove(m)


def select(c,low,high=None):
    for o in list(c.selected_objects):o.select_set(False)
    if high:high.select_set(True)
    low.select_set(True);c.view_layer.objects.active=low


class ZK_OT_bake_lab(bpy.types.Operator,ExportHelper):
    bl_idname='zk.bake_pbr_lab';bl_label='Baking PBR seguro HIGH → LOW';filename_ext='.json'
    filter_glob:StringProperty(default='*.json',options={'HIDDEN'})
    def execute(self,c):
        source_low=c.object;others=[o for o in c.selected_objects if o!=source_low]
        if c.mode!='OBJECT' or not source_low or source_low.type!='MESH' or len(others)!=1 or others[0].type!='MESH':
            self.report({'ERROR'},'Selecciona HIGH y LOW alineados; LOW debe estar activo.');return {'CANCELLED'}
        source_high=others[0];s=c.scene.zk_fashion;engine=c.scene.render.engine;selected=list(c.selected_objects);active=c.view_layer.objects.active
        low=high=mat=None;images=[];stage=final=None;success=False;hidden=[]
        try:
            final=Path(bpy.path.abspath(self.filepath)).with_suffix('');parent=final.parent
            if final.exists():raise ValueError('La carpeta de destino ya existe. Usa otro nombre.')
            if not parent.is_dir():raise ValueError('La carpeta padre debe existir.')
            stage=Path(tempfile.mkdtemp(prefix='.zk_bake_',dir=parent))
            low=snapshot(c,source_low,source_low.name+'_PBR');high=snapshot(c,source_high,source_high.name+'_BAKE_TEMP')
            low.data.calc_loop_triangles();high.data.calc_loop_triangles();uv=low.data.uv_layers.active
            if not uv or len(low.data.uv_layers)!=1:raise ValueError('LOW debe tener exactamente un mapa UV activo.')
            if not 0<len(low.data.loop_triangles)<=s.budget:raise ValueError('LOW vacío o excede el presupuesto de triángulos.')
            if not high.data.loop_triangles:raise ValueError('HIGH vacío.')
            if any(t.area<1e-10 for t in low.data.loop_triangles):raise ValueError('LOW tiene caras degeneradas.')
            uvr=uv_report([[tuple(uv.data[i].uv) for i in t.loops] for t in low.data.loop_triangles],512)
            if uvr['outside'] or uvr['degenerate'] or uvr['overlap_pixels'] or not uvr['covered_pixels_strict']:raise ValueError('UV inválidas o solapadas según el muestreo: '+str(uvr))
            if not high.data.materials or any(m is None or not m.use_nodes for m in high.data.materials):raise ValueError('HIGH necesita materiales con nodos en todas las ranuras.')
            # Only temporary copies participate in bake. Original visibility is restored on exit.
            for o in c.scene.objects:
                if o not in (low,high):hidden.append((o,o.hide_render));o.hide_render=True
            mat=bpy.data.materials.new(low.name+'_Material');mat.use_nodes=True;n=mat.node_tree.nodes;links=mat.node_tree.links;p=n.get('Principled BSDF')
            p.inputs['Metallic'].default_value=s.bake_metallic
            low.data.materials.clear();low.data.materials.append(mat)
            for poly in low.data.polygons:poly.material_index=0
            size=int(s.bake_size);c.scene.render.engine='CYCLES';select(c,low,high)
            report={'schema':'zk.bake.1','source_high':source_high.name,'source_low':source_low.name,'triangles_high':len(high.data.loop_triangles),'triangles_low':len(low.data.loop_triangles),'resolution':size,'uv':uvr,'metallic_constant':s.bake_metallic,'cage_extrusion':s.ray,'max_ray_distance':s.bake_distance,'maps':{},'native_ugc_validated':False,'static_copy':True,'coverage_verified':False}
            nodes={}
            for key,kind,colorspace,extra in [('BaseColor','DIFFUSE','sRGB',{'pass_filter':{'COLOR'}}),('Normal','NORMAL','Non-Color',{'normal_space':'TANGENT','normal_r':'POS_X','normal_g':'POS_Y','normal_b':'POS_Z'}),('Roughness','ROUGHNESS','Non-Color',{})]:
                im=bpy.data.images.new(low.name+'_'+key,width=size,height=size,alpha=False);images.append(im);im.colorspace_settings.name=colorspace
                tex=n.new('ShaderNodeTexImage');tex.image=im;tex.label='ZK · '+key
                for node in n:node.select=False
                tex.select=True;n.active=tex;nodes[key]=tex
                c.view_layer.update()
                result=bpy.ops.object.bake(type=kind,use_selected_to_active=True,cage_extrusion=s.ray,max_ray_distance=s.bake_distance,margin=16,margin_type='EXTEND',use_clear=True,uv_layer=uv.name,**extra)
                if 'FINISHED' not in result:raise RuntimeError('Cycles no completó '+key)
                file=stage/(key+'.png');im.filepath_raw=str(file);im.file_format='PNG';im.save();im.pack()
                if not file.is_file() or file.stat().st_size<100:raise RuntimeError('Mapa vacío: '+key)
                report['maps'][key]={'file':file.name,'sha256':hashlib.sha256(file.read_bytes()).hexdigest(),'bytes':file.stat().st_size}
            links.new(nodes['BaseColor'].outputs['Color'],p.inputs['Base Color']);links.new(nodes['Roughness'].outputs['Color'],p.inputs['Roughness'])
            nm=n.new('ShaderNodeNormalMap');nm.space='TANGENT';nm.uv_map=uv.name;links.new(nodes['Normal'].outputs['Color'],nm.inputs['Color']);links.new(nm.outputs['Normal'],p.inputs['Normal'])
            for i,key in enumerate(nodes):nodes[key].location=(-600,300-i*290)
            nm.location=(-240,-20);p.location=(0,250)
            select(c,low);model=stage/'Modelo_PBR.glb'
            result=bpy.ops.export_scene.gltf(filepath=str(model),export_format='GLB',use_selection=True,export_tangents=True)
            if 'FINISHED' not in result or not model.is_file():raise RuntimeError('Falló exportación GLB.')
            audit=auditar(model);report['export_audit']=audit
            if audit['triangulos']!=report['triangles_low'] or audit['triangulos_degenerados'] or audit['uv_degeneradas'] or audit['uv_fuera_0_1']:raise RuntimeError('GLB difiere de la malla auditada.')
            report['glb_sha256']=hashlib.sha256(model.read_bytes()).hexdigest()
            report['notes']=['No prueba cobertura de rayos ni autointersecciones.','Metallic constante; AO no horneado.','Copia estática evaluada, no conserva armature ni jaulas.','Revisar resultado visual antes de uso.']
            (stage/'Informe_Baking.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
            stage.rename(final);stage=None
            for im,key in zip(images,nodes):im.filepath_raw=str(final/(key+'.png'))
            low['zk_bake_report']=json.dumps(report);s.bake_report=f"{report['triangles_low']} tris · 3 mapas · GLB creado (revisar)";success=True
        except Exception as e:self.report({'ERROR'},str(e));s.bake_report='Falló: '+str(e)
        finally:
            for o,val in hidden:o.hide_render=val
            c.scene.render.engine=engine
            remove_obj(high)
            if not success:
                remove_obj(low)
                if mat and not mat.users:bpy.data.materials.remove(mat)
                for im in images:
                    if not im.users:bpy.data.images.remove(im)
                if stage:shutil.rmtree(stage,ignore_errors=True)
                for o in list(c.selected_objects):o.select_set(False)
                for o in selected:o.select_set(True)
                c.view_layer.objects.active=active
            else:select(c,low)
        if success:self.report({'INFO'},'Baking guardado: '+str(final))
        return {'FINISHED'} if success else {'CANCELLED'}

CLASSES=(ZK_OT_bake_lab,)
