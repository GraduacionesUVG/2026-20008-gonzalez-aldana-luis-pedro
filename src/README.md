# Canasta Inteligente GT

Universidad del Valle de Guatemala — proyecto de graduación.

Sistema de soporte a decisiones para comparar la Canasta Básica Alimentaria con
dietas de costo minimizado y cobertura nutricional maximizada para hogares
guatemaltecos. Incluye evaluación poblacional con ENIGH e interfaz Tkinter.

## Estructura del proyecto

El proyecto explora la Canasta Básica Alimentaria y los alimentos de la región.
El código usa un layout `src` que separa dominio, reglas nutricionales y acceso a datos:

```text
src/canasta_inteligente/
├── domain/       Persona, familia, alimentos, nutrición y precios
├── nutrition/    Requerimientos, evaluadores y fachada de servicio
├── data/         Cargadores por fuente: INCAP, INE y OMS
└── application/  Pipeline, interfaz, estadísticas y persistencia de resultados
```

Los archivos externos se organizan en `data/raw/{incap,ine,who}`; los resultados
derivados y cachés viven en `data/processed` y `data/cache`.

## Instalación

Necesitas Python 3.10 o posterior y una terminal abierta en la raíz del proyecto
(la carpeta que contiene `pyproject.toml`). Para la interfaz gráfica, Python debe
incluir Tcl/Tk y ejecutarse en un entorno con escritorio.

En Windows con PowerShell, no es necesario activar el entorno virtual:

```powershell
python -m venv venv
.\venv\Scripts\python.exe -m pip install --upgrade pip
.\venv\Scripts\python.exe -m pip install -r requirements.txt
.\venv\Scripts\python.exe -m ipykernel install --user --name canasta-inteligente-gt --display-name "canasta-inteligente-gt"
```

`requirements.txt` instala el proyecto en modo editable. En VS Code/Jupyter,
selecciona el kernel `canasta-inteligente-gt`. Se requiere Python 3.10 o posterior.

En Linux o macOS, los comandos equivalentes son:

```bash
python3 -m venv venv
./venv/bin/python -m pip install --upgrade pip
./venv/bin/python -m pip install -r requirements.txt
./venv/bin/python -m ipykernel install --user --name canasta-inteligente-gt --display-name "canasta-inteligente-gt"
```

Para los ejemplos siguientes, sustituye `.\venv\Scripts\python.exe` por
`./venv/bin/python` si usas Linux o macOS. En Linux, Tcl/Tk puede requerir el
paquete del sistema `python3-tk`.

Las dependencias cubren tablas y cálculo (`pandas`, `numpy`), archivos SPSS
(`pyreadstat`), Parquet (`pyarrow`), PDF (`pdfplumber`), Excel (`openpyxl`),
emparejamiento de alimentos (`rapidfuzz`), gráficas (`matplotlib`) y optimización
lineal (`pulp`). `ipython` e `ipykernel` permiten ejecutar los notebooks.
El archivo conserva los límites de versiones declarados en `pyproject.toml`;
no es un bloqueo de versiones exactas del entorno.

## Inicio rápido

Después de instalar las dependencias, ejecuta desde la raíz:

```powershell
.\venv\Scripts\python.exe -X utf8 scripts/demo_optimizacion_dieta.py
```

La interfaz utiliza `data/processed/cba_catalog.pkl`. Si ese archivo no está
disponible, genera primero el catálogo con los datos INE e INCAP de `data/raw/`:

```powershell
.\venv\Scripts\python.exe -m canasta_inteligente.application.cba_pipeline
```

Agrega los integrantes del hogar, selecciona la región, indica los días y el
presupuesto total en quetzales y calcula la canasta. Más abajo se describen los
modelos, las unidades y la exportación de resultados.

Para los notebooks, abre la carpeta en VS Code con las extensiones Python y
Jupyter y selecciona el kernel instalado. Si prefieres JupyterLab en el navegador,
instálalo como herramienta opcional:

```powershell
.\venv\Scripts\python.exe -m pip install jupyterlab
.\venv\Scripts\python.exe -m jupyterlab
```

## Problemas frecuentes de instalación

- **No se encuentra `canasta_inteligente`:** ejecuta la instalación con
  `-r requirements.txt` desde la raíz y utiliza el mismo entorno o kernel.
- **No se encuentra `tkinter`:** revisa que tu instalación de Python incluya
  Tcl/Tk. Tkinter no se instala con `pip`.
- **Falta el catálogo o un archivo fuente:** consulta la sección de datos y
  recupera los archivos necesarios antes de ejecutar el pipeline correspondiente.
- **El optimizador no encuentra un solver:** comprueba los disponibles con
  `.\venv\Scripts\python.exe -c "import pulp; print(pulp.listSolvers(onlyAvailable=True))"`.
  El entorno debe permitir ejecutar el solver CBC utilizado por PuLP.

## Comprobación rápida

```powershell
.\venv\Scripts\python.exe -c "from canasta_inteligente.data.incap import Nutrition_INCAP; data = Nutrition_INCAP('./data/raw/incap/tabladecomposiciondealimentos.pdf'); print(data.data.shape)"
```

En **Ejecutar y depurar** de VS Code están disponibles tres configuraciones:

- **Debug optimizacion dieta (Tkinter)**: abre el aplicativo.
- **Debug CBA pipeline (con INCAP)**: genera el catálogo nutricional predeterminado.
- **Debug CBA pipeline (sin INCAP)**: genera `cba_solo_precios.pkl`.

Las tres usan `venv/Scripts/python.exe`, la raíz del proyecto como directorio de
trabajo, `src` en `PYTHONPATH` y UTF-8. Los notebooks se ejecutan con el kernel
elegido en su editor, no con estas configuraciones.

## Pipeline CBA

El notebook activo [notebooks/cba_pipeline.ipynb](notebooks/cba_pipeline.ipynb)
ejecuta el siguiente flujo:

1. Unifica la CBA general 2017–2023 con las CBA rural y urbana desde 2024.
2. Crea una observación general desde 2024 únicamente cuando existen ambas
   regiones, usando su media aritmética.
3. Después de completar el catálogo, empareja sus alimentos con el INCAP.

Los notebooks exploratorios anteriores se conservan en
`legacy/notebooks_originales/` como referencia histórica. Los experimentos de
optimización y comparación por perfiles están en
[legacy/notebooks_explorativos/](legacy/notebooks_explorativos/).

## Procesamiento reproducible y Pickle

El flujo productivo del notebook está disponible como módulo Python. Construye
el catálogo, aplica las fusiones y exclusiones revisadas, lo enriquece con INCAP
y guarda `data/processed/cba_catalog.pkl`:

```powershell
.\venv\Scripts\python.exe -m canasta_inteligente.application.cba_pipeline
```

Para omitir el enriquecimiento INCAP o elegir otra salida:

```powershell
.\venv\Scripts\python.exe -m canasta_inteligente.application.cba_pipeline --without-incap --output data/processed/cba_solo_precios.pkl
```

El catálogo sin INCAP no sustituye al catálogo nutricional requerido por los modelos.

También puede utilizarse desde Python:

```python
from canasta_inteligente.application.cba_pipeline import (
    load_catalog_pickle,
    process_cba_pipeline,
)

catalog, summary = process_cba_pipeline()
catalog = load_catalog_pickle()
```

## Demo de optimización de dieta en Tkinter

Tkinter es la unica demo ejecutable. La interfaz usa `Family` para organizar
la canasta del hogar y `Persona` para construir y resolver los modelos individuales.
Desde la raiz del proyecto, con las dependencias instaladas:

```powershell
.\venv\Scripts\python.exe -X utf8 scripts/demo_optimizacion_dieta.py
```

La demo tiene cuatro pasos:

1. **Integrantes:** agrega, edita o elimina perfiles, incluidos embarazo y lactancia.
   Un integrante produce una dieta personal; varios, una canasta familiar.
2. **Configuración:** indica los días y el presupuesto **total del período y del hogar**.
   Elige la **región del catálogo**: `general` conserva todos los alimentos y prioriza
   precios generales (si faltan, urbanos y luego rurales); `urbana` y `rural` usan
   exclusivamente alimentos con precio válido de la región seleccionada.
   La interfaz informa cuántos alimentos están disponibles. Al cambiar de región,
   se retiran las restricciones de alimentos no disponibles y se pide recalcular.
   Puedes excluir alimentos y limitar sus gramos comprados **por persona y día**;
   los límites se respetan tanto en costo mínimo como con presupuesto.
3. **Calcular canasta:** revisa el resumen y calcula, o consulta solo los requerimientos
   sin necesitar el catálogo. El cálculo se ejecuta sin bloquear la interfaz.
4. **Resultados:** selecciona el hogar completo o una persona para consultar sus dietas.
   También se muestran la comparación del reparto de presupuesto y la distribución
   de alimentos entre integrantes para el período.

**Costo mínimo** calcula sin un tope de presupuesto. **Con presupuesto** conserva
también los escenarios de costo mínimo para compararlos con la propuesta final.
En **Modelo y pesos** puedes ajustar los pesos por nutriente y las penalizaciones
de energía y colesterol. Los pesos se escriben como `vitamina_d_mcg = 0.25`, uno
por línea; los omitidos valen 1. **Requerimientos** conserva la evaluación del peso
usado para calcular energía y los nutrientes que dependen de ella.

Selecciona una fila para ver alimentos, aportes, límites, déficits y diagnóstico.
La estrella identifica la propuesta por función objetivo de cada modelo.
El costo de alimentos se muestra separado de las penalizaciones. Los escenarios
sin solución óptima conservan su estado, sin presentar cantidades como válidas.
**Alimentos / día** muestra los nutrientes de cada alimento en la cantidad diaria
calculada. **Compra del período** y la exportación CSV incluyen cantidades, costos
y aportes nutricionales multiplicados por los días, tanto para la dieta personal
como para la familiar. Se conserva el **Nombre INCAP** junto al nombre de la canasta.
La región utilizada también aparece en los resultados y en el CSV.

En **Aporte por alimento**, elige un nutriente para ver la contribución diaria de
cada alimento, su unidad y su porcentaje del total de la canasta, ordenados de mayor
a menor aporte. Se muestran los gramos comprados y comestibles; el cálculo utiliza
la cantidad de la solución y descuenta la fracción no comestible. El total coincide
con la tabla **Nutrientes**. El porcentaje indica participación en la canasta,
no cobertura del requerimiento diario.

Se usa `data/processed/cba_catalog.pkl`; si falta, genera el catálogo con el pipeline
descrito arriba. También puedes seleccionar otro catálogo generado por el proyecto:

```powershell
.\venv\Scripts\python.exe scripts/demo_optimizacion_dieta.py --catalog data/processed/cba_catalog.pkl
```

Tkinter forma parte de la instalación estándar de Python para Windows; debe estar
habilitado el componente Tcl/Tk. No se necesita Jupyter para esta demo.
La interfaz está en `src/canasta_inteligente/application/demo_dieta_tk.py`; utiliza
`servicio_canasta.py` para presentar las canastas calculadas por `Family` y `Persona`.
`servicio_dieta.py` valida entradas y prepara tablas; sus escenarios vienen de
`Persona.construir_escenarios`, igual que los utilizados por el solver. No contiene
otro modelo PuLP. El antiguo `application/optimizacion_dieta.py` y la demo de consola
se retiraron para evitar divergencias como la restriccion de sodio.

Para depurar, selecciona **Debug optimizacion dieta (Tkinter)** en VS Code y pulsa
**F5**. Los notebooks de experimentacion se conservan; no son el motor de la interfaz.

Se mantienen los cuatro escenarios de hierro: porciones compradas de 100 g,
aportes ajustados por fracción comestible y precios según la región seleccionada.
En la tabla de nutrientes, la carne se expresa en
gramos comestibles. La cobertura media puede ocultar déficits individuales; revisa
la tabla **Nutrientes**. No se distribuyen comidas ni se impone variedad.

## Canastas para varias personas

### Canasta del hogar con `Family`

`Family.calcular_canasta` utiliza los métodos individuales de `Persona`: minimiza
las canastas, reparte el presupuesto según sus costos y ajusta ese reparto para
aproximar las coberturas a la media del hogar. No necesitas ejecutar un notebook
para usar esta clase desde Python.

```python
from canasta_inteligente.domain.familia import Family
from canasta_inteligente.domain.persona import Persona
from canasta_inteligente.application.cba_pipeline import load_catalog_pickle

familia = Family([
    Persona("Ana", 35, "mujer", 60, altura=1.60, naf="low"),
    Persona("Luis", 38, "hombre", 75, altura=1.72, naf="moderate"),
    Persona("Sofía", 15, "mujer", 50, altura=1.60, naf="moderate"),
    Persona("Diego", 11, "hombre", 34, altura=1.43, naf="low"),
])
resultado = familia.calcular_canasta(dias=7, presupuesto=315, catalog=load_catalog_pickle())
print(resultado["canasta_periodo"])
print(resultado["reparto_periodo"])
print(resultado["comparacion_repartos"])
```

**El presupuesto es el total del período:** Q315 para siete días equivale a Q45
diarios para todo el hogar. Los modelos, porcentajes e historial permanecen en
unidades diarias. `canasta_periodo` y `reparto_periodo` multiplican los gramos,
porciones y costos por los días; no multiplican precios unitarios ni coberturas.
`costo_diario_q` y `costo_total_q` distinguen ambos costos. Al omitir `presupuesto`
se devuelve únicamente la minimización. Si omites `catalog`, se carga el catálogo
procesado predeterminado.

Los parámetros `pesos_nutrientes`, `penalizaciones_min`, `penalizaciones_max`,
`tolerancia_pp`, `paso_fraccion` y `max_iteraciones` permiten ajustar el experimento.
`convergio` y `motivo_parada` explican cómo terminó el ajuste; una solución del solver
puede ser óptima sin que las coberturas hayan alcanzado la tolerancia de equidad.
No se modifican los perfiles originales. Si falta una solución individual, no se
presenta una compra parcial como canasta completa del hogar.

Para una sola persona se pueden usar directamente
`Persona.calculo_canasta_diaria_costo_minimizado(catalog)` y
`Persona.calculo_canasta_diaria_maximizacion_cobertura_nutricional(catalog, presupuesto)`.
El presupuesto de estos metodos es diario e individual; en `Family` es el total
para el hogar y el periodo solicitado.

## Evaluación poblacional y resultados del informe

| Notebook | Propósito | ¿Ejecuta optimización? |
|---|---|---|
| [cba_pipeline.ipynb](notebooks/cba_pipeline.ipynb) | Construir y revisar el catálogo. | No. |
| [cobertura_cba_enigh.ipynb](notebooks/cobertura_cba_enigh.ipynb) | Generar dietas poblacionales, auditar cohortes y evaluar presupuestos. | Sí, en las celdas de modelos y reoptimización. |
| [exploracion_resultados_cobertura_hogares.ipynb](notebooks/exploracion_resultados_cobertura_hogares.ipynb) | Tablas, figuras del informe y casos familiares. | El análisis poblacional usa resultados guardados; las celdas de casos sí optimizan. |
| [comparacion_resultados_guardados.ipynb](notebooks/comparacion_resultados_guardados.ipynb) | Consulta complementaria y diagnósticos de cobertura. | No. |

Para consultar resultados existentes, comienza por el notebook de exploración.
No es necesario repetir toda la evaluación poblacional. Revisa los parámetros
antes de ejecutar todas las celdas: las curvas presupuestarias de la población
completa pueden requerir tiempos prolongados.

### Criterios de comparación

- Las tres estrategias usan hogares con los mismos integrantes elegibles. La
  evaluación incluye mayores de dos años con antropometría y actividad de
  referencia; no representa consumo observado.
- Los indicadores personales aplican el ponderador del hogar a cada integrante.
  Los indicadores familiares y el costo medio lo aplican una sola vez por hogar.
- La cobertura familiar incluye RDD, RPE, IA, mínimos de carbohidratos y fibra y
  límites. Se excluyen registros no evaluables y se utiliza una tolerancia relativa
  de `1e-5`. Estar por debajo de IA no demuestra por sí solo deficiencia nutricional.
- Costo mínimo se calcula sin imponer el costo CBA como tope y su objetivo incluye
  penalizaciones. En la comparación principal, cobertura máxima dispone del costo
  de la CBA ajustada como presupuesto del hogar.
- Las curvas vuelven a optimizar únicamente cobertura máxima; la CBA escala sus
  porciones. Costo mínimo queda fuera de esas curvas. Las muestras presupuestarias
  se analizan separadamente de la población completa.
- La convergencia de `Family` corresponde al criterio de equidad del reparto,
  no a una certificación de optimalidad global de un único modelo familiar.

### Datos y archivos necesarios

Las fuentes se encuentran en `data/raw/`: INE, INCAP y OMS. Si el repositorio se
clona sin todos los datos locales, deben recuperarse antes de ejecutar el flujo
correspondiente.

| Ruta bajo `data/processed/` | Contenido |
|---|---|
| `cba_catalog.pkl` | Catálogo procesado utilizado por el aplicativo. |
| `cobertura_cba_enigh/respaldos_kernel/` | Evaluaciones originales, perfiles, catálogos de la corrida, estados e historiales. |
| `cobertura_cba_enigh/comparacion/` | Costos originales, auditorías y escenarios presupuestarios. |
| `cobertura_cba_enigh/comparacion/tolerancia_numerica/` | Tablas corregidas en CSV y Parquet con control de procedencia. |
| `cobertura_cba_enigh/exploracion_informe/` | Resúmenes CSV y configuración utilizados para el informe. |
| `graficas_comparacion_nutricional_enigh/` | Figuras PNG organizadas por área y tema. |
| `composicion_dietas_casos_enigh/` | Selección, perfiles, cantidades, cambios por alimento, costos y estados de los casos. |

**Los resúmenes exportados no sustituyen todavía al respaldo del kernel.** El
actualizador consulta su manifiesto y las evaluaciones originales. Los casos
cargan familias, catálogos regionales y dietas CBA desde ese respaldo. Conservar
también `comparacion_costos_hogares.csv`, `auditoria_comparacion.csv` y
`exclusiones_comparacion.csv` en la carpeta original `comparacion/`.

Usa únicamente archivos Pickle propios o de procedencia confiable. Los respaldos
voluminosos pueden conservarse fuera de Git, pero deben estar disponibles en las
rutas configuradas. Regenerar el catálogo o cambiar parámetros produce una nueva
ejecución, no necesariamente la corrida documentada.

### Figuras y casos ilustrativos

En el notebook de exploración, `AREA` selecciona `todas`, `rural` o `urbana` para
las comparaciones poblacionales; `NUTRIENTES` permite filtrar nutrientes;
`GUARDAR` activa las exportaciones y `DPI_GRAFICAS` define la resolución (300 dpi).

Dentro de cada área, las figuras se separan en `01_poblacion`, `02_costos`,
`03_cobertura_personas`, `04_cobertura_hogares` y `05_casos`. Reejecutar reemplaza
los archivos del mismo nombre. Las figuras de casos rurales y urbanos están en
sus respectivas carpetas, no en `todas/`.

Los casos seleccionan un hogar de cuatro integrantes evaluados por área mediante
muestreo uniforme con semilla `20261013`. Para el respaldo documentado corresponden
al hogar rural **7373** y al urbano **3191**. Los bloques finales ejecutan
minimización y maximización exclusivamente para estos dos hogares, utilizando
`Persona` y el reparto iterativo de `Family`.

La comparación incluye gramos de compra diarios por producto, costo y variación
porcentual frente a la CBA ajustada. Los alimentos incorporados con referencia cero
no tienen variación porcentual definida. Se conservan estados, historiales y
cantidades por integrante. Las figuras con `tres_estrategias` en su nombre reúnen
la CBA ajustada y ambos modelos.
