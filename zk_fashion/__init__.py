bl_info = {'name':'ZK Fashion Studio','author':'ZK Studio','version':(0,37,0),'blender':(4,2,0),'location':'View3D > Sidebar > ZK Fashion','description':'Confección, materiales y preparación de accesorios Roblox','category':'3D View'}
import bpy, bmesh, json, math, os, hashlib
from pathlib import Path
from bpy.props import FloatProperty, EnumProperty, StringProperty, IntProperty, PointerProperty, BoolProperty
from bpy_extras.io_utils import ImportHelper, ExportHelper
from .core import skirt_panels
from .tailoring import top_panels, stitch, closed_shell
from .glb_audit import auditar as audit_glb
from .draw_ui import CLASSES as SKETCH_CLASSES
from .surface_ui import CLASSES as SURFACE_CLASSES
from .assembly_ui import CLASSES as ASSEMBLY_CLASSES
from .atelier_ui import CLASSES as ATELIER_CLASSES
from .trims_ui import CLASSES as TRIM_CLASSES
from .folds_ui import CLASSES as FOLD_CLASSES
from .bake_ui import CLASSES as BAKE_CLASSES
from .image_ui import CLASSES as IMAGE_CLASSES
from .garment_ui import CLASSES as GARMENT_CLASSES
from .template_ui import CLASSES as TEMPLATE_CLASSES,ASSETS
from .templates import TEMPLATES
from .fabric_ui import CLASSES as FABRIC_CLASSES,FABRICS

from .silhouette_ui import CLASSES as SILHOUETTE_CLASSES
from .finish_ui import CLASSES as FINISH_CLASSES
from .tear_ui import CLASSES as TEAR_CLASSES
from .multiview_ui import CLASSES as MULTIVIEW_CLASSES
from bpy.props import FloatVectorProperty
from .gallery import CATEGORIES
from .gallery_ui import CLASSES as GALLERY_CLASSES,draw_gallery,reset_page,release

from .intersections_ui import CLASSES as CONTACT_CLASSES
from .fit_ui import CLASSES as FIT_CLASSES
from .landmark_fit_ui import CLASSES as LANDMARK_CLASSES
from .skinning_ui import CLASSES as SKIN_CLASSES
from .weight_refine_ui import CLASSES as WEIGHT_REFINE_CLASSES
from .pose_audit_ui import CLASSES as POSE_CLASSES
from .caging_ui import CLASSES as CAGE_CLASSES
from .clearance_ui import CLASSES as CLEARANCE_CLASSES
from .clearance_repair_ui import CLASSES as CLEARANCE_REPAIR_CLASSES
from .preparation_ui import CLASSES as PREP_CLASSES
from .fbx_ui import CLASSES as FBX_CLASSES

class ZKSettings(bpy.types.PropertyGroup):
    fbx_report: StringProperty(default="Exportación de candidato; validación externa pendiente.")
    prep_fit: BoolProperty(name="Incluir ajuste corporal",default=False)
    prep_report: StringProperty(default="Candidato local; no exporta automáticamente.")
    clearance_body: PointerProperty(name="Cuerpo cerrado",type=bpy.types.Object)
    clearance_inner: PointerProperty(name="Jaula interna",type=bpy.types.Object)
    clearance_outer: PointerProperty(name="Jaula externa",type=bpy.types.Object)
    clearance_tolerance: FloatProperty(name="Tolerancia (% diagonal)",default=.001,min=.0001,max=1,precision=4)
    clearance_repair_move: FloatProperty(name="Desplazamiento máx. (% cuerpo)",default=3,min=.1,max=10)
    clearance_repair_ratio: FloatProperty(name="Relación máx. de arista",default=1.5,min=1.01,max=3)
    clearance_report: StringProperty(default="Auditoría de muestras en la pose actual.")
    cage_source: PointerProperty(name="Plantilla de jaula",type=bpy.types.Object)
    cage_confirm: BoolProperty(name="He verificado la plantilla",default=False)
    cage_margin: FloatProperty(name="Holgura (% diagonal)",default=.3,min=.05,max=3)
    cage_move: FloatProperty(name="Desplazamiento máximo (%)",default=12,min=1,max=30)
    cage_inner_tol: FloatProperty(name="Tolerancia interna (%)",default=.3,min=0,max=3)
    cage_report: StringProperty(default="Plantilla cerrada oficial, alineada; candidato experimental.")
    weight_iterations: IntProperty(name='Iteraciones',default=5,min=1,max=20)
    weight_strength: FloatProperty(name='Intensidad',default=.35,min=.01,max=1)
    weight_change: FloatProperty(name='Cambio máximo de peso',default=.35,min=0,max=1)
    weight_protect_selected: BoolProperty(name='Proteger vértices seleccionados',default=False)
    weight_report: StringProperty(default='Suavizado conservador: requiere auditoría de poses posterior.')
    skin_source: PointerProperty(name='Cuerpo con pesos',type=bpy.types.Object)
    skin_distance: FloatProperty(name='Radio máximo (% diagonal)',default=15,min=1,max=100)
    skin_loss: FloatProperty(name='Pérdida máxima de pesos (%)',default=25,min=0,max=50)
    pose_use_range: BoolProperty(name='Auditar rango de animación',default=False)
    pose_start: IntProperty(name='Inicio',default=1,min=-10000,max=10000)
    pose_end: IntProperty(name='Fin',default=30,min=-10000,max=10000)
    pose_step: IntProperty(name='Intervalo',default=5,min=1,max=10000)
    pose_stretch: FloatProperty(name='Estiramiento máx. (factor)',default=1.5,min=1.01,max=10)
    pose_compression: FloatProperty(name='Compresión mín. (factor)',default=.5,min=.01,max=.99)
    pose_report: StringProperty(default='Activa Pose Position y selecciona una prenda riggeada.')
    skin_report: StringProperty(default='Prenda alineada; referencia con Armature en Rest Position.')
    fit_source: PointerProperty(name='Cuerpo origen',type=bpy.types.Object)
    fit_target: PointerProperty(name='Cuerpo destino',type=bpy.types.Object)
    fit_distance: FloatProperty(name='Radio máximo (% diagonal)',default=20,min=1,max=100)
    fit_edge_limit: FloatProperty(name='Cambio máximo de arista ×',default=2,min=1.1,max=5)
    fit_scale_normal: BoolProperty(name='Escalar separación con superficie',default=False)
    fit_landmark_coverage: FloatProperty(name="Cobertura de marcadores (% diagonal)",default=65,min=10,max=100)
    fit_report: StringProperty(default='Referencias alineadas y con los mismos índices; prenda activa.')
    contact_filter: EnumProperty(name='Prioridad de selección',items=[('ALL','Todos los contactos',''),('same_shell_transverse','Cruce transversal: misma pieza',''),('between_shells_transverse','Cruce transversal: piezas distintas',''),('same_shell_other','Otros contactos: misma pieza',''),('between_shells_other','Otros contactos: piezas distintas','')],default='same_shell_transverse')
    repair_max_move: FloatProperty(name="Desplazamiento máximo (%)",default=1.5,min=0.1,max=3.0,description="Porcentaje de la dimensión máxima local de la prenda")
    contact_report: StringProperty(default="Malla base · no comprueba deformación ni pares vecinos.")
    workflow: EnumProperty(name='Taller',items=[('LIB','Biblioteca',''),('DRAW','Dibujo',''),('IMAGE','Imagen',''),('SEW','Confección',''),('DETAIL','Escultura',''),('FINISH','Materiales',''),('FIT','Ajuste',''),('EXPORT','Exportar','')],default='LIB')
    gallery_search: StringProperty(name='Buscar',update=reset_page)
    gallery_category: EnumProperty(name='Categoría',items=[(k,v,'') for k,v in CATEGORIES],default='ALL',update=reset_page)
    gallery_kind: EnumProperty(name='Tipo',items=[('ALL','Todo',''),('PATTERN','Patrones',''),('MODEL','Modelos','')],default='ALL',update=reset_page)
    gallery_page: IntProperty(default=0,min=0)
    gallery_selected: StringProperty(default='')
    mv_depth: FloatProperty(name="Profundidad lateral máxima",default=.72,min=.08,max=3)
    mv_blend: FloatProperty(name="Influencia del lateral",default=1,min=0,max=1)
    mv_report: StringProperty(default="Dos curvas XZ: lateral primero, frente activo al final.")
    tear_gap: FloatProperty(name="Separación máxima interior", default=.10,min=.001,max=.4,precision=3)
    tear_report: StringProperty(default="Selecciona dos parches correspondientes en la tela triangulada.")
    finish_kind: EnumProperty(name='Acabado',items=[('PRINT','Estampado PNG',''),('THREAD','Bordado / hilo',''),('WEAR','Desgaste / fibras',''),('PAINT','Pincel de color','')],default='PRINT')
    finish_decal: StringProperty(name='Imagen PNG RGBA (opcional)',subtype='FILE_PATH')
    finish_size: FloatProperty(name='Ancho UV',default=.12,min=.01,max=.8)
    finish_aspect: FloatProperty(name='Alto del estampado ×',default=1,min=.1,max=10)
    finish_opacity: FloatProperty(name='Opacidad',default=.9,min=0,max=1)
    finish_angle: FloatProperty(name='Rotación °',default=0,min=-180,max=180)
    finish_color: FloatVectorProperty(name='Color / tinte',subtype='COLOR',size=3,default=(1,1,1),min=0,max=1)
    finish_pbr: BoolProperty(name='Relieve PBR (Normal + ORM)',default=False)
    finish_relief_strength: FloatProperty(name='Intensidad del relieve',default=.8,min=0,max=2)
    finish_report: StringProperty(default='Selecciona una prenda PBR con UV.')
    silhouette_style: EnumProperty(name="Corte",items=[("STACK","Stacked / pliegues",""),("WIDE","Wide leg",""),("TAPER","Taper / jogger"," ")],default="STACK")
    silhouette_strength: FloatProperty(name="Intensidad",default=1,min=0,max=1.5)
    silhouette_report: StringProperty(default="Pantalón orientado Z local arriba; original intacto.")
    fabric_image_key: EnumProperty(name="Acabado textil",items=[(k,k,"Mapas UV PBR incluidos") for k in FABRICS],default="Cotton")
    fabric_normal_strength: FloatProperty(name="Intensidad normal",default=1,min=0,max=2)
    fabric_image_report: StringProperty(default="Selecciona una malla con UV. Se crea una copia.")
    template_key: EnumProperty(name="Patrón",items=[(k,v["label"],v["category"]) for k,v in TEMPLATES.items()],default="oversize")
    asset_key: EnumProperty(name="Modelo base",items=[(k,v["label"],v["category"]) for k,v in ASSETS.items()],default="Signature")
    template_width: FloatProperty(name="Ancho ×",default=1,min=.6,max=1.5)
    template_length: FloatProperty(name="Largo ×",default=1,min=.6,max=1.5)
    template_depth: FloatProperty(name="Volumen ×",default=1,min=.6,max=1.5)
    template_report: StringProperty(default="Elige un método de creación.")
    fabric: EnumProperty(name='Tejido',items=[('COTTON','Algodón',''),('DENIM','Denim',''),('SATIN','Satén',''),('LEATHER','Cuero','')])
    thickness: FloatProperty(name='Grosor',default=.012,min=.001,max=.08,precision=3)
    waist: FloatProperty(name='Ancho cintura/panel',default=1.35,min=.3,max=4)
    hem: FloatProperty(name='Ancho bajo/panel',default=2.2,min=.3,max=5)
    length: FloatProperty(name='Largo',default=1.1,min=.2,max=3)
    depth: FloatProperty(name='Separación panel',default=.48,min=.15,max=2)
    height: FloatProperty(name='Altura cintura',default=2,min=.2,max=6)
    top_style: EnumProperty(name='Corte superior',items=[('HOODIE','Sudadera base (sin capucha)',''),('TEE','Polera oversize',''),('BOMBER','Bomber base (sin cierre)','')],default='HOODIE')
    top_width: FloatProperty(name='Ancho torso',default=1.8,min=.8,max=3)
    top_length: FloatProperty(name='Largo torso',default=1.35,min=.65,max=2.4)
    top_depth: FloatProperty(name='Separación inicial',default=.40,min=.15,max=.9)
    top_height: FloatProperty(name='Altura hombro',default=3.5,min=1,max=6)
    sleeve: FloatProperty(name='Largo manga',default=.85,min=.25,max=1.8)
    cuff: FloatProperty(name='Alto panel puño',default=.42,min=.15,max=.8)
    neck: FloatProperty(name='Semiancho cuello',default=.38,min=.15,max=.8)
    seam_gap: FloatProperty(name='Tolerancia costura',default=.08,min=.005,max=.25,precision=3)
    sketch_density: IntProperty(name="Densidad",default=1,min=0,max=3)
    sketch_pair: BoolProperty(name="Frente + espalda cosidos",default=False)
    sketch_depth: FloatProperty(name="Separación respecto al cursor",default=.45,min=.05,max=2)
    surface_clearance: FloatProperty(name="Holgura sobre cuerpo",default=.035,min=.002,max=.5,precision=3)
    surface_angle: FloatProperty(name="Ángulo máximo",default=55,min=10,max=80)
    surface_tolerance: FloatProperty(name="Tolerancia proyección",default=.025,min=.001,max=.25,precision=3)
    curve_samples: IntProperty(name="Muestras por curva",default=3,min=1,max=12)
    quad_limit: IntProperty(name="Límite triángulos copia",default=120000,min=100,max=300000)
    stitch_spacing: FloatProperty(name="Separación puntadas",default=.07,min=.005,max=.5)
    stitch_length: FloatProperty(name="Largo puntada",default=.04,min=.001,max=.4)
    stitch_offset: FloatProperty(name="Holgura hilo",default=.006,min=.001,max=.05,precision=3)
    stitch_radius: FloatProperty(name="Radio hilo",default=.003,min=.001,max=.025,precision=3)
    trim_kind: EnumProperty(name="Detalle",items=[("ZIP","Cremallera",""),("CORD","Cordón",""),("BUTTON","Botones","")],default="ZIP")
    trim_width: FloatProperty(name="Ancho",default=.065,min=.008,max=.3,precision=3)
    trim_pitch: FloatProperty(name="Paso dientes",default=.045,min=.004,max=.3,precision=3)
    trim_clearance: FloatProperty(name="Holgura",default=.012,min=.001,max=.1,precision=3)
    fold_kind: EnumProperty(name="Perfil de pliegue",items=[("PINCH","Pinzado",""),("RIDGE","Lomo",""),("VALLEY","Hendidura",""),("RIPPLE","Ondulación","")],default="PINCH")
    fold_radius: FloatProperty(name="Radio",default=.18,min=.005,max=10,precision=3)
    fold_depth: FloatProperty(name="Relieve",default=.04,min=.001,max=1,precision=3)
    fold_protect: BoolProperty(name="Proteger bordes abiertos",default=True)
    fold_report: StringProperty(default="Selecciona una línea de aristas interiores.")
    bake_size: EnumProperty(name="Normal map",items=[("1024","1K",""),("2048","2K","")],default="2048")
    ray: FloatProperty(name="Extrusión baking",default=.04,min=.001,max=.5,precision=3)
    bake_distance: FloatProperty(name="Distancia máxima de rayos",default=.12,min=.002,max=2,precision=3)
    bake_metallic: FloatProperty(name="Metalicidad constante",default=0,min=0,max=1)
    bake_report: StringProperty(default="Selecciona HIGH y LOW alineados (LOW activo).")
    trace_mode: EnumProperty(name="Máscara",items=[("ALPHA","PNG transparente",""),("DARK","Silueta oscura",""),("LIGHT","Silueta clara",""),("BACKGROUND","Foto: fondo uniforme",""),("ADAPTIVE","Foto: fondo con gradiente","Fondo aislado con iluminación suave; revisar máscara")],default="ALPHA")
    trace_threshold: FloatProperty(name="Umbral (lineal)",default=.5,min=.01,max=.99)
    trace_bg_tolerance: FloatProperty(name="Distancia RGB de fondo",default=.16,min=.02,max=.45,precision=3)
    trace_mask_preview: BoolProperty(name="Guardar máscara en proyecto",default=True)
    trace_points: IntProperty(name="Máximo de puntos",default=48,min=8,max=96)
    trace_tolerance: FloatProperty(name="Tolerancia píxeles",default=1.25,min=.1,max=8)
    trace_width: FloatProperty(name="Ancho de patrón",default=2.4,min=.05,max=10)
    trace_largest: BoolProperty(name="Conservar solo isla mayor",default=False)
    trace_report: StringProperty(default="Usa una silueta aislada sin huecos.")
    loft_depth: FloatProperty(name="Profundidad máxima",default=.36,min=.01,max=3)
    loft_back: FloatProperty(name="Proporción espalda",default=.85,min=.5,max=1.5)
    loft_expected: IntProperty(name="Aberturas esperadas (0 = libre)",default=4,min=0,max=12)
    loft_report: StringProperty(default="Marca aberturas del contorno.")
    budget: IntProperty(name='Presupuesto triángulos',default=4000,min=100,max=200000)
    report: StringProperty(default='Selecciona una malla y ejecuta la auditoría.')

def active_mesh(c):
    return c.object if c.object and c.object.type=='MESH' and c.object.mode=='OBJECT' else None

def choose(c,o):
    for s in list(c.selected_objects):s.select_set(False)
    o.select_set(True); c.view_layer.objects.active=o

def material(kind):
    rough,scale,bump,sheen,col={'COTTON':(.77,180,.11,.32,(.20,.025,.037,1)), 'DENIM':(.78,240,.18,.18,(.035,.085,.18,1)), 'SATIN':(.28,140,.045,.55,(.09,.12,.19,1)), 'LEATHER':(.43,95,.22,.06,(.075,.031,.017,1))}[kind]
    m=bpy.data.materials.new('ZK · '+kind);m.use_nodes=True;n=m.node_tree.nodes;l=m.node_tree.links
    p=n.get('Principled BSDF');p.inputs['Base Color'].default_value=col;p.inputs['Roughness'].default_value=rough;p.inputs['Sheen Weight'].default_value=sheen
    tex=n.new('ShaderNodeTexNoise');tex.inputs['Scale'].default_value=scale;tex.inputs['Detail'].default_value=2;tex.location=(-450,80)
    tc=n.new('ShaderNodeTexCoord');tc.location=(-680,80);l.new(tc.outputs['Generated'],tex.inputs['Vector'])
    b=n.new('ShaderNodeBump');b.inputs['Strength'].default_value=bump;b.inputs['Distance'].default_value=.015;b.location=(-180,-100);l.new(tex.outputs['Fac'],b.inputs['Height']);l.new(b.outputs['Normal'],p.inputs['Normal']);p.location=(80,80)
    return m

def cloth(o,kind,pin='',sew=False):
    mod=o.modifiers.new('ZK · Cloth (native)','CLOTH');s=mod.settings
    mass,tension,bending={'COTTON':(.28,18,.35),'DENIM':(.55,35,1.3),'SATIN':(.16,12,.06),'LEATHER':(.70,45,2.5)}[kind]
    s.quality=10;s.mass=mass;s.tension_stiffness=tension;s.compression_stiffness=tension;s.shear_stiffness=tension*.65;s.bending_stiffness=bending
    if pin:s.vertex_group_mass=pin
    s.use_sewing_springs=sew
    if sew:s.sewing_force_max=8
    mod.collision_settings.use_collision=True;mod.collision_settings.use_self_collision=True
    mod.collision_settings.distance_min=.012;mod.collision_settings.self_distance_min=.008
    mod.point_cache.frame_start=1;mod.point_cache.frame_end=120
    return mod

class ZK_OT_skirt(bpy.types.Operator):
    bl_idname='zk.skirt';bl_label='Crear patrón de falda cosido';bl_options={'REGISTER','UNDO'}
    def execute(self,c):
        s=c.scene.zk_fashion;v,e,f,pins,uv=skirt_panels(s.waist,s.hem,s.length,s.depth,height=s.height)
        me=bpy.data.meshes.new('ZK_Paneles');me.from_pydata(v,e,f);me.update();o=bpy.data.objects.new('ZK_Falda_Patrones',me);c.collection.objects.link(o)
        layer=me.uv_layers.new(name='UVMap')
        for loop in me.loops:layer.data[loop.index].uv=uv[loop.vertex_index]
        g=o.vertex_groups.new(name='ZK_Pin');g.add(pins,1,'REPLACE');o.data.materials.append(material(s.fabric));cloth(o,s.fabric,g.name,True)
        c.scene.frame_set(1);choose(c,o);self.report({'INFO'},'Patrones creados. Añade un cuerpo con colisión y reproduce 1–120.');return {'FINISHED'}

def make_pattern(c,name,v,e,f,pins,uv):
    me=bpy.data.meshes.new(name);me.from_pydata(v,e,f);me.update();o=bpy.data.objects.new(name,me);c.collection.objects.link(o)
    layer=me.uv_layers.new(name='UVMap')
    for loop in me.loops:layer.data[loop.index].uv=uv[loop.vertex_index]
    g=o.vertex_groups.new(name='ZK_Pin');g.add(pins,1,'REPLACE');o.data.materials.append(material(c.scene.zk_fashion.fabric));cloth(o,c.scene.zk_fashion.fabric,g.name,True)
    c.scene.frame_set(1);choose(c,o);return o

class ZK_OT_top(bpy.types.Operator):
    bl_idname='zk.top';bl_label='Crear 6 paneles de prenda superior';bl_options={'REGISTER','UNDO'}
    def execute(self,c):
        s=c.scene.zk_fashion
        try:v,e,f,p,u,panels=top_panels(s.top_width,s.top_length,s.top_depth,s.sleeve,s.cuff,s.neck,s.top_style,height=s.top_height)
        except ValueError as ex:self.report({'ERROR'},str(ex));return {'CANCELLED'}
        o=make_pattern(c,'ZK_'+s.top_style+'_Paneles',v,e,f,p,u);o['zk_pattern']='top6';o['zk_panels']=json.dumps(panels,ensure_ascii=False);o['zk_seams']=json.dumps(e)
        self.report({'INFO'},'6 paneles + costuras. Añade cuerpo con colisión, simula y después cierra las costuras.');return {'FINISHED'}

class ZK_OT_stitch(bpy.types.Operator):
    bl_idname='zk.stitch_shell';bl_label='Coser y crear copia cerrada del fotograma';bl_options={'REGISTER','UNDO'}
    def execute(self,c):
        o=active_mesh(c);s=c.scene.zk_fashion
        if not o or o.get('zk_pattern')!='top6' or len(o.modifiers)!=1 or o.modifiers[0].type!='CLOTH':
            self.report({'ERROR'},'Selecciona los paneles originales ZK con solo Cloth, sin cambiar su topología.');return {'CANCELLED'}
        dg=c.evaluated_depsgraph_get();ev=o.evaluated_get(dg);me=ev.to_mesh()
        try:
            f=[tuple(p.vertices) for p in o.data.polygons];ef=[tuple(p.vertices) for p in me.polygons]
            if len(me.vertices)!=len(o.data.vertices) or f!=ef or not o.data.uv_layers.active:raise ValueError('Topología/UV alterada; conserva los paneles originales.')
            seams=[tuple(e) for e in json.loads(o['zk_seams'])];uv=[tuple(tuple(o.data.uv_layers.active.data[i].uv) for i in p.loop_indices) for p in o.data.polygons]
            v=[tuple(x.co) for x in me.vertices];vs,fs,r=stitch(v,f,seams,s.seam_gap)
            if r['boundary_loops']!=4:raise ValueError('Esperadas cuatro aberturas: cuello, bajo y dos puños.')
            vv,ff,uu,report=closed_shell(vs,fs,uv,s.thickness)
            if report['triangles']>s.budget:raise ValueError('Copia excede presupuesto de triángulos.')
        except Exception as ex:self.report({'ERROR'},str(ex));return {'CANCELLED'}
        finally:ev.to_mesh_clear()
        mesh=bpy.data.meshes.new(o.name+'_Cerrado');mesh.from_pydata(vv,[],ff);mesh.update();new=bpy.data.objects.new(o.name+'_Cerrado',mesh);c.collection.objects.link(new);new.matrix_world=o.matrix_world.copy()
        layer=mesh.uv_layers.new(name='UVMap')
        for poly,coords in zip(mesh.polygons,uu):
            for i,coord in zip(poly.loop_indices,coords):layer.data[i].uv=coord
        for mat in o.data.materials:mesh.materials.append(mat)
        for p in mesh.polygons:p.use_smooth=True
        new['zk_seam_report']=json.dumps({**r,**report});choose(c,new)
        self.report({'INFO'},f"Copia cerrada: {report['triangles']} tris. Original conservado; falta revisar colisiones, rig y baking.");return {'FINISHED'}

class ZK_OT_cloth(bpy.types.Operator):
    bl_idname='zk.cloth';bl_label='Añadir física a prenda seleccionada';bl_options={'REGISTER','UNDO'}
    def execute(self,c):
        o=active_mesh(c)
        if not o or not o.data.vertices or any(m.type=='CLOTH' for m in o.modifiers):self.report({'ERROR'},'Selecciona una malla sin Cloth.');return {'CANCELLED'}
        z=[v.co.z for v in o.data.vertices];span=max(z)-min(z)
        if span<=1e-6:self.report({'ERROR'},'La malla no tiene altura local Z.');return {'CANCELLED'}
        # Pin the top band, appropriate for skirts/capes; edit weights for tops.
        g=o.vertex_groups.new(name='ZK_Pin');g.add([i for i,x in enumerate(z) if x>=max(z)-span*.07],1,'REPLACE');cloth(o,c.scene.zk_fashion.fabric,g.name);c.scene.frame_set(1);return {'FINISHED'}

class ZK_OT_collision(bpy.types.Operator):
    bl_idname='zk.collision';bl_label='Cuerpo seleccionado: activar colisión';bl_options={'REGISTER','UNDO'}
    def execute(self,c):
        objs=[o for o in c.selected_objects if o.type=='MESH' and o.mode=='OBJECT' and not any(m.type=='CLOTH' for m in o.modifiers)]
        if not objs:self.report({'ERROR'},'Selecciona las mallas del maniquí, no la tela.');return {'CANCELLED'}
        for o in objs:
            if not any(m.type=='COLLISION' for m in o.modifiers):o.modifiers.new('ZK · Body collision','COLLISION')
        self.report({'INFO'},f'{len(objs)} cuerpos preparados');return {'FINISHED'}

class ZK_OT_material(bpy.types.Operator):
    bl_idname='zk.material';bl_label='Aplicar material de estudio';bl_options={'REGISTER','UNDO'}
    def execute(self,c):
        o=active_mesh(c)
        if not o:return {'CANCELLED'}
        # Preserve original mesh and its slots by copying data first.
        o.data=o.data.copy();o.data.materials.clear();o.data.materials.append(material(c.scene.zk_fashion.fabric))
        for f in o.data.polygons:f.material_index=0
        self.report({'INFO'},'Material procedural nativo: requiere baking antes de exportar a Roblox.');return {'FINISHED'}

class ZK_OT_snapshot(bpy.types.Operator):
    bl_idname='zk.snapshot';bl_label='Congelar simulación en copia';bl_options={'REGISTER','UNDO'}
    def execute(self,c):
        o=active_mesh(c)
        if not o:return {'CANCELLED'}
        dg=c.evaluated_depsgraph_get();ev=o.evaluated_get(dg);me=bpy.data.meshes.new_from_object(ev,preserve_all_data_layers=True,depsgraph=dg)
        copy=bpy.data.objects.new(o.name+'_Snapshot',me);c.collection.objects.link(copy);copy.matrix_world=o.matrix_world.copy();choose(c,copy)
        self.report({'INFO'},'Copia estática. Original, modificadores y rig conservados en su objeto.');return {'FINISHED'}

class ZK_OT_thick(bpy.types.Operator):
    bl_idname='zk.thick';bl_label='Grosor y rebordes (Solidify)';bl_options={'REGISTER','UNDO'}
    def execute(self,c):
        o=active_mesh(c)
        if not o or any(m.type=='SOLIDIFY' for m in o.modifiers):return {'CANCELLED'}
        mod=o.modifiers.new('ZK · Grosor','SOLIDIFY');mod.thickness=c.scene.zk_fashion.thickness;mod.offset=-1;mod.use_rim=True;mod.use_even_offset=True;return {'FINISHED'}

class ZK_OT_high(bpy.types.Operator):
    bl_idname='zk.high';bl_label='Duplicar high-poly para esculpir';bl_options={'REGISTER','UNDO'}
    def execute(self,c):
        o=active_mesh(c)
        if not o:return {'CANCELLED'}
        # Start with evaluated static surface so the source simulation stays untouched.
        dg=c.evaluated_depsgraph_get();me=bpy.data.meshes.new_from_object(o.evaluated_get(dg),preserve_all_data_layers=True,depsgraph=dg)
        if len(me.polygons)>30000:bpy.data.meshes.remove(me);self.report({'ERROR'},'Malla base demasiado grande para subdivisión automática.');return {'CANCELLED'}
        h=bpy.data.objects.new(o.name+'_HIGH',me);c.collection.objects.link(h);h.matrix_world=o.matrix_world.copy();choose(c,h);m=h.modifiers.new('ZK · Multires','MULTIRES')
        for _ in range(2):bpy.ops.object.multires_subdivide(modifier=m.name,mode='CATMULL_CLARK')
        self.report({'INFO'},'High-poly con Multires; abre Sculpt Mode.');return {'FINISHED'}

def audit(c,o):
    dg=c.evaluated_depsgraph_get();ev=o.evaluated_get(dg);me=ev.to_mesh();bm=bmesh.new()
    try:
        me.calc_loop_triangles();tri=len(me.loop_triangles);deg=sum(t.area<1e-10 for t in me.loop_triangles);uv=me.uv_layers.active
        outside=0;uvdeg=0
        if uv:
            outside=sum(not (0<=x.uv.x<=1 and 0<=x.uv.y<=1) for x in uv.data)
            for t in me.loop_triangles:
                a,b,d=[uv.data[i].uv for i in t.loops]
                if abs((b.x-a.x)*(d.y-a.y)-(b.y-a.y)*(d.x-a.x))<1e-12:uvdeg+=1
        bm.from_mesh(me);bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-6)
        boundary=sum(e.is_boundary for e in bm.edges);nonman=sum(not e.is_manifold for e in bm.edges);winding=sum(e.is_manifold and not e.is_contiguous for e in bm.edges)
        r={'triangles':tri,'budget':c.scene.zk_fashion.budget,'boundary_edges_welded':boundary,'nonmanifold_edges_welded':nonman,'winding_edges':winding,'degenerate_triangles':deg,'uv_layers':len(me.uv_layers),'uv_outside':outside,'uv_degenerate':uvdeg,'armature_modifier':any(m.type=='ARMATURE' for m in o.modifiers),'official_cages_validated':False,'self_intersections_tested':False}
        r['local_pass']=bool(tri>0 and tri<=r['budget'] and not(boundary or nonman or winding or deg or outside or uvdeg) and r['uv_layers']==1);return r
    finally:bm.free();ev.to_mesh_clear()

class ZK_OT_optimize(bpy.types.Operator):
    bl_idname='zk.optimize';bl_label='Crear copia low-poly (Decimate)';bl_options={'REGISTER','UNDO'}
    def execute(self,c):
        o=active_mesh(c)
        if not o:return {'CANCELLED'}
        dg=c.evaluated_depsgraph_get();me=bpy.data.meshes.new_from_object(o.evaluated_get(dg),preserve_all_data_layers=True,depsgraph=dg);me.calc_loop_triangles();n=len(me.loop_triangles)
        if not n:bpy.data.meshes.remove(me);return {'CANCELLED'}
        low=bpy.data.objects.new(o.name+'_LOW',me);c.collection.objects.link(low);low.matrix_world=o.matrix_world.copy();choose(c,low)
        if n>c.scene.zk_fashion.budget:
            mod=low.modifiers.new('ZK · Low-poly','DECIMATE');mod.ratio=min(1,c.scene.zk_fashion.budget/n*.98);mod.use_collapse_triangulate=True
        self.report({'INFO'},'Copia estática: revisa UV, silueta y auditoría; no preserva rig.');return {'FINISHED'}

class ZK_OT_bake(bpy.types.Operator,ExportHelper):
    bl_idname='zk.bake_normal';bl_label='Baking normal HIGH → LOW (Cycles)';filename_ext='.png';filter_glob:StringProperty(default='*.png',options={'HIDDEN'})
    def execute(self,c):
        low=active_mesh(c);high=[o for o in c.selected_objects if o!=low and o.type=='MESH']
        if not low or len(high)!=1 or len(c.selected_objects)!=2 or not low.data.uv_layers.active or len(low.data.materials)!=1 or low.data.materials[0] is None:
            self.report({'ERROR'},'Selecciona HIGH y LOW alineados, LOW activo, una UV y un material en LOW.');return {'CANCELLED'}
        if low.data.users>1:
            self.report({'ERROR'},'Haz la malla LOW de usuario único antes de hornear.');return {'CANCELLED'}
        oldmat=low.data.materials[0];mat=oldmat.copy();mat.use_nodes=True;n=mat.node_tree.nodes;links=mat.node_tree.links
        bsdf=next((x for x in n if x.type=='BSDF_PRINCIPLED'),None)
        if not bsdf:bpy.data.materials.remove(mat);self.report({'ERROR'},'LOW necesita Principled BSDF.');return {'CANCELLED'}
        size=int(c.scene.zk_fashion.bake_size);im=bpy.data.images.new(low.name+'_Normal',width=size,height=size,alpha=False);im.colorspace_settings.name='Non-Color'
        tex=n.new('ShaderNodeTexImage');tex.image=im;tex.label='ZK baked normal';n.active=tex;tex.select=True
        engine=c.scene.render.engine;low.data.materials[0]=mat;success=False
        try:
            c.scene.render.engine='CYCLES'
            res=bpy.ops.object.bake(type='NORMAL',normal_space='TANGENT',use_selected_to_active=True,cage_extrusion=c.scene.zk_fashion.ray,margin=16)
            if 'FINISHED' not in res:raise RuntimeError('Cycles no completó el baking')
            im.filepath_raw=self.filepath;im.file_format='PNG';im.save();im.pack()
            nm=n.new('ShaderNodeNormalMap');links.new(tex.outputs['Color'],nm.inputs['Color']);links.new(nm.outputs['Normal'],bsdf.inputs['Normal']);success=True
        except Exception as e:self.report({'ERROR'},str(e))
        finally:
            c.scene.render.engine=engine
            if not success:low.data.materials[0]=oldmat;bpy.data.materials.remove(mat);bpy.data.images.remove(im)
        return {'FINISHED'} if success else {'CANCELLED'}

class ZK_OT_audit(bpy.types.Operator):
    bl_idname='zk.audit';bl_label='Auditar malla evaluada'
    def execute(self,c):
        o=active_mesh(c)
        if not o:return {'CANCELLED'}
        r=audit(c,o);c.scene.zk_fashion.report=f"{r['triangles']} tris | {r['boundary_edges_welded']} abiertos | {r['uv_degenerate']} UV deg. | "+('pasa local' if r['local_pass'] else 'revisar')
        t=bpy.data.texts.get('ZK_Auditoria.json') or bpy.data.texts.new('ZK_Auditoria.json');t.clear();t.write(json.dumps(r,indent=2));return {'FINISHED'}

class ZK_OT_import(bpy.types.Operator,ImportHelper):
    bl_idname='zk.import_glb';bl_label='Importar GLB (V54 o externo)';filename_ext='.glb';filter_glob:StringProperty(default='*.glb;*.gltf',options={'HIDDEN'})
    def execute(self,c):
        return bpy.ops.import_scene.gltf(filepath=self.filepath)

class ZK_OT_export(bpy.types.Operator,ExportHelper):
    bl_idname='zk.export_glb';bl_label='Exportar GLB + informe Bridge';filename_ext='.glb';filter_glob:StringProperty(default='*.glb',options={'HIDDEN'})
    def execute(self,c):
        o=active_mesh(c)
        if not o:self.report({'ERROR'},'Selecciona una malla en Object Mode.');return {'CANCELLED'}
        r=audit(c,o);choose(c,o)
        # Include associated armature; glTF does not bake procedural shaders.
        for m in o.modifiers:
            if m.type=='ARMATURE' and m.object:m.object.select_set(True)
        result=bpy.ops.export_scene.gltf(filepath=self.filepath,export_format='GLB',use_selection=True,export_apply=False)
        if 'FINISHED' not in result:return {'CANCELLED'}
        path=Path(self.filepath)
        try:exported=audit_glb(path)
        except Exception as ex:exported={'error':str(ex) or type(ex).__name__}
        seam_report=json.loads(o['zk_seam_report']) if 'zk_seam_report' in o else None
        data={'schema':'zk.bridge.2','mesh':path.name,'name':o.name,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'file_bytes':path.stat().st_size,'audit_evaluated_mesh':r,'audit_exported_glb':exported,'seam_report_at_creation':seam_report,'native_validation':False,'notes':['Materiales procedurales necesitan baking.','Jaulas oficiales y validación pendientes.','La auditoría GLB admite una única malla/primitiva; si no puede leer el archivo, no implica aprobación.','Los modificadores no aplicados pueden no aparecer en GLB.']}
        path.with_suffix('.zkbridge.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
        self.report({'INFO'},'GLB + JSON exportados. No es aprobación UGC.');return {'FINISHED'}

class ZK_PT_panel(bpy.types.Panel):
    bl_label='ZK Fashion Studio · Beta 0.32';bl_idname='ZK_PT_fashion';bl_space_type='VIEW_3D';bl_region_type='UI';bl_category='ZK Fashion'
    def draw(self,c):
        l=self.layout;s=c.scene.zk_fashion
        l.prop(s,'workflow',text='')
        quick=l.row(align=True);quick.operator('zk.trace_image',text='Imagen',icon='IMAGE_DATA');quick.operator('zk.sketch',text='Dibujo',icon='GREASEPENCIL')
        if s.workflow=='LIB':
            draw_gallery(l,s)
            b=l.box();b.label(text='ATELIER · Inicio rápido',icon='SHADING_TEXTURE');row=b.row(align=True);row.operator('zk.trace_image',text='Imagen');row.operator('zk.sketch',text='Dibujo');b.prop(s,'template_key');b.prop(s,'template_width');b.prop(s,'template_length');b.prop(s,'template_depth');b.prop(s,'sketch_density');b.prop(s,'thickness');b.operator('zk.template_pattern');b.operator('zk.template_model');b.operator('zk.sketch_to_curve');b.operator('zk.suggest_openings');b.operator('zk.accept_suggested_openings');b.label(text='Revisa siempre aberturas y ajuste.');b.separator();b.label(text='Biblioteca de bases 3D');b.prop(s,'asset_key');b.operator('zk.asset_template');b.label(text=s.template_report)
        if s.workflow=='DRAW':
            b=l.box();b.label(text='00 · Dibujo a polígonos');b.prop(s,'sketch_density');b.prop(s,'sketch_pair');b.prop(s,'sketch_depth');b.operator('zk.sketch');b.operator('zk.sketch',text='Reeditar dibujo (nueva copia)').reuse=True;b.operator('zk.sketch_demo');b.operator('zk.sketch_close');b.label(text='Calidad automática · contorno fijo');b.label(text='Vista frontal · Enter dos veces');b.label(text='O marca aberturas antes de crear')
            b=l.box();b.label(text='00B · Dibujo sobre cuerpo 3D');b.prop(s,'surface_clearance');b.prop(s,'thickness');b.prop(s,'surface_angle');b.prop(s,'surface_tolerance');b.operator('zk.surface_draw');b.label(text='Selecciona cuerpo mesh · vista fija');b.label(text='Parche cerrado; no prenda completa')
        if s.workflow=='IMAGE':
            b=l.box();b.prop(s,'template_key');b.operator('zk.sketch_to_curve');b.operator('zk.suggest_openings');b.operator('zk.accept_suggested_openings')
            b=l.box();b.label(text='00G · Imagen a patrón editable')
            for prop in ('trace_mode','trace_threshold','trace_points','trace_tolerance','trace_width','trace_largest'):b.prop(s,prop)
            if s.trace_mode in {'BACKGROUND','ADAPTIVE'}:b.prop(s,'trace_bg_tolerance');b.prop(s,'trace_mask_preview')
            b.operator('zk.trace_image');b.operator('zk.trace_panel');b.operator('zk.rank_shapes');b.label(text=s.trace_report);b.label(text='Tab: editar curva; no segmentación IA')
            b=l.box();b.label(text='00H · Silueta a prenda 3D')
            b.operator('zk.loft_demo');b.label(text='Tab: selecciona extremos de aberturas')
            b.operator('zk.mark_loft_openings');b.prop(s,'loft_depth');b.prop(s,'loft_back');b.prop(s,'loft_expected');b.prop(s,'thickness');b.operator('zk.loft_garment');b.operator('zk.loft_sew');b.label(text=s.loft_report);b.label(text='Volumen estático: revisa ajuste y silueta')
            b=l.box();b.label(text='00I · Reconstrucción de dos vistas');b.label(text='Lateral y frente: dos curvas XZ cerradas');b.prop(s,'mv_depth');b.prop(s,'mv_blend');b.operator('zk.multiview');b.label(text=s.mv_report)
        if s.workflow=='SEW':
            b=l.box();b.label(text='00C · Costura libre de paneles');b.operator('zk.panel_mirror');b.operator('zk.panel_flip');b.operator('zk.sew_drawn');b.operator('zk.assembly_demo');b.label(text='Selecciona 2–12 paneles separados');b.label(text='Clic en dos bordes · Enter para coser');b.operator('zk.sketch_close',text='Cerrar prenda cosida / grosor')
            b=l.box();b.label(text='01 · Confección nativa');b.prop(s,'fabric');
            for p in ('waist','hem','length','depth','height'):b.prop(s,p)
            for op in ('zk.skirt','zk.collision','zk.cloth','zk.snapshot'):b.operator(op)
            b.label(text='Simular: timeline 1–120')
            b=l.box();b.label(text='01B · Sastrería de 6 paneles');b.prop(s,'top_style')
            for p in ('top_width','top_length','top_depth','top_height','sleeve','cuff','neck'):b.prop(s,p)
            b.operator('zk.top');b.prop(s,'seam_gap');b.prop(s,'thickness');b.operator('zk.stitch_shell');b.label(text='Cerrar solo después de simular.')
        if s.workflow=='DETAIL':
            b=l.box();b.label(text='00D · Atelier de curvas y detalles');b.operator('zk.bezier_seed');b.operator('zk.bezier_seed',text='Curva desde dibujo guardado').reuse=True;b.prop(s,'curve_samples');b.operator('zk.bezier_panel');b.label(text='Tab: editar manijas Bézier · V: tipo')
            b.prop(s,'quad_limit');b.operator('zk.quad_copy');b.label(text='Copia de escultura, no retopología UGC')
            for p in ('stitch_spacing','stitch_length','stitch_offset','stitch_radius'):b.prop(s,p)
            b.operator('zk.decorative_stitch');b.label(text='Selecciona aristas en Edit Mode, vuelve a Object')
            b=l.box();b.label(text='00E · Herrajes y cordones');b.prop(s,'trim_kind');b.prop(s,'trim_width');b.prop(s,'trim_clearance')
            if s.trim_kind=='ZIP':b.prop(s,'trim_pitch')
            b.operator('zk.fashion_trim');b.label(text='Edit Mode: aristas / vértices; Object Mode: generar');b.label(text='Detalle estático para baking, no UGC directo')
            b=l.box();b.label(text='00F · Escultura de pliegues');b.prop(s,'fold_kind');b.prop(s,'fold_radius');b.prop(s,'fold_depth');b.prop(s,'fold_protect');b.operator('zk.fashion_fold');b.label(text=s.fold_report);b.label(text='Edit: selecciona una línea de aristas; vuelve a Object')
            b=l.box();b.label(text='01C · Atelier de pantalones');b.prop(s,'silhouette_style');b.prop(s,'silhouette_strength');b.operator('zk.trouser_silhouette');b.label(text=s.silhouette_report);b.label(text='Geometría en reposo; no simula ni verifica colisiones.')
            b=l.box();b.label(text='02D · Rotura geométrica');b.prop(s,'tear_gap');b.operator('zk.tear_cloth');b.label(text=s.tear_report);b.label(text='Edit Mode: selecciona exterior e interior correspondientes.');b.label(text='Vuelve a Object Mode; requiere malla soldada y triangulada.')
        if s.workflow=='FINISH':
            b=l.box();b.label(text='02 · Acabado');b.operator('zk.material');b.operator('zk.high');b.prop(s,'thickness');b.operator('zk.thick');b.operator('zk.optimize');b.prop(s,'bake_size');b.prop(s,'ray');b.operator('zk.bake_normal')
            b=l.box();b.label(text='02A · Atelier de tejidos UV');b.prop(s,'fabric_image_key');b.prop(s,'fabric_normal_strength');b.operator('zk.fabric_copy');b.label(text=s.fabric_image_report)
            b=l.box();b.label(text='02C · Estampado / pintura sobre prenda');b.prop(s,'finish_kind');b.prop(s,'finish_color');b.prop(s,'finish_size');b.prop(s,'finish_aspect');b.prop(s,'finish_opacity');b.prop(s,'finish_angle');b.prop(s,'finish_decal');b.prop(s,'finish_pbr');b.prop(s,'finish_relief_strength');b.operator('zk.finish_copy');b.operator('zk.finish_paint');b.label(text=s.finish_report);b.label(text='UV compartidas pueden repetir el acabado.')
            b=l.box();b.label(text='02B · Baking PBR en copia (Cycles)');b.prop(s,'bake_size');b.prop(s,'ray');b.prop(s,'bake_distance');b.prop(s,'bake_metallic');b.operator('zk.bake_pbr_lab');b.label(text=s.bake_report);b.label(text='3 mapas · copia estática · revisar cobertura')
        if s.workflow=='FIT':
            b=l.box();b.label(text='08 · Preparación integrada (experimental)');b.prop(s,'prep_fit');b.operator('zk.prepare_check');b.operator('zk.prepare_layered');b.label(text=s.prep_report);b.label(text='Configura referencias en secciones 05–07.');b.label(text='Informe: ZK_Preparacion.json · revisión manual.')
            b=l.box();b.label(text='05 · Adaptación a cuerpo de referencia');b.prop(s,'fit_source');b.prop(s,'fit_target');b.prop(s,'fit_distance');b.prop(s,'fit_edge_limit');b.prop(s,'fit_scale_normal');b.operator('zk.fit_reference');b.label(text=s.fit_report);b.label(text='Método anterior: misma topología.');b.prop(s,'fit_landmark_coverage');b.operator('zk.fit_landmarks');b.label(text='Alternativa: grupos ZK_FIT_ iguales, un vértice por grupo.');b.operator('zk.contacts');b.label(text='Revisar cruces de la copia.')
            b=l.box();b.label(text='06 · Skinning desde cuerpo riggeado');b.prop(s,'skin_source');b.prop(s,'skin_distance');b.prop(s,'skin_loss');b.operator('zk.skin_reference');b.label(text=s.skin_report);b.label(text='Máx. 4 huesos · copia · requiere prueba en pose.')
            b=l.box();b.label(text='06A · Refinado de pesos');b.prop(s,'weight_iterations');b.prop(s,'weight_strength');b.prop(s,'weight_change');b.prop(s,'weight_protect_selected');b.operator('zk.refine_weights');b.label(text=s.weight_report)
            b=l.box();b.label(text='06B · Auditoría de deformación');b.prop(s,'pose_use_range')
            if s.pose_use_range:
                row=b.row();row.prop(s,'pose_start');row.prop(s,'pose_end');b.prop(s,'pose_step')
            b.prop(s,'pose_stretch');b.prop(s,'pose_compression');b.operator('zk.pose_audit');b.label(text=s.pose_report);b.label(text='Informe ZK_Poses.json · no mide colisiones.')
            b=l.box();b.label(text='07 · Jaulas de ropa en capas (experimental)');b.prop(s,'cage_source');b.prop(s,'cage_confirm');b.prop(s,'cage_margin');b.prop(s,'cage_move');b.prop(s,'cage_inner_tol');b.operator('zk.cage_reference');b.label(text=s.cage_report);b.label(text='Preserva topología y UV; no certifica Marketplace.')
            b=l.box();b.label(text='07B · Penetración y cobertura');b.prop(s,'clearance_body');b.prop(s,'clearance_inner');b.prop(s,'clearance_outer');b.prop(s,'clearance_tolerance');b.operator('zk.clearance_audit');b.label(text=s.clearance_report);b.label(text='Informe ZK_Holgura.json · muestreo, no colisión continua.');b.prop(s,'clearance_repair_move');b.prop(s,'clearance_repair_ratio');b.operator('zk.clearance_repair');b.label(text='Solo prenda estática, antes de rigging.')
        if s.workflow=='EXPORT':
            b=l.box();b.label(text='03 · Bridge / control');b.prop(s,'budget');b.operator('zk.audit');
            for line in s.report.split(' | '):b.label(text=line)
            b.operator('zk.import_glb');b.operator('zk.export_glb');b.label(text='No sustituye el validador UGC.')
            b=l.box();b.label(text="09 · Exportación FBX de ropa en capas");b.operator("zk.export_layered_fbx");b.label(text=s.fbx_report);b.label(text="Crea carpeta nueva con FBX y diagnóstico.")
            b=l.box();b.label(text='04 · Cruces de geometría');b.operator('zk.contacts');b.label(text=s.contact_report);b.prop(s,'contact_filter');b.operator('zk.mark_contacts');b.operator('zk.clean_loose');b.prop(s,'repair_max_move');b.operator('zk.relax_contacts');b.label(text='Experimental: copia solo si mejora.');b.label(text='Informes: ZK_Contactos / ZK_Reparacion.json')

CLASSES=(ZKSettings,ZK_OT_skirt,ZK_OT_top,ZK_OT_stitch,ZK_OT_cloth,ZK_OT_collision,ZK_OT_material,ZK_OT_snapshot,ZK_OT_thick,ZK_OT_high,ZK_OT_optimize,ZK_OT_bake,ZK_OT_audit,ZK_OT_import,ZK_OT_export,*SKETCH_CLASSES,*SURFACE_CLASSES,*ASSEMBLY_CLASSES,*ATELIER_CLASSES,*TRIM_CLASSES,*FOLD_CLASSES,*BAKE_CLASSES,*IMAGE_CLASSES,*GARMENT_CLASSES,*TEMPLATE_CLASSES,*FABRIC_CLASSES,*SILHOUETTE_CLASSES,*FINISH_CLASSES,*TEAR_CLASSES,*MULTIVIEW_CLASSES,*GALLERY_CLASSES,*CONTACT_CLASSES,*FIT_CLASSES,*LANDMARK_CLASSES,*SKIN_CLASSES,*WEIGHT_REFINE_CLASSES,*POSE_CLASSES,*CAGE_CLASSES,*CLEARANCE_CLASSES,*CLEARANCE_REPAIR_CLASSES,*PREP_CLASSES,*FBX_CLASSES,ZK_PT_panel)
def register():
    for cl in CLASSES:bpy.utils.register_class(cl)
    bpy.types.Scene.zk_fashion=PointerProperty(type=ZKSettings)
def unregister():
    release()
    del bpy.types.Scene.zk_fashion
    for cl in reversed(CLASSES):bpy.utils.unregister_class(cl)
