"""Validacion y presentacion para Tkinter; los modelos pertenecen a Persona."""

from copy import deepcopy
from math import isfinite
from pathlib import Path
import pandas as pd
from canasta_inteligente.application.cba_pipeline import load_catalog_pickle
from canasta_inteligente.domain.persona import Persona
from canasta_inteligente.nutrition.service import evaluacion_de_requerimientos_diarios
from canasta_inteligente.nutrition.evaluation import Peso


def preparar_consulta(persona):
    """Calcula referencias sin modificar el perfil recibido."""
    perfil = deepcopy(persona)
    requisitos = evaluacion_de_requerimientos_diarios(perfil)
    return {
        'persona': perfil,
        # Igual que el notebook: conservar la evaluación para poder inspeccionarla.
        # El servicio ya usa este peso antes de calcular energía y macronutrientes.
        'evaluacion_peso': Peso.evaluacion_peso(perfil),
        'requerimientos': requisitos,
        'escenarios_minimizacion': perfil.construir_escenarios(requisitos),
        'escenarios_maximizacion': perfil.construir_escenarios(requisitos, maximizar=True),
    }

def validar_catalogo(catalog, escenarios):
    """Rechaza datos incompletos; no convierte nutrientes desconocidos en cero."""
    if not len(catalog):
        raise ValueError('El catálogo está vacío.')
    nutrientes = set().union(*(set(r) for r in escenarios.values())) - {'carne_g'}
    for food in catalog:
        get_latest_price_any_region(food)
        if food.nutrition is None:
            raise ValueError(f'{food.name} no tiene información nutricional.')
        datos = food.nutrition.values_per_100g
        for nombre in nutrientes | {'fraccion_comestible_pct'}:
            valor = datos.get(nombre)
            if valor is None or not isfinite(valor) or valor < 0:
                raise ValueError(f'{food.name}: falta un valor válido para {nombre}.')
        if not 0 < datos['fraccion_comestible_pct'] <= 1:
            raise ValueError(f'{food.name}: la fracción comestible debe estar entre 0 y 1.')

def tabla_nutrientes(resultado):
    """Compara aportes y límites; convierte las porciones de carne a gramos."""
    filas = []
    if resultado['estado'] != 'Optimal':
        return pd.DataFrame()
    for nutriente, limites in resultado['restricciones'].items():
        escala = 100 if nutriente == 'carne_g' else 1
        meta = limites.get('meta', limites.get('min'))
        aporte = resultado['aportes'][nutriente]
        referencia = meta * escala if meta is not None else None
        filas.append({
            'nutriente': nutriente,
            'aporte': aporte,
            'meta': referencia,
            'minimo': limites['min'] * escala if 'min' in limites else None,
            'maximo': limites['max'] * escala if 'max' in limites else None,
            'referencia_flexible': limites.get('ct'),
            'cobertura_pct': min(100, max(0, aporte / referencia * 100))
            if referencia is not None and referencia > 0 else None,
            'deficit': max(0, referencia - aporte) if referencia is not None else None,
        })
    return pd.DataFrame(filas)

def get_latest_price_any_region(food):
    """Ultimo precio general; en su ausencia, urbano y luego rural."""
    for region in ('general', 'urbana', 'rural'):
        point = food.price_summary(region=region)['latest']
        if point is not None:
            price = point.cost_per_gram
            if price is None or not isfinite(price) or price <= 0:
                raise ValueError(f'Precio invalido para {food.name} en {region}.')
            return price
    raise ValueError(f'{food.name} no tiene precios disponibles.')


def numero(texto, nombre, minimo=0, estricto=False, maximo=None, entero=False):
    try:
        valor = float(str(texto).strip().replace(',', '.'))
    except ValueError:
        raise ValueError(f'{nombre}: ingresa un número válido.') from None
    if (not isfinite(valor) or valor < minimo or (estricto and valor == minimo)
            or (maximo is not None and valor > maximo) or (entero and not valor.is_integer())):
        limite = 'mayor que' if estricto else 'mayor o igual a'
        raise ValueError(f'{nombre}: debe ser {limite} {minimo}'
                         + (f' y menor o igual a {maximo}' if maximo is not None else '')
                         + (' y entero.' if entero else '.'))
    return int(valor) if entero else valor


def leer_pesos(texto):
    pesos = {}
    for linea in texto.splitlines():
        if not linea.strip():
            continue
        nombre, separador, valor = linea.partition('=')
        nombre = nombre.strip()
        if not separador or not nombre:
            raise ValueError('Escribe cada peso como nutriente = valor, uno por línea.')
        if nombre in pesos:
            raise ValueError(f'El peso de {nombre} aparece más de una vez.')
        pesos[nombre] = numero(valor, f'Peso de {nombre}')
    return pesos


def crear_persona(datos):
    mujer = datos['sexo'] == 'mujer'
    embarazo = mujer and datos['embarazo']
    lactancia = mujer and datos['lactancia']
    return Persona(
        nombre=datos['nombre'].strip() or 'Persona demo',
        edad=numero(datos['edad'], 'Edad'),
        sexo=datos['sexo'],
        peso=numero(datos['peso'], 'Peso', estricto=True),
        altura=numero(datos['altura'], 'Talla', estricto=True),
        naf={'Baja': 'low', 'Moderada': 'moderate', 'Alta': 'high'}[datos['actividad']],
        exposicion_solar_suficiente=datos['solar'],
        padece_sudoracion_profusa=datos['sudoracion'],
        esta_embarazada=embarazo,
        esta_en_lactancia=lactancia,
        peso_preembarazo=numero(datos['peso_previo'], 'Peso previo', estricto=True)
        if embarazo or lactancia else None,
        mes_de_embarazo=numero(datos['mes_embarazo'], 'Mes de embarazo', minimo=1,
                              maximo=9, entero=True) if embarazo else None,
        mes_de_lactancia=numero(datos['mes_lactancia'], 'Mes de lactancia', minimo=1,
                               entero=True) if lactancia else None,
        reservas_de_energia_maternales=embarazo and datos['reservas'],
    )
