# ZK_Clothes — ZK Studio Duo

Estudio de creación de ropa 3D para Roblox, con complementos separados para Blender y Roblox Studio.

**Última versión local recuperada:** Beta 0.37 (Blender) y Beta 0.3 (Roblox Studio). Este repositorio se está inicializando con el contexto y el estado de pruebas; el código y los recursos completos de la beta todavía deben incorporarse mediante el paquete de migración.

## Objetivo
Crear prendas de calidad profesional desde plantillas, dibujos y fotografías, con edición, materiales, adaptación corporal, rigging, jaulas, inspección y exportación. Destinos: ropa para experiencias y, cuando se cumplan las exigencias oficiales, catálogo de Roblox. R6 y R15 requieren flujos distintos: la ropa en capas no tiene compatibilidad universal R6.

## Estado
- 32 modelos GLB originales, 10 plantillas editables y 42 elementos de biblioteca según el paquete beta.
- 244 pruebas Python reportadas en 0.37. 38 pruebas Lua históricas en 0.30; no reejecutadas en 0.37.
- Sin validación nativa confirmada en Blender o Roblox Studio, ni aprobación de Marketplace.
- Ajuste por marcadores, transferencia y refinado de pesos, auditoría de poses, jaulas de referencia, detección y reparación experimental de penetraciones, exportación FBX y auditoría Studio.
- Reconstrucción desde fotos aisladas con fondos simples/gradientes; no es reconstrucción 3D universal.

## Estructura prevista
- `blender/zk_fashion/`: complemento y recursos.
- `roblox/`: código Lua y modelo de plugin RBXMX.
- `QA/`: pruebas Python/Lua y pruebas nativas pendientes.
- `docs/`: contexto, instrucciones, informes y referencias.

No declarar calidad AAA, compatibilidad universal o publicación garantizada hasta superar las pruebas nativas y los controles oficiales. Consulte [Creator Hub](https://create.roblox.com/docs/art) para requisitos vigentes.

El objetivo de desarrollo es 10/10; la evaluación anterior 7,6/10 era orientativa, no una certificación.
