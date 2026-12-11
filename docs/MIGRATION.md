# Migración Beta 0.37

Se recuperaron los archivos originales de ZK Studio Duo 0.37, ZK Fashion Studio Blender 0.37 y ZK Avatar Studio Roblox 0.3. El repositorio contiene los archivos individuales (no un ZIP anidado). Los modelos, texturas, miniaturas, código y suites se conservaron sin modificarlos.

## Comprobaciones de esta migración
- 244 pruebas Python ejecutadas y superadas: `QA/migration_beta37_python.log`.
- 32 modelos GLB, 62 módulos Python del complemento, 63 imágenes (incluye dos comparaciones históricas).
- Sin ejecución nativa de Blender/Roblox Studio ni nueva ejecución de Lua.
- `docs/SHA256SUMS.txt` registra la integridad de los archivos de la migración, excluyéndose a sí mismo.

## Instalación
- Blender: comprimir únicamente la carpeta `zk_fashion/`, con su nombre de carpeta preservado, en un ZIP. Instalar desde Preferences > Add-ons > Install from Disk. Compatibilidad nativa todavía pendiente.
- Studio: instalar `roblox/ZK_Avatar_Studio.rbxmx` como plugin local y revisar con las herramientas oficiales. `roblox/ZK_Avatar_Studio.lua` es el código fuente.
- Python: instalar NumPy y ejecutar `python -m unittest discover -s QA -p "test_*.py"` desde la raíz.
- QA nativa: consultar los scripts `QA/native_*` y las instrucciones históricas. Las pruebas de geometría sintética no garantizan que una prenda supere la validación del catálogo.

## Contexto
El objetivo es un estudio de creación profesional desde dibujo, fotografía y plantilla, con control de materiales, ajuste corporal, skinning, jaulas y exportación para juegos y catálogo. Las funciones experimentales se conservan identificadas; no deben tratarse como validadas en producción. El archivo `docs/PROJECT_CONTEXT.md` publicado en GitHub contiene el contexto ampliado.
