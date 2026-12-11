"""Visual catalog with local previews and explicit selection; no network calls."""
import bpy
import bpy.utils.previews
from pathlib import Path
from bpy.props import StringProperty, IntProperty
from .gallery import index,find
from .template_ui import ASSETS
ROWS=index(ASSETS)
_BY_ID={r['id']:r for r in ROWS}
_PREV=None

def reset_page(self,context): self.gallery_page=0

def icon_for(row):
    global _PREV
    if _PREV is None: _PREV=bpy.utils.previews.new()
    key=row['id'];path=Path(__file__).parent/'previews'/row['preview']
    if key not in _PREV and path.is_file():
        try: _PREV.load(key,str(path),'IMAGE')
        except (RuntimeError, OSError):return 0
    return _PREV[key].icon_id if key in _PREV else 0

def release():
    global _PREV
    if _PREV is not None:bpy.utils.previews.remove(_PREV);_PREV=None

class ZK_OT_gallery_pick(bpy.types.Operator):
    bl_idname='zk.gallery_pick';bl_label='Elegir esta base';bl_options={'REGISTER','UNDO'}
    entry: StringProperty()
    def execute(self,c):
        r=_BY_ID.get(self.entry)
        if not r:self.report({'ERROR'},'Entrada no disponible');return {'CANCELLED'}
        s=c.scene.zk_fashion
        if r['kind']=='PATTERN':s.template_key=r['key']
        else:s.asset_key=r['key']
        s.gallery_selected=r['id'];s.template_report='Elegido: '+r['label'];return {'FINISHED'}

class ZK_OT_gallery_page(bpy.types.Operator):
    bl_idname='zk.gallery_page';bl_label='Cambiar página'
    offset: IntProperty(default=1,min=-1,max=1)
    def execute(self,c):
        s=c.scene.zk_fashion;_,_,page,pages=find(ROWS,s.gallery_search,s.gallery_category,s.gallery_kind,s.gallery_page);s.gallery_page=max(0,min(page+self.offset,pages-1));return {'FINISHED'}

def draw_gallery(layout,s):
    layout.prop(s,'gallery_search',text='',icon='VIEWZOOM');layout.prop(s,'gallery_category');layout.prop(s,'gallery_kind',expand=True)
    rows,n,page,pages=find(ROWS,s.gallery_search,s.gallery_category,s.gallery_kind,s.gallery_page)
    nav=layout.row(align=True);r=nav.row(align=True);r.enabled=page>0;r.operator('zk.gallery_page',text='',icon='TRIA_LEFT').offset=-1;nav.label(text=f'{n} bases · {page+1}/{pages}');r=nav.row(align=True);r.enabled=page+1<pages;r.operator('zk.gallery_page',text='',icon='TRIA_RIGHT').offset=1
    if not rows:layout.label(text='Sin coincidencias. Cambia los filtros.',icon='INFO')
    for row in rows:
        b=layout.box();r=b.row();ico=icon_for(row)
        if ico:r.template_icon(icon_value=ico,scale=4.5)
        col=r.column(align=True);col.label(text=row['label']);col.label(text=row['category']);col.label(text='Patrón editable' if row['kind']=='PATTERN' else f"{row['triangles']} tris · {'PBR' if row['pbr'] else 'sin PBR'}")
        op=b.operator('zk.gallery_pick',text='Elegida' if s.gallery_selected==row['id'] else 'Elegir base',icon='CHECKMARK' if s.gallery_selected==row['id'] else 'ADD');op.entry=row['id']
    r=_BY_ID.get(s.gallery_selected)
    if r:layout.label(text='Selección: '+r['label'])
    layout.label(text='Miniaturas locales · no aprobación UGC',icon='INFO')

CLASSES=(ZK_OT_gallery_pick,ZK_OT_gallery_page)
