import bpy, json, hashlib, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from .fit_ui import mesh_coords
from .caging import inflate, sample_garment, geometry, distances
from .intersections import scan

def signature(mesh):
    # Exact topology and UV-loop ordering, not spatial positions.
    payload=[len(mesh.vertices),[tuple(p.vertices) for p in mesh.polygons],[(l.name,[tuple(x.uv) for x in l.data]) for l in mesh.uv_layers]]
    return hashlib.sha256(json.dumps(payload,separators=(',',':')).encode()).hexdigest()

def nearest(v,f,p):
    tree=BVHTree.FromPolygons(v.tolist(),f.tolist(),all_triangles=True)
    hits=[tree.find_nearest(x.tolist()) for x in p]
    if any(h[2] is None for h in hits): raise ValueError('No hay superficie cercana')
    return np.array([tuple(h[0]) for h in hits]),np.array([h[2] for h in hits],int)

def check_contacts(v,f):
    r=scan(v,f,limit=250000)
    if not r['complete_within_scope'] or r['contact_pairs'] or r['degenerate_skipped']: raise ValueError('Jaula con contactos no adyacentes o auditoría incompleta')
    return r['tested_pairs']

class ZK_OT_cage(bpy.types.Operator):
    bl_idname='zk.cage_reference';bl_label='Crear par de jaulas desde plantilla (experimental)';bl_options={'REGISTER','UNDO'}
    def execute(self,c):
        s=c.scene.zk_fashion;created=[];meshes=[]
        try:
            o=c.object;ref=s.cage_source
            if c.mode!='OBJECT' or not o or o.type!='MESH' or not ref or ref.type!='MESH' or o==ref: raise ValueError('Prenda activa y plantilla de jaula distinta en Object Mode')
            if not s.cage_confirm: raise ValueError('Confirma procedencia de plantilla; el plugin no verifica su autenticidad')
            if ref.modifiers or ref.data.shape_keys or ref.vertex_groups or ref.parent or ref.constraints or ref.animation_data: raise ValueError('Plantilla de jaula estática, sin pesos, padre ni modificadores')
            if o.data.shape_keys or any(m.type!='ARMATURE' or not m.object or m.object.type!='ARMATURE' or m.object.data.pose_position!='REST' for m in o.modifiers): raise ValueError('Prenda base estática o Armature en Rest Position únicamente')
            if not ref.data.uv_layers or len(ref.data.vertices)>5000 or len(o.data.vertices)>100000: raise ValueError('Plantilla con UV y hasta 5.000 vértices; prenda hasta 100.000')
            if ref.matrix_world.to_3x3().determinant()<=1e-12: raise ValueError('Transformación de jaula singular o invertida')
            names=[o.name+'_InnerCage',o.name+'_OuterCage']
            if any(len(n.encode('utf-8'))>63 or bpy.data.objects.get(n) for n in names): raise ValueError('Nombres de jaula ocupados o demasiado largos; renombra la prenda')
            ref.data.calc_loop_triangles();o.data.calc_loop_triangles()
            f=np.array([tuple(t.vertices) for t in ref.data.loop_triangles],int);g=np.array([tuple(t.vertices) for t in o.data.loop_triangles],int)
            v=mesh_coords(ref);p=sample_garment(mesh_coords(o),g);sig=signature(ref.data)
            before=check_contacts(v,f)
            q,r=inflate(v,f,p,nearest,margin=s.cage_margin/100,max_move=s.cage_move/100,inner_tol=s.cage_inner_tol/100)
            after=check_contacts(q,f)
            for name,positions in zip(names,(v,q)):
                mesh=ref.data.copy();meshes.append(mesh);obj=bpy.data.objects.new(name,mesh);created.append(obj);c.collection.objects.link(obj);obj.matrix_world=ref.matrix_world.copy();inv=obj.matrix_world.inverted()
                if name==names[1]:
                    for vertex,pos in zip(mesh.vertices,positions): vertex.co=inv@Vector(pos.tolist())
                mesh.update();obj.display_type='WIRE';obj.show_in_front=True
                if signature(mesh)!=sig or obj.name!=name: raise ValueError('La copia no conserva UV/topología/nombre')
            c.view_layer.update()
            final=mesh_coords(created[1]);_,_,_,fn,_,_,_=geometry(final,f)
            d,_=distances(p,final,f,fn,nearest);scale=float(np.linalg.norm(np.ptp(v,axis=0)))
            if np.any(d+scale*s.cage_margin/100>scale*2e-6): raise ValueError('La copia final perdió holgura por precisión numérica')
            after=check_contacts(final,f)
            r.update({'garment':o.name,'template':ref.name,'inner':names[0],'outer':names[1],'topology_uv_sha256':sig,'template_authenticity_verified':False,'official_validation':False,'pose_validated':False,'nonadjacent_pairs_before':before,'nonadjacent_pairs_after':after,'inner_unchanged':True})
            t=bpy.data.texts.get('ZK_Jaulas.json') or bpy.data.texts.new('ZK_Jaulas.json');t.clear();t.write(json.dumps(r,indent=2,ensure_ascii=False))
            s.cage_report=f"{r['samples']} muestras · {r['iterations']} iteraciones · candidato, no certificado"
            self.report({'INFO'},'Jaulas candidatas creadas; inspecciona capas y valida en Studio');return {'FINISHED'}
        except Exception as ex:
            for obj in created:bpy.data.objects.remove(obj,do_unlink=True)
            for mesh in meshes:
                if mesh.users==0:bpy.data.meshes.remove(mesh)
            s.cage_report=str(ex);self.report({'ERROR'},str(ex));return {'CANCELLED'}
CLASSES=(ZK_OT_cage,)
