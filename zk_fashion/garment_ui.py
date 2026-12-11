"""Manual opening selection on an editable traced or drawn POLY curve."""
import bpy,json
from .garment import garment
from .sketch import TEE,TEE_OPEN

def source(c):
    o=c.object
    if c.mode!='OBJECT' or not o or o.type!='CURVE' or len(o.data.splines)!=1:raise ValueError('Selecciona una curva POLY cerrada en Object Mode.')
    sp=o.data.splines[0]
    if sp.type!='POLY' or not sp.use_cyclic_u:raise ValueError('Usa una única spline POLY cerrada.')
    p=[o.matrix_world@x.co.to_3d() for x in sp.points];y=p[0].y
    if any(abs(q.y-y)>1e-5 for q in p):raise ValueError('Mantén el contorno en el plano mundial XZ.')
    return o,sp,[(q.x,q.z) for q in p],y

def create(c,data,name):
    from . import material,choose
    me=None;o=None;mat=None
    try:
        me=bpy.data.meshes.new(name);me.from_pydata(data['v'],[],data['f']);me.update()
        layer=me.uv_layers.new(name='UVMap')
        for face,uv in zip(me.polygons,data['uv']):
            for idx,q in zip(face.loop_indices,uv):layer.data[idx].uv=q
            face.use_smooth=True
        mat=material(c.scene.zk_fashion.fabric);me.materials.append(mat)
        o=bpy.data.objects.new(name,me);c.collection.objects.link(o);o['zk_seam_report']=json.dumps(data['report']);o['zk_loft_pattern']=json.dumps({'points':data['points'],'open_edges':data['opens']});choose(c,o);return o
    except Exception:
        if o is not None:bpy.data.objects.remove(o,do_unlink=True)
        if me is not None and me.users==0:bpy.data.meshes.remove(me)
        if mat is not None and mat.users==0:bpy.data.materials.remove(mat)
        raise

class ZK_OT_mark_openings(bpy.types.Operator):
    bl_idname='zk.mark_loft_openings';bl_label='Guardar aberturas desde puntos seleccionados';bl_options={'REGISTER','UNDO'}
    def execute(self,c):
        try:
            o,sp,pts,y=source(c);n=len(pts);sel=[p.select for p in sp.points];opens=[i for i in range(n) if sel[i] and sel[(i+1)%n]]
            if not 0<len(opens)<n:raise ValueError('Selecciona ambos extremos de cada borde abierto, no todos los puntos.')
            o['zk_loft_open']=json.dumps({'count':n,'edges':opens});c.scene.zk_fashion.loft_report=f'{len(opens)} bordes abiertos guardados.';return {'FINISHED'}
        except Exception as e:self.report({'ERROR'},str(e));return {'CANCELLED'}

class ZK_OT_loft_demo(bpy.types.Operator):
    bl_idname='zk.loft_demo';bl_label='Ejemplo editable de camiseta (4 aberturas)';bl_options={'REGISTER','UNDO'}
    def execute(self,c):
        if c.mode!='OBJECT':return {'CANCELLED'}
        from . import choose
        me=bpy.data.curves.new('ZK Camiseta contorno','CURVE');me.dimensions='3D';sp=me.splines.new('POLY');sp.points.add(len(TEE)-1);sp.use_cyclic_u=True
        for i,(q,(x,z)) in enumerate(zip(sp.points,TEE)):
            q.co=(x,0,z,1);q.select=i in TEE_OPEN or (i-1)%len(TEE) in TEE_OPEN
        o=bpy.data.objects.new('ZK Camiseta contorno',me);c.collection.objects.link(o);o.location=c.scene.cursor.location;o['zk_loft_open']=json.dumps({'count':len(TEE),'edges':sorted(TEE_OPEN)});choose(c,o);c.scene.zk_fashion.loft_report='Ejemplo: cuello, puños y cintura.';return {'FINISHED'}

class ZK_OT_loft_garment(bpy.types.Operator):
    bl_idname='zk.loft_garment';bl_label='Generar prenda 3D con grosor';bl_options={'REGISTER','UNDO'}
    def execute(self,c):
        try:
            o,sp,p,y=source(c);saved=json.loads(o.get('zk_loft_open','{}'))
            if saved.get('count')!=len(p):raise ValueError('Marca o vuelve a marcar las aberturas: cambió el número de puntos.')
            s=c.scene.zk_fashion;d=garment(p,saved['edges'],s.loft_depth,s.thickness,s.sketch_density,s.budget,y,s.loft_back,s.loft_expected)
            new=create(c,d,o.name+' · Volumen');r=d['report'];s.loft_report=f"{r['boundary_loops']} aberturas · {r['triangles']} tris · 0 bordes abiertos";self.report({'INFO'},s.loft_report);return {'FINISHED'}
        except Exception as e:self.report({'ERROR'},str(e));return {'CANCELLED'}

class ZK_OT_loft_sew(bpy.types.Operator):
    bl_idname='zk.loft_sew';bl_label='Preparar frente + espalda para Cloth';bl_options={'REGISTER','UNDO'}
    def execute(self,c):
        try:
            o,sp,p,y=source(c);saved=json.loads(o.get('zk_loft_open','{}'));s=c.scene.zk_fashion
            if saved.get('count')!=len(p):raise ValueError('Marca de nuevo las aberturas.')
            # Check topology with the same kernel, then use the existing sewing operator.
            garment(p,saved['edges'],s.loft_depth,s.thickness,s.sketch_density,s.budget,y,s.loft_back,s.loft_expected)
            from .draw_ui import make
            make(c,p,set(saved['edges']),True,y);s.loft_report='Paneles separados con Cloth. Simula antes de cerrar.';return {'FINISHED'}
        except Exception as e:self.report({'ERROR'},str(e));return {'CANCELLED'}

CLASSES=(ZK_OT_mark_openings,ZK_OT_loft_demo,ZK_OT_loft_garment,ZK_OT_loft_sew)
