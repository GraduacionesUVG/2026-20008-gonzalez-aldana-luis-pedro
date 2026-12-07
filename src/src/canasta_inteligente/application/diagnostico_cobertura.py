"""Sensibilidad numerica de las comparaciones nutricionales, sin resolver dietas."""

import json
from pathlib import Path
import pickle

import numpy as np
import pandas as pd


def cargar_detalle_respaldo(carpeta, variable="resultados_costo_minimizado"):
    """Lee solo una variable de un respaldo propio completo, sin restaurar funciones."""
    carpeta = Path(carpeta)
    candidatos = ([carpeta / "manifiesto.json"] if (carpeta / "manifiesto.json").exists()
                  else sorted(carpeta.glob("*/manifiesto.json"), reverse=True))
    for ruta in candidatos:
        manifiesto = json.loads(ruta.read_text(encoding="utf-8"))
        if manifiesto.get("estado") != "completo":
            continue
        nombre = manifiesto.get("aliases", {}).get(variable, variable)
        registro = manifiesto.get("variables", {}).get(nombre)
        if registro:
            with (ruta.parent / registro["archivo"]).open("rb") as archivo:
                datos = pickle.load(archivo)
            if not isinstance(datos, pd.DataFrame):
                raise ValueError(f"{variable} no es una tabla.")
            print("Detalle leido de:", ruta.parent)
            return datos
    raise FileNotFoundError(f"No hay respaldo completo con {variable} en {carpeta}.")


def diagnosticar_cobertura(datos, tolerancia_relativa=1e-5):
    """Tolera diferencias <= referencia * tolerancia, sin cambiar los aportes.

    Usa solo referencias positivas y aporta conteos estrictos y tolerantes,
    tanto personales como de hogares con algun integrante afectado.
    """
    if not np.isfinite(tolerancia_relativa) or not 0 <= tolerancia_relativa < 1:
        raise ValueError("La tolerancia debe ser finita, entre cero y uno (excluido).")
    columnas = ["hogar_id", "persona_id", "area", "ponderacion", "nutriente", "tipo",
                "criterio", "aporte", "objetivo"]
    d = datos[columnas].copy()
    d = d.loc[~d.nutriente.str.startswith("energia", na=False)].copy()
    claves = ["nutriente", "tipo", "criterio"]
    if d.duplicated(["hogar_id", "persona_id", *claves]).any():
        raise ValueError("Hay evaluaciones duplicadas por persona y referencia.")
    if not d.tipo.isin(["minimo", "maximo"]).all():
        raise ValueError("Tipo de referencia desconocido.")
    if not np.isfinite(d.ponderacion).all() or d.ponderacion.le(0).any():
        raise ValueError("Ponderadores invalidos.")
    if d.groupby("hogar_id").ponderacion.nunique().gt(1).any():
        raise ValueError("El ponderador cambia dentro del hogar.")
    d["evaluable"] = (np.isfinite(d.aporte) & np.isfinite(d.objetivo)
                      & d.objetivo.gt(0) & d.aporte.ge(0))
    d["cobertura_pct"] = (100 * d.aporte / d.objetivo).where(d.evaluable)
    d["desviacion"] = np.where(d.tipo.eq("minimo"), d.objetivo - d.aporte, d.aporte - d.objetivo)
    d["desviacion_pct_referencia"] = (100 * d.desviacion / d.objetivo).where(d.evaluable)
    d["margen_numerico"] = d.objetivo * tolerancia_relativa
    d["caso_estricto"] = d.evaluable & d.desviacion.gt(0)
    d["caso_con_tolerancia"] = d.evaluable & d.desviacion.gt(d.margen_numerico)
    d["solo_diferencia_numerica"] = d.caso_estricto & ~d.caso_con_tolerancia
    d["peso_evaluable"] = d.ponderacion.where(d.evaluable, 0)
    d["peso_estricto"] = d.ponderacion.where(d.caso_estricto, 0)
    d["peso_tolerancia"] = d.ponderacion.where(d.caso_con_tolerancia, 0)
    personas = d.groupby(claves, as_index=False).agg(
        registros=("persona_id", "size"), n_evaluados=("evaluable", "sum"),
        n_casos_estrictos=("caso_estricto", "sum"), n_casos_tolerancia=("caso_con_tolerancia", "sum"),
        n_solo_numericos=("solo_diferencia_numerica", "sum"),
        poblacion_evaluable=("peso_evaluable", "sum"), peso_estricto=("peso_estricto", "sum"),
        peso_tolerancia=("peso_tolerancia", "sum"),
    )
    personas["pct_estricto"] = 100 * personas.peso_estricto / personas.poblacion_evaluable.replace(0, np.nan)
    personas["pct_tolerancia"] = 100 * personas.peso_tolerancia / personas.poblacion_evaluable.replace(0, np.nan)
    h = d.groupby(["hogar_id", *claves], as_index=False).agg(
        ponderacion=("ponderacion", "first"), evaluable=("evaluable", "any"),
        estricto=("caso_estricto", "any"), tolerante=("caso_con_tolerancia", "any"),
    )
    h["peso_evaluable"] = h.ponderacion.where(h.evaluable, 0)
    h["peso_estricto"] = h.ponderacion.where(h.estricto, 0)
    h["peso_tolerancia"] = h.ponderacion.where(h.tolerante, 0)
    hogares = h.groupby(claves, as_index=False).agg(
        hogares_evaluables=("evaluable", "sum"), hogares_estrictos=("estricto", "sum"),
        hogares_tolerancia=("tolerante", "sum"), peso_evaluable=("peso_evaluable", "sum"),
        peso_estricto=("peso_estricto", "sum"), peso_tolerancia=("peso_tolerancia", "sum"),
    )
    hogares["pct_estricto"] = 100 * hogares.peso_estricto / hogares.peso_evaluable.replace(0, np.nan)
    hogares["pct_tolerancia"] = 100 * hogares.peso_tolerancia / hogares.peso_evaluable.replace(0, np.nan)
    casos = d.loc[d.caso_estricto, columnas + ["cobertura_pct", "desviacion", "desviacion_pct_referencia",
                 "margen_numerico", "caso_con_tolerancia", "solo_diferencia_numerica"]].copy()
    return personas, hogares, casos.sort_values("desviacion_pct_referencia", ascending=False)
