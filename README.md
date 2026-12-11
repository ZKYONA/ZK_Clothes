# ZK_Clothes — ZK Studio Duo

Estudio de creación de ropa 3D para Roblox, con complementos separados para Blender y Roblox Studio.

**Versión de referencia:** Beta 0.37 (Blender) y Beta 0.3 (Roblox Studio).

## Estado de migración

**Migración parcial de recursos binarios.** Los 62 módulos Python originales, el plugin Roblox Studio 0.3, los 12 archivos de pruebas Python (244 casos), los 3 archivos Lua de auditoría, las 9 pruebas nativas preparadas y la documentación histórica están publicados. El archivo [AGENTS.md](AGENTS.md) conserva el contexto y las instrucciones para continuar el desarrollo con otras IA.

Auditoría del árbol de main frente al manifiesto original: **136/231 archivos presentes**, contando el propio manifiesto. Faltan 95 archivos originales (32 GLB, 63 PNG). El complemento Blender no debe considerarse íntegro mientras falten los recursos. Se verificaron los hashes Git de los 62 módulos Python y de los archivos de QA previamente migrados. 

La beta completa sigue conservada en el paquete de migración original. Validar tras la subida con `sha256sum -c docs/SHA256SUMS.txt` en Git Bash (desde la raíz). La comprobación de presencia por sí sola no sustituye la comprobación de hashes.

## Completar la migración

Extraer el paquete completo ZK_Clothes_GitHub_Beta37.zip, ejecutar PUBLICAR.cmd en Windows con Git instalado, y confirmar PUBLICAR. El script compara hashes, preserva archivos existentes, crea un commit sin force push y verifica que main remoto coincida. El manifiesto del paquete contiene 230 entradas SHA-256 más el propio manifiesto. No declarar completa la migración hasta comprobar todos esos archivos.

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

Desde la raíz, ejecutar las suites publicadas; el conjunto completo requiere el resto de la migración:
```sh
python -m pip install numpy trimesh
python -m unittest discover -s QA -p "test_*.py"
```

Consultar [Creator Hub](https://create.roblox.com/docs/art) para los requisitos vigentes. La meta 10/10 es un objetivo de desarrollo, no una certificación.
