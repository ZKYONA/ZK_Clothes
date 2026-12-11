# ZK_Clothes / ZK Studio Duo — instrucciones de continuidad

## Objetivo del propietario
Crear un estudio profesional de ropa Roblox (objetivo AAA 10/10), usable sin experiencia avanzada de modelado, con edición desde dibujo, foto, plantillas y modelos existentes. Soportar ropa para experiencias y preparación para catálogo, estilos urbano, deportivo, elegante, K-pop, baggy, anime/RPG, calzado y accesorios. Ofrecer complementos separados de Blender y Roblox Studio; no sustituir por una aplicación web. R15 y R6 tienen flujos distintos: no prometer ropa en capas universal en R6.

## Leer antes de modificar
- README.md: estado efectivo del repositorio.
- docs/PROJECT_CONTEXT.md: visión, arquitectura y requisitos.
- docs/history/: instrucciones e informes históricos recuperados.
- docs/SHA256SUMS.txt: inventario original de Beta 0.37 (230 entradas, no incluye el propio manifiesto).
- zk_fashion/__init__.py: registro de operadores, propiedades y paneles Blender.
- roblox/ZK_Avatar_Studio.lua y .rbxmx: dos representaciones del mismo plugin 0.3.
- QA/: suites de algoritmos y scripts nativos preparados.

## Arquitectura
Blender: módulos de contornos y triangulación (sketch, pattern_quality), costura y volumen (tailoring, garment, assembly, multiview, templates), máscaras y trazado (photo_mask, photo_adaptive, image_trace), biblioteca (gallery y assets/catalog.json), escultura y acabados (atelier, folds, silhouette, tear, trims, finish, relief, surface, bake_lab), control geométrico (glb_audit, intersections, repair), adaptación (fit, landmark_fit), pesos (skinning, weight_refine), jaulas (caging), poses (pose_audit), holgura (clearance, clearance_repair), preflight y exportación (preparation, fbx_package). Los adaptadores *_ui.py integran funciones con bpy. Mantener los núcleos puros independientes de Blender donde sea posible.
Roblox Studio: maniquíes y pruebas locales R15/R6, copia de accesorios, inspección de jerarquía y WrapLayer, bridge JSON y auditoría FBX. No sube ni publica artículos automáticamente.

## Estado de referencia
Beta Blender 0.37, Roblox 0.3. 62 módulos Python; 32 GLB originales y 63 imágenes (incluyen comparaciones históricas); 10 patrones editables. 244 casos Python superados localmente y 38 casos Lua de auditoría reportados. Las nueve pruebas nativas están preparadas, no verificadas en las aplicaciones. La calidad 10/10 es una meta, no una certificación.
La copia de referencia completa contiene 231 archivos de payload (230 en el manifiesto y el propio manifiesto). Al migrar, comprobar la presencia de todos; no confundir código completo con recursos completos.

## Reglas de trabajo
- Nunca descartar o sobrescribir un GLB original con un resultado experimental. Trabajar en copias; conservar UV, topología y pesos cuando corresponda.
- No eliminar funciones antiguas sin comprobar dependencias, ni inventar pruebas realizadas. Mantener sincronizado el código Lua y RBXMX al modificar el plugin.
- Ejecutar las suites Python con NumPy y trimesh; ejecutar Lua con Lua 5.4. Probar en Blender/Studio real antes de afirmar funcionamiento nativo. Separar resultados sintéticos, pruebas nativas y validación oficial.
- Registrar cambios y limitaciones en cada versión, conservar el historial, actualizar documentación y crear instalables reales.
- La auditoría por muestras no demuestra ausencia de colisiones continuas. La reconstrucción de siluetas no es reconstrucción 3D universal. No prometer publicación de Marketplace.

## Prioridad tras completar la migración
Validación nativa de ambos complementos, pruebas visuales con prendas y avatares diversos, refinado de pesos basado en poses, reducción de penetraciones en movimiento, reconstrucción multivista y acabado profesional (materiales, costuras, pliegues y accesorios). No subir credenciales ni datos personales al repositorio público.
