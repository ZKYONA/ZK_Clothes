"""One entry point for reusable designs, editable sketches, and isolated images."""
import bpy,json
from pathlib import Path
from .templates import TEMPLATES,pattern,build_template,suggest,rank_shapes
from .garment_ui import source,create
from .glb_audit import auditar
ASSET_DIR=Path(__file__).parent/'assets'
ASSETS={r['key']:r for r in json.loads((ASSET_DIR/'catalog.json').read_text(encoding='utf-8'))}

def settings_for(c,t):
    s=c.scene.zk_fashion;s.fabric=t['fabric'];s.loft_depth=t['depth']*s.template_depth;s.loft_expected=t['expected'];s.loft_back=.85
    return s

def new_curve(c,p,opens,t,key,location=None):
    from . import choose
    name='ZK · '+t['label'];curve=bpy.data.curves.new(name,'CURVE');curve.dimensions='3D';sp=curve.splines.new('POLY');sp.points.add(len(p)-1);sp.use_cyclic_u=True
    for i,(pt,(x,z)) in enumerate(zip(sp.points,p)):
        pt.co=(x,0,z,1);pt.select=i in opens or (i-1)%len(p) in opens
    obj=bpy.data.objects.new(name+' · patrón',curve);c.collection.objects.link(obj);obj.location=c.scene.cursor.location if location is None else location;obj['zk_loft_open']=json.dumps({'count':len(p),'edges':sorted(opens)});obj['zk_template_key']=key;choose(c,obj);return obj

class ZK_OT_template_pattern(bpy.types.Operator):
    bl_idname='zk.template_pattern';bl_label='Abrir patrón editable';bl_options={'REGISTER','UNDO'}
    def execute(self,c):
        try:
            if c.mode!='OBJECT':raise ValueError('Usa Object Mode.')
            s=c.scene.zk_fashion;k=s.template_key;p,o,t=pattern(k,s.template_width,s.template_length);settings_for(c,t);new_curve(c,p,o,t,k);s.template_report=f"{t['label']} · {t['expected']} aberturas · Tab para editar";return {'FINISHED'}
        except Exception as e:self.report({'ERROR'},str(e));return {'CANCELLED'}

class ZK_OT_template_model(bpy.types.Operator):
    bl_idname='zk.template_model';bl_label='Crear base 3D de plantilla';bl_options={'REGISTER','UNDO'}
    def execute(self,c):
        try:
            if c.mode!='OBJECT':raise ValueError('Usa Object Mode.')
            s=c.scene.zk_fashion;k=s.template_key;t=TEMPLATES[k];p,o,_=pattern(k,s.template_width,s.template_length);d=build_template(k,s.template_width,s.template_length,s.template_depth,s.thickness,s.sketch_density,s.budget);settings_for(c,t)
            # Keep an editable pattern source; mesh is a separate object at the cursor.
            curve=new_curve(c,p,o,t,k);obj=create(c,d,'ZK · '+t['label']);obj.location=c.scene.cursor.location;obj['zk_template_key']=k;obj['zk_template_pattern']=curve.name;curve.hide_set(True)
            mat=obj.data.materials[0];bsdf=mat.node_tree.nodes.get('Principled BSDF');bsdf.inputs['Base Color'].default_value=(*t['color'],1)
            s.template_report=f"{t['label']} · {d['report']['triangles']} tris · patrón conservado (Outliner)";return {'FINISHED'}
        except Exception as e:self.report({'ERROR'},str(e));return {'CANCELLED'}

class ZK_OT_sketch_to_curve(bpy.types.Operator):
    bl_idname='zk.sketch_to_curve';bl_label='Dibujo guardado → contorno editable';bl_options={'REGISTER','UNDO'}
    def execute(self,c):
        try:
            obj=c.object
            if c.mode!='OBJECT' or obj is None or 'zk_sketch' not in obj:raise ValueError('Selecciona una malla creada con Dibujo a polígonos.')
            from .sketch import validate
            d=json.loads(obj['zk_sketch']);p,_=validate(d['points']);opens=set(d['open_edges']);plane=float(d['plane'])
            if any(type(i)!=int or not 0<=i<len(p) for i in opens):raise ValueError('Aberturas inválidas.')
            # Stored sketch coordinates are world-space at creation, not the transformed mesh.
            o=new_curve(c,p,opens,{'label':'Dibujo recuperado'},'',(0,plane,0));o['zk_draw_source']=obj.name
            c.scene.zk_fashion.loft_expected=0;c.scene.zk_fashion.template_report='Contorno original recuperado. Revisa aberturas y genera volumen.';return {'FINISHED'}
        except Exception as e:self.report({'ERROR'},str(e));return {'CANCELLED'}

class ZK_OT_suggest_openings(bpy.types.Operator):
    bl_idname='zk.suggest_openings';bl_label='Sugerir aberturas desde plantilla';bl_options={'REGISTER','UNDO'}
    def execute(self,c):
        try:
            obj,sp,p,_=source(c);s=c.scene.zk_fashion;k=s.template_key;opens,r=suggest(p,k)
            # Only mark vertices for review; do not overwrite the confirmed edge list.
            n=len(p)
            for i,pt in enumerate(sp.points):pt.select=i in opens or (i-1)%n in opens
            obj['zk_suggested_open']=json.dumps({'count':n,'edges':sorted(opens),'template':k,'points':p})
            s.template_report=f"Sugerencia IoU {r['iou']:.0%} · revisa en Tab y guarda aberturas";return {'FINISHED'}
        except Exception as e:self.report({'ERROR'},str(e));return {'CANCELLED'}

class ZK_OT_accept_openings(bpy.types.Operator):
    bl_idname='zk.accept_suggested_openings';bl_label='Confirmar sugerencia exacta';bl_options={'REGISTER','UNDO'}
    def execute(self,c):
        try:
            obj,sp,p,_=source(c);d=json.loads(obj.get('zk_suggested_open','{}'))
            if d.get('count')!=len(p) or any(abs(a-b)>1e-7 for q,r in zip(p,d.get('points',[])) for a,b in zip(q,r)) or len(d.get('points',[]))!=len(p):raise ValueError('El contorno cambió; repite la sugerencia.')
            obj['zk_loft_open']=json.dumps({'count':len(p),'edges':d['edges']});c.scene.zk_fashion.loft_expected=TEMPLATES[d['template']]['expected'];c.scene.zk_fashion.template_report='Aberturas confirmadas. Genera volumen y revisa el ajuste.';return {'FINISHED'}
        except Exception as e:self.report({'ERROR'},str(e));return {'CANCELLED'}

class ZK_OT_asset_template(bpy.types.Operator):
    bl_idname='zk.asset_template';bl_label='Importar modelo base GLB';bl_options={'REGISTER','UNDO'}
    def execute(self,c):
        try:
            if c.mode!='OBJECT':raise ValueError('Usa Object Mode.')
            s=c.scene.zk_fashion;r=ASSETS[s.asset_key];path=ASSET_DIR/r['file'];a=auditar(path)
            if not a['hermeticidad_local'] or a['uv_degeneradas'] or not a['limite_4000']:raise ValueError('El archivo no supera el control local.')
            before=set(bpy.data.objects);res=bpy.ops.import_scene.gltf(filepath=str(path))
            if 'FINISHED' not in res:raise ValueError('Importación GLB cancelada.')
            new=[o for o in bpy.data.objects if o not in before];meshes=[o for o in new if o.type=='MESH']
            for obj in meshes:obj['zk_library_source']=r['source'];obj['zk_library_audit']=json.dumps(a)
            s.template_report=f"{r['label']} · {a['triangulos']} tris · {'PBR PNG' if a['texturas_png_dimensiones'] else 'sin texturas'} · revisa ajuste";self.report({'INFO'},s.template_report);return {'FINISHED'}
        except Exception as e:self.report({'ERROR'},str(e));return {'CANCELLED'}

class ZK_OT_rank_shapes(bpy.types.Operator):
    bl_idname='zk.rank_shapes';bl_label='Comparar 3 plantillas similares';bl_options={'REGISTER','UNDO'}
    def execute(self,c):
        try:
            obj,sp,p,_=source(c);scores=rank_shapes(p);obj['zk_shape_candidates']=json.dumps(scores)
            msg=' / '.join(f"{r['label']} {r['iou']:.0%}" for r in scores)
            c.scene.zk_fashion.template_report=msg;c.scene.zk_fashion.trace_report=msg
            self.report({'INFO'},msg+' · similitud de silueta, no clasificación IA');return {'FINISHED'}
        except Exception as e:self.report({'ERROR'},str(e));return {'CANCELLED'}

CLASSES=(ZK_OT_rank_shapes,ZK_OT_template_pattern,ZK_OT_template_model,ZK_OT_sketch_to_curve,ZK_OT_suggest_openings,ZK_OT_accept_openings,ZK_OT_asset_template)
