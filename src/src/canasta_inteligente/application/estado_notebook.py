"""Respaldo de datos y definiciones de un notebook, sin ejecutar sus calculos."""

import ast
from collections import namedtuple
from datetime import datetime
import inspect
import json
from pathlib import Path
import pickle
import types
from uuid import uuid4


FamiliaExpandedGuardada = namedtuple(
    "FamiliaExpandedGuardada", ["Familia", "Ponderacion", "Area", "HogarId"]
)


class _Pickler(pickle.Pickler):
    def reducer_override(self, obj):
        # Los namedtuple creados en __main__ no se pueden abrir en un kernel limpio.
        if isinstance(obj, tuple) and getattr(type(obj), "_fields", ()) == FamiliaExpandedGuardada._fields:
            return FamiliaExpandedGuardada, tuple(obj)
        return NotImplemented


def _definiciones(notebook):
    imports, funciones, aliases = [], [], []
    for celda in notebook["cells"]:
        if celda["cell_type"] != "code":
            continue
        arbol = ast.parse("".join(celda["source"]))
        for nodo in arbol.body:
            if isinstance(nodo, (ast.Import, ast.ImportFrom)):
                imports.append(ast.unparse(nodo))
            elif isinstance(nodo, (ast.FunctionDef, ast.AsyncFunctionDef)):
                funciones.append(ast.unparse(nodo))
            elif isinstance(nodo, ast.Assign) and isinstance(nodo.value, ast.Lambda):
                aliases.append(ast.unparse(nodo))
    return "\n\n".join(dict.fromkeys(imports)) + "\n\n" + "\n\n".join(funciones + aliases)


def guardar_estado(espacio, notebook, carpeta):
    """Guarda variables publicas una a una; informa errores sin ocultar omisiones.

    No guarda historiales IPython, modulos, clases, funciones ni figuras. Las
    funciones/importaciones del notebook en disco se guardan como codigo aparte.
    Cada llamada crea un respaldo distinto, sin sobrescribir los anteriores.
    """
    notebook = Path(notebook)
    destino = Path(carpeta) / (datetime.now().strftime("%Y%m%d_%H%M%S") + "_" + uuid4().hex[:8])
    destino.mkdir(parents=True, exist_ok=False)
    contenido = json.loads(notebook.read_text(encoding="utf-8"))
    (destino / "notebook.ipynb").write_text(json.dumps(contenido, ensure_ascii=False), encoding="utf-8")
    (destino / "definiciones.py").write_text(_definiciones(contenido), encoding="utf-8")
    manifiesto = {"estado": "en_proceso", "variables": {}, "aliases": {}, "omitidas": {}, "errores": {}}
    identidades = {}
    # Copiar solo el mapa de referencias, no los DataFrames completos.
    for nombre, valor in list(espacio.items()):
        if nombre.startswith("_") or nombre in {"In", "Out", "get_ipython", "exit", "quit", "open"}:
            continue
        if isinstance(valor, types.ModuleType) or inspect.isroutine(valor) or isinstance(valor, type):
            manifiesto["omitidas"][nombre] = "Modulo, funcion o clase (no es un resultado)."
            continue
        if type(valor).__module__.startswith(("matplotlib", "IPython")):
            manifiesto["omitidas"][nombre] = "Objeto de interfaz; regenerable desde datos."
            continue
        if id(valor) in identidades:
            manifiesto["aliases"][nombre] = identidades[id(valor)]
            continue
        archivo = f"variable_{len(manifiesto['variables']):04d}.pkl"
        temporal = destino / (archivo + ".tmp")
        try:
            with temporal.open("wb") as salida:
                _Pickler(salida, protocol=pickle.HIGHEST_PROTOCOL).dump(valor)
            temporal.replace(destino / archivo)
            manifiesto["variables"][nombre] = {"archivo": archivo, "tipo": type(valor).__name__}
            identidades[id(valor)] = nombre
            print(f"Guardado: {nombre}", flush=True)
        except Exception as error:
            manifiesto["errores"][nombre] = f"{type(error).__name__}: {error}"
            if temporal.exists():
                temporal.unlink()
        (destino / "manifiesto.json").write_text(json.dumps(manifiesto, indent=2), encoding="utf-8")
    # Guardar tambien aliases de funciones del propio notebook.
    nombres_funciones = {n.name for c in contenido["cells"] if c["cell_type"] == "code"
                         for n in ast.parse("".join(c["source"])).body if isinstance(n, ast.FunctionDef)}
    for nombre, valor in list(espacio.items()):
        if not nombre.startswith("_") and inspect.isfunction(valor) and valor.__name__ in nombres_funciones:
            if nombre != valor.__name__:
                with (destino / "definiciones.py").open("a", encoding="utf-8") as salida:
                    salida.write(f"\n{nombre} = {valor.__name__}\n")
    manifiesto["estado"] = "completo" if not manifiesto["errores"] else "con_errores"
    (destino / "manifiesto.json").write_text(json.dumps(manifiesto, indent=2), encoding="utf-8")
    print(f"Respaldo {manifiesto['estado']}: {destino}")
    return destino


def restaurar_estado(carpeta, espacio):
    """Abre un respaldo propio confiable; pickle y definiciones ejecutan codigo."""
    carpeta = Path(carpeta)
    manifiesto = json.loads((carpeta / "manifiesto.json").read_text(encoding="utf-8"))
    if manifiesto["estado"] != "completo":
        raise ValueError(f"El respaldo no esta completo: {manifiesto['estado']}; revisar manifiesto.json.")
    espacio["FamiliaExpanded"] = FamiliaExpandedGuardada
    # Solo importaciones y definiciones; nunca se ejecutan celdas de optimizacion.
    exec(compile((carpeta / "definiciones.py").read_text(encoding="utf-8"), "definiciones.py", "exec"), espacio)
    for nombre, registro in manifiesto["variables"].items():
        with (carpeta / registro["archivo"]).open("rb") as entrada:
            espacio[nombre] = pickle.load(entrada)
    for nombre, original in manifiesto["aliases"].items():
        espacio[nombre] = espacio[original]
    print(f"Restauradas {len(manifiesto['variables']) + len(manifiesto['aliases'])} variables, sin recalcular dietas.")
    return manifiesto
