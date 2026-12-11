"""UV finishing on a copied material and base texture, using mouse raycasts."""
import bpy, numpy as np, math
from bpy_extras import view3d_utils
from mathutils.bvhtree import BVHTree
from mathutils.geometry import barycentric_transform
from mathutils import Vector
from .finish import stamp,islands,island_mask
from .relief import relief

def pixels(im):
    w,h=im.size
    if not 2<=w<=2048 or not 2<=h<=2048 or im.source not in {'FILE','GENERATED'}:raise ValueError('Se requiere imagen única de hasta 2048 × 2048.')
    a=np.empty(w*h*4,np.float32);im.pixels.foreach_get(a);return a.reshape(h,w,4)

def find_texture(o):
    if o.type!='MESH' or len(o.data.materials)!=1 or not o.data.uv_layers.active:raise ValueError('Necesitas malla con UV y un material. Aplica primero Tejido UV si es necesario.')
    m=o.data.materials[0]
    if not m or not m.use_nodes:raise ValueError('Material de nodos requerido.')
    ps=[n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED']
    if len(ps)!=1:raise ValueError('Se requiere un Principled BSDF.')
    links=ps[0].inputs['Base Color'].links
    if len(links)!=1 or links[0].from_node.type!='TEX_IMAGE' or links[0].from_socket.name!='Color':raise ValueError('Base Color debe recibir una imagen directamente. Usa Tejido UV primero.')
    t=links[0].from_node
    if not t.image or t.projection!='FLAT':raise ValueError('Imagen UV plana requerida.')
    v=t.inputs['Vector'].links
    uv=o.data.uv_layers.active.name
    if v and not (len(v)==1 and ((v[0].from_node.type=='UVMAP' and v[0].from_node.uv_map in ('',uv)) or (v[0].from_node.type=='TEX_COORD' and v[0].from_socket.name=='UV'))):raise ValueError('No se admite mapeo UV transformado.')
    if not v and not o.data.uv_layers.active.active_render:raise ValueError('La UV activa debe ser la UV de render.')
    return m,t

def pbr_nodes(o,m):
    p=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    def link(socket):
        if len(socket.links)!=1:raise ValueError('Se requieren mapas Normal y ORM conectados directamente.')
        return socket.links[0]
    nm=link(p.inputs['Normal']).from_node
    if nm.type!='NORMAL_MAP' or nm.space!='TANGENT' or nm.uv_map not in ('',o.data.uv_layers.active.name):raise ValueError('Normal tangente en UV activa requerida.')
    nt=link(nm.inputs['Color']).from_node
    rl=link(p.inputs['Roughness']);sep=rl.from_node
    if sep.type not in ('SEPARATE_COLOR','SEPRGB') or rl.from_socket.name not in ('Green','G') or getattr(sep,'mode','RGB')!='RGB':raise ValueError('Rugosidad debe usar canal verde de mapa ORM.')
    ot=link(sep.inputs[0]).from_node
    for t in (nt,ot):
        if t.type!='TEX_IMAGE' or not t.image or t.projection!='FLAT' or t.image.colorspace_settings.name!='Non-Color':raise ValueError('Mapas PBR UV Non-Color requeridos.')
        v=t.inputs['Vector'].links
        if v and not (len(v)==1 and ((v[0].from_node.type=='UVMAP' and v[0].from_node.uv_map in ('',o.data.uv_layers.active.name)) or (v[0].from_node.type=='TEX_COORD' and v[0].from_socket.name=='UV'))):raise ValueError('Mapeo PBR transformado no compatible.')
        if not v and not o.data.uv_layers.active.active_render:raise ValueError('UV de render distinta de UV activa.')
    if nt==ot or tuple(nt.image.size)!=tuple(ot.image.size):raise ValueError('Normal y ORM deben ser independientes y de igual resolución.')
    return nt,ot

class ZK_OT_finish_copy(bpy.types.Operator):
    bl_idname='zk.finish_copy';bl_label='Preparar copia para pintar';bl_options={'REGISTER','UNDO'}
    def execute(self,c):
        obj=mesh=mat=im=None; extra=[]
        try:
            src=c.object
            if c.mode!='OBJECT' or src is None:raise ValueError('Selecciona una prenda en Object Mode.')
            old,t=find_texture(src);a=pixels(t.image);h,w=a.shape[:2]
            im=bpy.data.images.new(src.name+' · Color Atelier',width=w,height=h,alpha=True);im.colorspace_settings.name=t.image.colorspace_settings.name;im.pixels.foreach_set(a.ravel());im.update();im.pack()
            mat=old.copy();mat.node_tree.nodes[t.name].image=im
            if c.scene.zk_fashion.finish_pbr:
                nt,ot=pbr_nodes(src,old)
                for node in (nt,ot):
                    if tuple(node.image.size)!=(w,h):raise ValueError('Color, Normal y ORM deben tener igual resolución.')
                    a2=pixels(node.image);im2=bpy.data.images.new(src.name+' · '+node.name,width=w,height=h,alpha=True);extra.append(im2);im2.colorspace_settings.name='Non-Color';im2.pixels.foreach_set(a2.ravel());im2.update();im2.pack();mat.node_tree.nodes[node.name].image=im2
            obj=src.copy();mesh=src.data.copy();obj.data=mesh;obj.name=src.name+' · Pintura';c.collection.objects.link(obj);obj.material_slots[0].link='DATA';obj.data.materials[0]=mat;obj['zk_finish_copy']=True;obj['zk_finish_pbr']=bool(extra)
            from . import choose
            choose(c,obj);c.scene.zk_fashion.finish_report='Copia preparada; activa Pintar y haz clic sobre la prenda.';return {'FINISHED'}
        except Exception as e:
            if obj:bpy.data.objects.remove(obj,do_unlink=True)
            if mesh and mesh.users==0:bpy.data.meshes.remove(mesh)
            if mat and mat.users==0:bpy.data.materials.remove(mat)
            if im and im.users==0:bpy.data.images.remove(im)
            for x in extra:
                if x.users==0:bpy.data.images.remove(x)
            self.report({'ERROR'},str(e));return {'CANCELLED'}

class ZK_OT_finish_paint(bpy.types.Operator):
    bl_idname='zk.finish_paint';bl_label='Pintar sobre prenda 3D';bl_options={'REGISTER','UNDO'}
    def invoke(self,c,event):
        try:
            o=c.object;s=c.scene.zk_fashion
            if c.area.type!='VIEW_3D' or c.mode!='OBJECT' or not o or not o.get('zk_finish_copy'):raise ValueError('Prepara primero una copia de pintura.')
            if any(m.type!='ARMATURE' and m.show_viewport for m in o.modifiers):raise ValueError('Aplica modificadores de topología en una copia antes de pintar.')
            m,t=find_texture(o);self.im=t.image
            if m.users!=1 or self.im.users!=1:raise ValueError('El material o la textura son compartidos; prepara otra copia.')
            self.pbr=bool(s.finish_pbr and s.finish_kind in ('THREAD','WEAR'));self.maps=[]
            if self.pbr:
                if not o.get('zk_finish_pbr'):raise ValueError('Prepara una copia nueva con Relieve PBR activado.')
                nodes=pbr_nodes(o,m);self.maps=[x.image for x in nodes]
                if any(x.users!=1 for x in self.maps):raise ValueError('Mapas compartidos; prepara otra copia.')
                self.map_original=[pixels(x) for x in self.maps];self.map_buf=[a.copy() for a in self.map_original];self.strength=s.finish_relief_strength
            self.original=pixels(self.im);self.buf=self.original.copy();self.o=o;self.area=c.area;self.reg=next(r for r in c.area.regions if r.type=='WINDOW');self.rv=c.space_data.region_3d
            o.data.calc_loop_triangles();ts=list(o.data.loop_triangles);uv=o.data.uv_layers.active.data
            self.uv=np.array([[tuple(uv[i].uv) for i in f.loops] for f in ts]);ids=np.array([tuple(f.vertices) for f in ts]);self.labels=islands(self.uv,ids);self.masks={}
            ev=o.evaluated_get(c.evaluated_depsgraph_get());me=ev.to_mesh()
            try:
                if len(me.vertices)!=len(o.data.vertices):raise ValueError('La topología evaluada cambió.')
                vs=[v.co.copy() for v in me.vertices];self.tris=[tuple(vs[i] for i in tri) for tri in ids];self.tree=BVHTree.FromPolygons(vs,ids.tolist(),all_triangles=True)
            finally:ev.to_mesh_clear()
            self.inv=o.matrix_world.inverted();self.kind=s.finish_kind;self.width=s.finish_size;self.opacity=s.finish_opacity;self.color=tuple(s.finish_color);self.angle=s.finish_angle;self.aspect=s.finish_aspect;self.decal=None
            if self.kind in ('PRINT','THREAD'):
                path=bpy.path.abspath(s.finish_decal) if s.finish_decal else str(__import__('pathlib').Path(__file__).parent/'decals'/'Atelier_Crest.png')
                im=bpy.data.images.load(path,check_existing=False)
                try:self.decal=pixels(im)
                finally:bpy.data.images.remove(im)
            self.down=False;self.last=None;self.count=0;c.window_manager.modal_handler_add(self);self.area.header_text_set('ZK · clic / arrastrar | Enter guardar | Esc cancelar');return {'RUNNING_MODAL'}
        except Exception as e:self.report({'ERROR'},str(e));return {'CANCELLED'}
    def update_image(self):
        self.im.pixels.foreach_set(self.buf.ravel());self.im.update()
        for im,a in zip(self.maps,getattr(self,"map_buf",[])):im.pixels.foreach_set(a.ravel());im.update()
        self.area.tag_redraw()
    def modal(self,c,event):
        try:
            if event.type in {'ESC','RIGHTMOUSE'}:
                self.buf=self.original;self.map_buf=getattr(self,"map_original",[]);self.update_image();self.area.header_text_set(None);return {'CANCELLED'}
            if event.type in {'RET','NUMPAD_ENTER'} and event.value=='PRESS':
                self.im.pack();
                for im in self.maps:im.pack()
                self.area.header_text_set(None);c.scene.zk_fashion.finish_report=f'{self.count} aplicaciones · textura empaquetada; revisa islas UV.';return {'FINISHED'}
            if event.type=='LEFTMOUSE':
                self.down=event.value=='PRESS';self.last=None
                if not self.down:return {'RUNNING_MODAL'}
            if self.down and event.type in {'LEFTMOUSE','MOUSEMOVE'}:
                if event.type=='MOUSEMOVE' and self.kind in ('PRINT','THREAD'):return {'RUNNING_MODAL'}
                xy=(event.mouse_x-self.reg.x,event.mouse_y-self.reg.y)
                if not (0<=xy[0]<self.reg.width and 0<=xy[1]<self.reg.height):return {'RUNNING_MODAL'}
                origin=self.inv@view3d_utils.region_2d_to_origin_3d(self.reg,self.rv,xy);direction=(self.inv.to_3x3()@view3d_utils.region_2d_to_vector_3d(self.reg,self.rv,xy)).normalized();pos,n,i,d=self.tree.ray_cast(origin,direction)
                if i is None:return {'RUNNING_MODAL'}
                uv=barycentric_transform(pos,*self.tris[i],*[Vector((u,v,0)) for u,v in self.uv[i]])[:2]
                if self.last is not None and math.dist(self.last,uv)<self.width*.18:return {'RUNNING_MODAL'}
                label=int(self.labels[i]);mask=self.masks.get(label)
                if mask is None:
                    mask=island_mask(self.uv[self.labels==label],self.buf.shape[:2]);self.masks[label]=mask
                self.buf,changed=stamp(self.buf,uv,self.width,self.kind,self.color,self.opacity,self.angle,self.decal,mask,self.aspect);self.last=uv
                if self.pbr:
                    a,b,k=relief(*self.map_buf,uv,self.width,self.kind,self.opacity,self.angle,self.decal,mask,self.aspect,self.strength);self.map_buf=[a,b];changed=max(changed,k)
                if changed:self.count+=1;self.update_image()
                return {'RUNNING_MODAL'}
            return {'RUNNING_MODAL'}
        except Exception as e:
            self.buf=self.original;self.map_buf=getattr(self,"map_original",[]);self.update_image();self.area.header_text_set(None);self.report({'ERROR'},str(e));return {'CANCELLED'}
CLASSES=(ZK_OT_finish_copy,ZK_OT_finish_paint)
