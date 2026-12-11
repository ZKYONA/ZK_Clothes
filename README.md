# ZK_Clothes — ZK Studio Duo

Estudio de creación de ropa 3D para Roblox, con complementos separados para Blender y Roblox Studio.

**Versión de referencia:** Beta 0.37 (Blender) y Beta 0.3 (Roblox Studio).

## Estado de migración

**Migración completa: 231/231 archivos originales presentes e íntegros.** Los 62 módulos Python, los 32 modelos GLB, las 63 imágenes, el plugin Roblox Studio, las 12 suites Python, los archivos Lua de auditoría, los scripts de pruebas nativas y el historial están publicados. [AGENTS.md](AGENTS.md) conserva el contexto de desarrollo.

Verificación del commit `ad4f813dbe00b632a88ca8868f7c338c4723149e`: los identificadores Git de los 231 blobs originales coinciden con los calculados a partir del ZIP original; se comprobó también el SHA-256 de las 230 entradas del manifiesto contra el ZIP. SHA-256 del inventario ordenado de rutas e identificadores Git: `ff385809f82cd4e6146331b4c2c4f2d9af8193a3fcdc7e0cf15eb623009f5697`.

Para repetir la verificación desde una copia local: `python tools/verify_inventory.py`. La migración de archivos está completa; la validación nativa en Blender y Roblox Studio y la aprobación de Marketplace siguen pendientes.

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
