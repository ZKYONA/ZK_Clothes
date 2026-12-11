# ZK_Clothes — ZK Studio Duo

Estudio de creación de ropa 3D para Roblox, con complementos separados para Blender y Roblox Studio.

**Versión de referencia:** Beta 0.37 (Blender) y Beta 0.3 (Roblox Studio).

## Estado de migración
**Migración parcial: el complemento Roblox Studio 0.3 ya está íntegro; el complemento Blender todavía no está completo.** Contexto y documentación publicados. Se verificaron contra la Beta 0.37 los hashes Git de 12 módulos Python y 6 archivos de pruebas originales. Las seis suites (121 casos) se ejecutaron localmente sobre los archivos idénticos del paquete original: 121/121 satisfactorias.

Módulos disponibles: core, fit, landmark_fit, skinning, weight_refine, photo_mask, photo_adaptive, pattern_quality, pose_audit, preparation, caging y fbx_package.

Se incorporaron además los dos archivos originales del complemento Roblox Studio y sus tres archivos Lua de auditoría y pruebas. Los 23 archivos originales migrados tienen hashes Git idénticos al paquete Beta 0.37. Se reejecutaron localmente los 38 casos del auditor en Lua 5.4: 38/38 satisfactorios.

Faltan 50 módulos Python, los 32 GLB, imágenes, plantillas, materiales y archivos de QA e historial restantes. La migración se considerará completa solo al verificar todos los archivos del manifiesto original. La beta completa está en el paquete de migración; no confundir con este subconjunto.

## Objetivo
Crear prendas profesionales desde plantillas, dibujos y fotografías, con edición, materiales, adaptación corporal, rigging, jaulas, inspección y exportación. Destinos: ropa para experiencias y, cuando se cumplan los requisitos oficiales, catálogo Roblox. R6 y R15 requieren flujos distintos.

## Estructura de la versión completa (pendiente de migración)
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

Desde la raíz, ejecutar las suites publicadas; el conjunto completo requiere el resto de la migración:
```sh
python -m pip install numpy
python -m unittest discover -s QA -p "test_*.py"
```

Consultar [Creator Hub](https://create.roblox.com/docs/art) para los requisitos vigentes. La meta 10/10 es un objetivo de desarrollo, no una certificación.
