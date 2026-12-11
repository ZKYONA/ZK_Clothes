# ZK_Clothes — ZK Studio Duo

Estudio de creación de ropa 3D para Roblox, con complementos separados para Blender y Roblox Studio.

**Versión de referencia:** Beta 0.37 (Blender) y Beta 0.3 (Roblox Studio).

## Estado de migración
**Migración parcial; complemento aún no instalable desde este repositorio.** La documentación y el contexto están publicados. También se incorporaron siete módulos Python originales y dos archivos de pruebas (38 casos) con hashes Git idénticos a la Beta 0.37. Faltan otros 55 módulos, el complemento de Roblox, los modelos GLB, las imágenes, plantillas, materiales y archivos restantes de QA e historial. La migración estará completa únicamente cuando se verifiquen todos los archivos del manifiesto original `docs/SHA256SUMS.txt`.

Los archivos ya publicados son `core.py`, `fit.py`, `weight_refine.py`, `photo_mask.py`, `pattern_quality.py`, `pose_audit.py`, `fbx_package.py`, `QA/test_fit.py` y `QA/test_weight_refine.py`. El paquete de migración original contiene el resto y permite completar la subida sin sobrescribir estos archivos, al ser idénticos.

## Objetivo
Crear prendas profesionales desde plantillas, dibujos y fotografías, con edición, materiales, adaptación corporal, rigging, jaulas, inspección y exportación. Destinos: ropa para experiencias y, cuando se cumplan los requisitos oficiales, catálogo Roblox. R6 y R15 requieren flujos distintos.

## Estructura de la versión completa (pendiente de migración)
- `zk_fashion/`: complemento Blender, 62 módulos Python, biblioteca de modelos, materiales y miniaturas.
- `roblox/`: código Lua y modelo de plugin RBXMX.
- `QA/`: pruebas Python/Lua y scripts de prueba nativa.
- `docs/`: [contexto técnico](docs/PROJECT_CONTEXT.md), [informe Beta 0.37](docs/QA_Beta37.json), historial e instrucciones.

## Validación
La beta conserva 32 modelos GLB y 10 plantillas editables. Se volvieron a ejecutar localmente 244 pruebas Python, todas satisfactorias. Las 38 pruebas Lua son históricas; no se reejecutaron en esta migración. No se ha confirmado la ejecución nativa de los complementos ni la aprobación de Marketplace.

Una vez incorporado el código, ejecutar desde la raíz:
```sh
python -m pip install numpy
python -m unittest discover -s QA -p "test_*.py"
```

Consultar [Creator Hub](https://create.roblox.com/docs/art) para los requisitos vigentes. La meta 10/10 es un objetivo de desarrollo, no una certificación.
