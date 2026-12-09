"""Perfiles artificiales con el peso de referencia del evaluador existente."""

from math import isfinite, isclose
from pathlib import Path

import pandas as pd

from ..domain.persona import Persona
from ..nutrition.evaluation._implementation import Peso


def cargar_alturas_oms(data_dir: str | Path) -> pd.DataFrame:
    """Medianas de longitud/talla en metros, por sexo y mes, hasta 228 meses.

    Conserva longitud recostada a los 24 meses, como la rama <=24 de Peso.
    Los archivos se leen localmente; no descarga datos al ejecutar el notebook.
    """
    filas = []
    for sexo, etiqueta in (("hombre", "boys"), ("mujer", "girls")):
        for nombre, minimo, maximo in (
            (f"lhfa_{etiqueta}_0-to-2-years_zscores.xlsx", 0, 24),
            (f"lhfa_{etiqueta}_2-to-5-years_zscores.xlsx", 25, 60),
            (f"hfa-{etiqueta}-z-who-2007-exp.xlsx", 61, 228),
        ):
            tabla = pd.read_excel(Path(data_dir) / nombre)
            tabla.columns = tabla.columns.str.strip()
            tabla = tabla.loc[tabla["Month"].between(minimo, maximo)]
            for mes, mediana in tabla[["Month", "M"]].itertuples(index=False, name=None):
                filas.append({
                    "sexo": sexo, "edad_meses": int(mes),
                    "altura_m": float(mediana) / 100, "fuente_altura": nombre,
                })
    resultado = pd.DataFrame(filas).set_index(["sexo", "edad_meses"]).sort_index()
    esperados = {(sexo, mes) for sexo in ("hombre", "mujer") for mes in range(229)}
    if not resultado.index.is_unique or set(resultado.index) != esperados:
        raise ValueError("Las referencias de talla deben cubrir una vez cada sexo y mes de 0 a 228.")
    if not resultado["altura_m"].map(lambda x: isfinite(x) and x > 0).all():
        raise ValueError("Las estaturas de referencia deben ser positivas y finitas.")
    return resultado


def crear_persona_referencia(nombre, edad, sexo, altura, naf="low"):
    """Devuelve (Persona, evaluación de peso) con peso de referencia, no observado.

    Reutiliza Peso.evaluacion_peso para seleccionar la mediana de peso por
    longitud/talla, la mediana de IMC por edad o el IMC adulto de referencia.
    No imputa embarazo ni lactancia. La estatura es un supuesto del llamador.
    """
    edad, altura = float(edad), float(altura)
    if not isfinite(edad) or edad < 0:
        raise ValueError("La edad debe ser finita y no negativa.")
    if not isfinite(altura) or altura <= 0:
        raise ValueError("La altura debe ser positiva y finita, en metros.")
    # La evaluación expone peso_de_referencia independientemente del peso
    # ingresado. El valor provisional solo sirve para consultar esa referencia.
    persona = Persona(nombre, edad, sexo, peso=1.0, naf=naf, altura=altura)
    referencia = Peso.evaluacion_peso(persona)["peso_de_referencia"]
    if referencia is None or not isfinite(referencia) or referencia <= 0:
        raise ValueError("El evaluador no devolvió un peso de referencia válido.")
    persona.peso = referencia
    evaluacion = Peso.evaluacion_peso(persona)
    if evaluacion["requiere_intervencion_profesional"]:
        raise ValueError("El peso de referencia no quedó dentro del rango del evaluador.")
    if not isclose(evaluacion["peso_para_calculos"], referencia, rel_tol=1e-12):
        raise ValueError("El evaluador cambió el peso de referencia para los cálculos.")
    persona.peso_para_calculos = evaluacion["peso_para_calculos"]
    return persona, evaluacion
