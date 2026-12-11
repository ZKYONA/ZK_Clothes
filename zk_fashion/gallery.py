"""Deterministic catalog index; no Blender dependency, no AI claims."""
import unicodedata, math
from .templates import TEMPLATES

CATEGORIES=(('ALL','Todos'),('Urbano','Urbano'),('Deporte','Deporte'),('K-pop','K-pop'),('Elegante','Elegante'),('RPG','RPG'),('Calzado','Calzado'),('Joyería','Joyería'),('Atelier','Atelier'))
PAGE_SIZE=4

def normalize(s):
    return ''.join(c for c in unicodedata.normalize('NFKD',str(s).casefold()) if not unicodedata.combining(c))

def index(assets):
    rows=[]
    for kind,items in (('PATTERN',TEMPLATES),('MODEL',assets)):
        for k,r in items.items():
            if not k or any(c not in 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_-' for c in k):raise ValueError('Clave insegura')
            a=r.get('audit',{});cat=r['category']
            rows.append(dict(id=kind+'_'+k,key=k,kind=kind,label=r['label'],category=cat,group=cat.split(' / ')[0],triangles=a.get('triangulos'),rig=bool(a.get('rig_presente')),pbr=bool(a.get('texturas_png_dimensiones')),preview=kind+'_'+k+'.png'))
    return rows

def find(rows,query='',category='ALL',kind='ALL',page=0,size=PAGE_SIZE):
    if category not in dict(CATEGORIES) or kind not in ('ALL','PATTERN','MODEL') or not isinstance(page,int) or not isinstance(size,int) or not 1<=size<=24:raise ValueError('Filtro inválido')
    terms=normalize(query).split()
    out=[r for r in rows if (category=='ALL' or r['group']==category) and (kind=='ALL' or r['kind']==kind) and all(t in normalize(' '.join([r['label'],r['key'],r['category'],'patron plantilla editable' if r['kind']=='PATTERN' else 'modelo glb', 'pbr' if r['pbr'] else '', 'rig' if r['rig'] else ''])) for t in terms)]
    pages=max(1,math.ceil(len(out)/size));page=max(0,min(page,pages-1))
    return out[page*size:(page+1)*size],len(out),page,pages
