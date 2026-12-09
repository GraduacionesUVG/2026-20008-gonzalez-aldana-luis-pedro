# Graficas de la comparacion nutricional ENIGH

Generadas por `notebooks/exploracion_resultados_informe.ipynb`, sin optimizar de nuevo.
Formato PNG, 300 dpi, fondo blanco. Configuracion: AREA, NUTRIENTES, GUARDAR y DPI_GRAFICAS.

Cada area (todas, rural o urbana) contiene:
- 01_poblacion: distribucion del numero de integrantes evaluados.
- 02_costos: media e histogramas del costo familiar por estrategia y tamano.
- 03_cobertura_personas: alcance de referencias y excesos individuales.
- 04_cobertura_hogares: algun integrante o todos los evaluables afectados.

Las estrategias se conservan juntas en las figuras comparativas. No se crea una carpeta por nutriente.
Ejecutar todas las celdas genera las imagenes del area seleccionada. Reejecutar reemplaza
los archivos del mismo nombre; la seleccion de nutrientes se registra en configuracion.json
junto a las tablas en data/processed/cobertura_cba_enigh/exploracion_informe/<area>/.
Las exportaciones anteriores permanecen en sus carpetas originales.
