# ZK_Clothes — ZK Studio Duo

Estudio de creación de ropa 3D para Roblox, con complementos separados para Blender y Roblox Studio.

**Versión de referencia:** Beta 0.37 (Blender) y Beta 0.3 (Roblox Studio).

## Estado de migración

**Migración completa de la Beta 0.37 original a main.** Los 231 archivos del payload están presentes: 230 archivos con SHA-256 registrado y el propio manifiesto. Se conservan los 62 módulos Python, los 32 modelos GLB, las 63 imágenes, el catálogo, los complementos, las pruebas y la documentación histórica. Los recursos reconstruidos en la rama temporal fueron verificados por [GitHub Actions](https://github.com/ZKYONA/ZK_Clothes/actions/runs/48876422626); las entradas de main coinciden con el árbol verificado. El contexto de continuidad está en [AGENTS.md](AGENTS.md).

Verificación local de la copia original (Python 3.9+):

```sh
python tools/verify_inventory.py
```

El manifiesto es una referencia histórica de Beta 0.37; cambios legítimos en futuras versiones deberán documentarse. La integridad de archivos no equivale a validación nativa en Blender o Roblox Studio.

## Objetivo
Crear prendas profesionales desde plantillas, dibujos y fotografías, con edición, materiales, adaptación corporal, rigging, jaulas, inspección y exportación. Destinos: ropa para experiencias y, cuando se cumplan los requisitos oficiales, catálogo Roblox. R6 y R15 requieren flujos distintos.

## Estructura del proyecto
- `zk_fashion/`: complemento Blender, 62 módulos Python, biblioteca de modelos, materiales y miniaturas.
- `roblox/`: código Lua y modelo de plugin RBXMX.
- `QA/`: pruebas Python/Lua y scripts de prueba nativa.
- `docs/`: [contexto técnico](docs/PROJECT_CONTEXT.md), [informe Beta 0.37](docs/QA_Beta37.json), historial e instrucciones.

## Validación
La beta conserva 32 modelos GLB y 10 plantillas editables. Se volvieron a ejecutar localmente 244 pruebas Python, todas satisfactorias. Las 38 pruebas Lua del auditor se reejecutaron en Lua 5.4 durante esta migración; no equivalen a pruebas del motor Roblox. No se ha confirmado la ejecución nativa de los complementos ni la aprobación de Marketplace.

## Complemento Roblox Studio 0.3

Archivos originales: [RBXMX](roblox/ZK_Avatar_Studio.rbxmx) y [código Lua](roblox/ZK_Avatar_Studio.lua). Para instalación local, importar el modelo RBXMX en Studio, seleccionar el Script ZK Avatar Studio y utilizar la opción de guardar como plugin local si está disponible. No se ha comprobado este procedimiento de forma nativa en esta sesión.

Prueba del auditor sin motor Roblox (Lua 5.4): `lua QA/test_studio_audit.lua QA`.

## Pruebas Python

Desde la raíz, ejecutar las suites publicadas:
```sh
python -m pip install numpy trimesh
python -m unittest discover -s QA -p "test_*.py"
```

Consultar [Creator Hub](https://create.roblox.com/docs/art) para los requisitos vigentes. La meta 10/10 es un objetivo de desarrollo, no una certificación.
