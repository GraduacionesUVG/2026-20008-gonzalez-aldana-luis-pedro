"""Cohortes completas y ejecucion por presupuesto del analisis ENIGH."""

import json
from pathlib import Path

import numpy as np
import pandas as pd


def auditar_cohorte_comun(base, alternativas):
    """Exige los mismos integrantes, no solo la misma cantidad, por hogar.

    base contiene la poblacion elegible (mayores de dos anios). Las
    alternativas contienen exclusivamente evaluaciones con solucion valida.
    No se imputan dietas ni se redistribuyen los ponderadores excluidos.
    """
    claves = ["hogar_id", "persona_id"]
    miembros = base[claves + ["area", "ponderacion"]].drop_duplicates()
    if miembros.duplicated(claves).any() or miembros[claves].isna().any().any():
        raise ValueError("Identificadores o metadatos inconsistentes en la poblacion base.")
    if (miembros.groupby("hogar_id")[["area", "ponderacion"]].nunique() > 1).any().any():
        raise ValueError("Area y ponderacion deben ser constantes por hogar.")
    if not np.isfinite(miembros.ponderacion).all() or miembros.ponderacion.le(0).any():
        raise ValueError("Los ponderadores deben ser positivos y finitos.")
    esperados = miembros.groupby("hogar_id").persona_id.agg(set)
    auditoria = miembros.groupby("hogar_id").agg(
        area=("area", "first"), ponderacion=("ponderacion", "first"),
        miembros_esperados=("persona_id", "size"),
    )
    columnas = []
    for nombre, datos in alternativas.items():
        pares = datos[claves].drop_duplicates()
        observados = pares.groupby("hogar_id").persona_id.agg(set)
        columna = f"completo_{nombre}"
        auditoria[columna] = [
            ids == observados.get(hogar, set()) for hogar, ids in esperados.items()
        ]
        columnas.append(columna)
    auditoria["incluido"] = auditoria[columnas].all(axis=1)
    auditoria["motivo_exclusion"] = [
        "; ".join(c.removeprefix("completo_") for c in columnas if not fila[c])
        for _, fila in auditoria.iterrows()
    ]
    return auditoria.index[auditoria.incluido], auditoria.reset_index()


def resumir_exclusiones(auditoria):
    """Conteos muestrales y expandidos, sin recalibrar ponderaciones."""
    datos = auditoria.assign(
        personas_expandidas=auditoria.miembros_esperados * auditoria.ponderacion
    )
    resumen = datos.groupby(["area", "incluido"], as_index=False).agg(
        hogares=("hogar_id", "size"), personas=("miembros_esperados", "sum"),
        hogares_expandidos=("ponderacion", "sum"),
        personas_expandidas=("personas_expandidas", "sum"),
    )
    for columna in ["hogares", "personas", "hogares_expandidos", "personas_expandidas"]:
        resumen[f"pct_{columna}_area"] = (
            100 * resumen[columna] / resumen.groupby("area")[columna].transform("sum")
        )
    return resumen


def reoptimizar_por_presupuesto(familias, factores, optimizar, carpeta, **parametros):
    """Resuelve cada punto y guarda el detalle incrementalmente en Parquet.

    No reutiliza resultados guardados: evita caches de catalogos o parametros
    anteriores. Devuelve rutas y membresias; no acumula todos los detalles
    nutricionales en memoria. Las excepciones de ejecucion se propagan.
    """
    factores = np.unique(np.asarray(factores, dtype=float))
    if (not len(factores) or not np.isfinite(factores).all()
            or ((factores <= 0) | (factores > 1)).any()):
        raise ValueError("Usa al menos un factor finito mayor que cero y hasta uno.")
    familias = list(familias)
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    metadatos = {"estado": "en_proceso", "factores": factores.tolist(),
                 "hogares_solicitados": len(familias), "parametros": parametros}
    (carpeta / "ejecucion.json").write_text(json.dumps(metadatos, indent=2), encoding="utf-8")
    pd.DataFrame(columns=["factor", "ruta"]).to_csv(carpeta / "puntos_ejecutados.csv", index=False)
    rutas, membresias = {}, {}
    for i, factor in enumerate(factores):
        print(f"Reoptimizando cobertura: {100 * factor:g}% ({i + 1}/{len(factores)})", flush=True)
        detalle, estados, resumen, historial = optimizar(
            familias, factor_presupuesto=float(factor), **parametros
        )
        punto = carpeta / f"punto_{i:02d}"
        punto.mkdir(exist_ok=True)
        for nombre, tabla in [("evaluaciones", detalle), ("estados", estados),
                              ("resumen_ajuste", resumen), ("historial_ajuste", historial)]:
            tabla.assign(presupuesto_pct=100 * factor).to_parquet(punto / f"{nombre}.parquet", index=False)
        rutas[float(factor)] = punto / "evaluaciones.parquet"
        membresias[f"presupuesto_{100 * factor:g}"] = detalle[["hogar_id", "persona_id"]].drop_duplicates()
        pd.DataFrame([{"factor": f, "ruta": str(p)} for f, p in rutas.items()]).to_csv(
            carpeta / "puntos_ejecutados.csv", index=False
        )
    metadatos["estado"] = "completa"
    (carpeta / "ejecucion.json").write_text(json.dumps(metadatos, indent=2), encoding="utf-8")
    return rutas, membresias
