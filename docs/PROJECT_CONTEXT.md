# Contexto técnico de ZK_Clothes

## Visión
ZK_Clothes / ZK Studio Duo debe funcionar como un estudio de ropa Roblox de calidad profesional: ropa casual, deportiva, elegante, K-pop, baggy, anime, zapatos y accesorios. La persona debe poder partir de un dibujo, una foto, una plantilla o una prenda de biblioteca, ajustar la geometría y materiales, y preparar el resultado para una experiencia o el catálogo.

## Componentes
- Blender: generación y edición de ropa, biblioteca GLB, patrones y texturas; herramientas de calidad de malla y reparación conservadora.
- Roblox Studio: complemento 0.3 para inspeccionar accesorios y manifiestos de exportación, no publicar automáticamente.
- QA: pruebas unitarias, regresiones, informes y scripts de prueba nativa.

## Capacidades y alcance de la beta 0.37
| Área | Implementación o limitación |
| --- | --- |
| Biblioteca | 32 GLB originales; 10 patrones editables; 42 elementos de biblioteca |
| Dibujo | Patrones triangulados con optimización interior y protección del contorno |
| Fotografía | Extracción de siluetas aisladas sobre fondos simples o gradientes suaves |
| Geometría | Detección de cruces y reparación experimental, sin modificar originales |
| Ajuste corporal | Transferencia por mallas correspondientes o marcadores anatómicos manuales |
| Skinning | Transferencia desde referencia riggeada; normalización, hasta 4 influencias y refinado por vecindad |
| Jaulas | Ajuste de plantillas de referencia conservando topología y UV; cobertura por muestreo |
| Poses | Auditoría de estiramiento, compresión, triángulos colapsados y penetraciones; no optimización de pesos por pose |
| Preparación | Asistente integrado que protege originales y rechaza resultados inválidos |
| FBX | Exportador con prevalidación y manifiesto SHA-256; importación real pendiente |
| Studio | Auditor local de accesorios, materiales, jaulas, scripts y manifiestos |

## Requisitos de aceptación
1. Ejecutar todas las suites Python y Lua y conservar resultados reproducibles.
2. Instalar los complementos en sus aplicaciones reales y comprobar registro, interfaz, operadores y exportación.
3. Probar prendas en avatares R15 de proporciones diversas y movimientos reales; usar flujos específicos para R6.
4. Validar jaulas, pesos, texturas, escalas y geometría con las herramientas oficiales de Roblox.
5. Mejorar reconstrucción desde referencias, pliegues, costuras y materiales mediante revisión visual.
6. Conservar modelos originales; no sustituir archivos por resultados experimentales sin revisión.

## Prioridades
Pruebas nativas; calidad visual; reconstrucción fotográfica multivista; reducción de colisiones durante animaciones; ajuste de pesos basado en poses; flujo de trabajo de catálogo.

## Estado de pruebas
La beta 0.37 reportó 244 pruebas Python superadas. Las 38 pruebas Lua son históricas de la beta 0.30. Ninguna de estas cifras equivale a certificación de Blender, Roblox o Marketplace. No se ha confirmado ejecución nativa.
