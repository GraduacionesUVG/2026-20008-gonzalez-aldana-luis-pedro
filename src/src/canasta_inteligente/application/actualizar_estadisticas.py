"""Regenera comparaciones con tolerancia desde un respaldo, sin ejecutar modelos."""

import hashlib
import json
from pathlib import Path
import pickle
import shutil

import numpy as np
import pandas as pd

from . import estadisticas_nutricionales as estadisticas


VARIABLES = {
    "CBA": "resultados_estadisticos",
    "Costo minimo": "resultados_costo_minimizado",
    "Cobertura maxima": "resultados_cobertura_maximizada",
}


def seleccionar_respaldo(carpeta):
    carpeta = Path(carpeta)
    candidatos = ([carpeta / "manifiesto.json"] if (carpeta / "manifiesto.json").exists()
                  else sorted(carpeta.glob("*/manifiesto.json"), reverse=True))
    for ruta in candidatos:
        m = json.loads(ruta.read_text(encoding="utf-8"))
        if m.get("estado") != "completo":
            continue
        nombres = [m.get("aliases", {}).get(v, v) for v in VARIABLES.values()]
        if all(v in m["variables"] for v in nombres):
            return ruta.parent, m
    raise FileNotFoundError("Se necesita un mismo respaldo completo con las tres dietas.")


def actualizar_comparacion_guardada(carpeta, respaldos):
    """Conserva la cohorte exportada y verifica integrantes, costos y ponderadores.

    Las tablas se guardan en una carpeta distinta; nunca se corrigen porcentajes
    agregados por aproximacion. Solo se reutiliza una salida con la misma fuente
    y version de codigo. Los Pickle deben ser respaldos propios confiables.
    """
    carpeta = Path(carpeta)
    respaldo, manifiesto = seleccionar_respaldo(respaldos)
    fuentes = {e: respaldo / manifiesto["variables"][manifiesto.get("aliases", {}).get(v, v)]["archivo"]
               for e, v in VARIABLES.items()}
    auxiliares = ["comparacion_costos_hogares", "auditoria_comparacion", "exclusiones_comparacion"]
    entradas = [*fuentes.values(), *(carpeta / f"{v}.csv" for v in auxiliares)]
    firma = {
        "tolerancia_relativa": estadisticas.TOLERANCIA_RELATIVA,
        "fuentes": {str(p.resolve()): [p.stat().st_size, p.stat().st_mtime_ns] for p in entradas},
        "codigo": hashlib.sha256(Path(estadisticas.__file__).read_bytes() + Path(__file__).read_bytes()).hexdigest(),
    }
    destino = carpeta / "tolerancia_numerica"
    control = destino / "metodologia.json"
    nombres = [*auxiliares, "comparacion_frecuencias", "comparacion_personas", "comparacion_hogares"]
    if (control.exists() and json.loads(control.read_text(encoding="utf-8")) == firma
            and all((destino / f"{v}.csv").exists() and (destino / f"{v}.parquet").exists() for v in nombres)):
        print("Tablas con tolerancia vigentes:", destino)
        return destino
    destino.mkdir(parents=True, exist_ok=True)
    if control.exists():
        control.unlink()
    costos = pd.read_csv(carpeta / "comparacion_costos_hogares.csv")
    tablas = {"comparacion_frecuencias": [], "comparacion_personas": [], "comparacion_hogares": []}
    integrantes_base = None
    for estrategia, archivo in fuentes.items():
        print("Actualizando estadisticas:", estrategia, flush=True)
        esperado = costos.loc[costos.estrategia.eq(estrategia)].set_index("hogar_id").sort_index()
        if esperado.empty or esperado.index.has_duplicates:
            raise ValueError(f"Cohorte de costos invalida: {estrategia}.")
        with archivo.open("rb") as entrada:
            d = pickle.load(entrada)
        d = d.loc[d.hogar_id.isin(esperado.index)].copy()
        integrantes = d.drop_duplicates(["hogar_id", "persona_id"])
        actual = integrantes.groupby("hogar_id").agg(
            area=("area", "first"), ponderacion=("ponderacion", "first"),
            miembros_evaluados=("persona_id", "size"), costo_diario_q=("costo_diario_q", "sum"),
        ).sort_index()
        pd.testing.assert_frame_equal(actual[["area", "ponderacion", "miembros_evaluados"]],
                                      esperado[["area", "ponderacion", "miembros_evaluados"]], check_dtype=False)
        if not np.allclose(actual.costo_diario_q, esperado.costo_diario_q, rtol=1e-10, atol=1e-8):
            raise ValueError("El respaldo y los CSV tienen costos distintos; no mezclar corridas.")
        ids = pd.MultiIndex.from_frame(integrantes[["hogar_id", "persona_id"]]).sort_values()
        if integrantes_base is None:
            integrantes_base = ids
        elif not ids.equals(integrantes_base):
            raise ValueError("Las estrategias no contienen exactamente los mismos integrantes.")
        tablas["comparacion_frecuencias"].append(estadisticas.resumir_frecuencias_nutricionales(
            d, ["area", "nutriente", "tipo", "criterio"]).assign(estrategia=estrategia))
        tablas["comparacion_personas"].append(estadisticas.contar_personas_por_referencia(d).assign(estrategia=estrategia))
        tablas["comparacion_hogares"].append(estadisticas.evaluar_hogares_por_nutriente(d).assign(estrategia=estrategia))
        del d, integrantes
    for nombre, partes in tablas.items():
        tabla = pd.concat(partes, ignore_index=True)
        tabla.to_parquet(destino / f"{nombre}.parquet", index=False)
        tabla.to_csv(destino / f"{nombre}.csv", index=False)
    for nombre in auxiliares:
        shutil.copy2(carpeta / f"{nombre}.csv", destino / f"{nombre}.csv")
        pd.read_csv(carpeta / f"{nombre}.csv").to_parquet(destino / f"{nombre}.parquet", index=False)
    control.write_text(json.dumps(firma, indent=2), encoding="utf-8")
    print("Tablas actualizadas sin optimizar:", destino)
    return destino
