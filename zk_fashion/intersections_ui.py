import bpy,json,bmesh
from .intersections import scan
from .repair import relax, KEY

def active(c):
 o=c.object
 if not o or o.type!='MESH' or c.mode!='OBJECT':raise ValueError('Selecciona una malla en Object Mode')
 return o

def inspect(o):
 m=o.data;m.calc_loop_triangles()
 if len(m.loop_triangles)>30000:raise ValueError('Límite: 30.000 triángulos')
 tris=list(m.loop_triangles);r=scan([tuple(v.co) for v in m.vertices],[tuple(t.vertices) for t in tris]);r['marked_polygons']={k:sorted({tris[i].polygon_index for i in ids}) for k,ids in r['marked_triangles'].items()};r['object']=o.name
 return r

def publish(c,r):
 t=bpy.data.texts.get('ZK_Contactos.json') or bpy.data.texts.new('ZK_Contactos.json');t.clear();t.write(json.dumps(r,indent=2));c.scene.zk_fashion.contact_report=f"{r['contact_pairs']} pares · {r['status']}"

class ZK_OT_contacts(bpy.types.Operator):
 bl_idname='zk.contacts';bl_label='Detectar y clasificar contactos';bl_options={'REGISTER'}
 def execute(self,c):
  try:publish(c,inspect(active(c)));self.report({'INFO'},c.scene.zk_fashion.contact_report);return {'FINISHED'}
  except Exception as e:self.report({'ERROR'},str(e));return {'CANCELLED'}

class ZK_OT_mark_contacts(bpy.types.Operator):
 bl_idname='zk.mark_contacts';bl_label='Seleccionar caras en conflicto';bl_options={'REGISTER','UNDO'}
 def execute(self,c):
  try:
   o=active(c)
   if o.data.users>1:raise ValueError('Haz la malla de usuario único antes de seleccionar')
   r=inspect(o);publish(c,r);mode=c.scene.zk_fashion.contact_filter
   ids=set(i for k,ls in r['marked_polygons'].items() if mode=='ALL' or k==mode for i in ls)
   if not ids:self.report({'INFO'},'Sin caras en esta categoría');return {'CANCELLED'}
   for v in o.data.vertices:v.select=False
   for e in o.data.edges:e.select=False
   for p in o.data.polygons:p.select=p.index in ids
   c.tool_settings.mesh_select_mode=(False,False,True);o.data.update();bpy.ops.object.mode_set(mode='EDIT');self.report({'INFO'},f'{len(ids)} caras marcadas; geometría intacta');return {'FINISHED'}
  except Exception as e:self.report({'ERROR'},str(e));return {'CANCELLED'}

class ZK_OT_clean_loose(bpy.types.Operator):
 bl_idname='zk.clean_loose';bl_label='Copia limpia: eliminar elementos sueltos';bl_options={'REGISTER','UNDO'}
 def execute(self,c):
  mesh=None;copy=None;bm=None
  try:
   o=active(c)
   if o.data.shape_keys or o.modifiers or o.vertex_groups:raise ValueError('Solo mallas estáticas sin modificadores, pesos ni shape keys')
   mesh=o.data.copy();bm=bmesh.new();bm.from_mesh(mesh)
   edges=[e for e in bm.edges if not e.link_faces];ne=len(edges)
   # Remove only edges without polygons; preserve any endpoints used by faces.
   for e in edges:bm.edges.remove(e)
   verts=[v for v in bm.verts if not v.link_edges and not v.link_faces];nv=len(verts)
   for v in verts:bm.verts.remove(v)
   if not (ne or nv):bpy.data.meshes.remove(mesh);mesh=None;self.report({'INFO'},'No hay elementos sueltos; no se creó copia');return {'CANCELLED'}
   bm.to_mesh(mesh);mesh.update();copy=o.copy();copy.data=mesh;copy.name=o.name+'_ZK_CLEAN';c.collection.objects.link(copy)
   for obj in c.selected_objects:obj.select_set(False)
   copy.select_set(True);c.view_layer.objects.active=copy
   self.report({'INFO'},f'Copia: {ne} aristas y {nv} vértices sueltos retirados. Original intacto.');return {'FINISHED'}
  except Exception as e:
   if copy is not None:bpy.data.objects.remove(copy,do_unlink=True)
   if mesh is not None and mesh.users==0:bpy.data.meshes.remove(mesh)
   self.report({'ERROR'},str(e));return {'CANCELLED'}
  finally:
   if bm is not None:bm.free()

class ZK_OT_relax_contacts(bpy.types.Operator):
 bl_idname='zk.relax_contacts';bl_label='Reducir cruces internos (experimental)';bl_options={'REGISTER','UNDO'}
 def execute(self,c):
  mesh=None;copy=None
  try:
   o=active(c);m=o.data
   if m.shape_keys or o.modifiers or o.vertex_groups or m.has_custom_normals:raise ValueError('Solo malla estática sin pesos, modificadores, shape keys ni normales personalizadas')
   if any(len(p.vertices)!=3 for p in m.polygons):raise ValueError('Requiere caras trianguladas; triangula una copia primero')
   m.calc_loop_triangles();v=[tuple(v.co) for v in m.vertices];f=[tuple(t.vertices) for t in m.loop_triangles]
   coords,r=relax(v,f,max_move=c.scene.zk_fashion.repair_max_move/100)
   r['object']=o.name;r['native_copy_created']=False
   if r['accepted']:
    mesh=m.copy()
    for vertex,co in zip(mesh.vertices,coords):vertex.co=tuple(co)
    mesh.update();mesh.calc_loop_triangles()
    if [tuple(t.vertices) for t in mesh.loop_triangles]!=f:raise ValueError('La triangulación cambió; copia rechazada')
    actual=scan([tuple(v.co) for v in mesh.vertices],f)
    if not actual['complete_within_scope'] or actual['degenerate_skipped'] or actual['components']!=r['after']['components'] or actual['classified_counts']!=r['after']['classified_counts']:raise ValueError('La validación de la copia no coincide; copia rechazada')
    copy=o.copy();copy.data=mesh;copy.name=o.name+'_ZK_RELAX';c.collection.objects.link(copy);r['native_copy_created']=True
    for obj in c.selected_objects:obj.select_set(False)
    copy.select_set(True);c.view_layer.objects.active=copy
   t=bpy.data.texts.get('ZK_Reparacion.json') or bpy.data.texts.new('ZK_Reparacion.json');t.clear();t.write(json.dumps(r,indent=2))
   before=r['before']['classified_counts'][KEY];after=r['after']['classified_counts'][KEY]
   msg=f'{before} → {after} cruces internos; original intacto' if r['accepted'] else 'Sin mejora verificada; no se creó copia'
   c.scene.zk_fashion.contact_report=msg;self.report({'INFO'},msg);return {'FINISHED'}
  except Exception as e:
   if copy is not None:bpy.data.objects.remove(copy,do_unlink=True)
   if mesh is not None and mesh.users==0:bpy.data.meshes.remove(mesh)
   self.report({'ERROR'},str(e));return {'CANCELLED'}

CLASSES=(ZK_OT_contacts,ZK_OT_mark_contacts,ZK_OT_clean_loose,ZK_OT_relax_contacts)
