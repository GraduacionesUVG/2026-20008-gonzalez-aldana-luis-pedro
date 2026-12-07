"""Criterio numerico compartido por tablas, histogramas y curvas poblacionales."""
import numpy as np
import pandas as pd

TOLERANCIA_RELATIVA = 1e-5  # 0.001 % de cada referencia; no cambia aportes ni costos.


def debajo_referencia(aporte, objetivo):
    return (np.isfinite(aporte) & np.isfinite(objetivo) & (objetivo >= 0)
            & ((objetivo - aporte) > TOLERANCIA_RELATIVA * np.abs(objetivo)))


def supera_referencia(aporte, objetivo):
    return (np.isfinite(aporte) & np.isfinite(objetivo) & (objetivo >= 0)
            & ((aporte - objetivo) > TOLERANCIA_RELATIVA * np.abs(objetivo)))


def alcanza_referencia(aporte, objetivo):
    return (np.isfinite(aporte) & np.isfinite(objetivo) & (objetivo >= 0)
            & ~debajo_referencia(aporte, objetivo))


def no_supera_referencia(aporte, objetivo):
    return (np.isfinite(aporte) & np.isfinite(objetivo) & (objetivo >= 0)
            & ~supera_referencia(aporte, objetivo))


def resumir_frecuencias_nutricionales(datos, grupos):
    validos = (np.isfinite(datos['aporte']) & np.isfinite(datos['objetivo'])
               & datos['aporte'].ge(0) & datos['objetivo'].gt(0))
    d = datos.loc[validos].copy()
    d['cumple'] = np.where(d['tipo'].eq('maximo'), no_supera_referencia(d['aporte'], d['objetivo']), alcanza_referencia(d['aporte'], d['objetivo']))
    d['supera'] = supera_referencia(d['aporte'], d['objetivo'])
    d['peso_cumple'] = d['ponderacion'] * d['cumple']
    d['peso_supera'] = d['ponderacion'] * d['supera']
    d['aporte_ponderado'] = d['ponderacion'] * d['aporte']
    d['ratio'] = d['aporte'].div(d['objetivo'].where(d['objetivo'] > 0))
    d['peso_ratio'] = d['ponderacion'].where(d['ratio'].notna(), 0)
    d['ratio_ponderado'] = d['ratio'].fillna(0) * d['peso_ratio']
    resumen = d.groupby(grupos, as_index=False).agg(n_evaluados=('persona_id', 'size'), n_cumplen=('cumple', 'sum'), n_superan=('supera', 'sum'), poblacion_evaluada=('ponderacion', 'sum'), poblacion_cumple=('peso_cumple', 'sum'), poblacion_supera=('peso_supera', 'sum'), aporte_medio=('aporte', 'mean'), suma_aporte_ponderado=('aporte_ponderado', 'sum'), suma_ratio_ponderado=('ratio_ponderado', 'sum'), peso_ratio=('peso_ratio', 'sum'))
    resumen['pct_cumplen'] = 100 * resumen['poblacion_cumple'] / resumen['poblacion_evaluada']
    resumen['pct_superan'] = 100 * resumen['poblacion_supera'] / resumen['poblacion_evaluada']
    resumen['aporte_medio_ponderado'] = resumen['suma_aporte_ponderado'] / resumen['poblacion_evaluada']
    resumen['cobertura_media_pct'] = 100 * resumen['suma_ratio_ponderado'] / resumen['peso_ratio'].replace(0, np.nan)
    return resumen.drop(columns=['suma_aporte_ponderado', 'suma_ratio_ponderado', 'peso_ratio'])


def contar_personas_por_referencia(resultados):
    seleccion = resultados.loc[~resultados['nutriente'].str.startswith('energia', na=False) & (resultados['tipo'].eq('minimo') & resultados['criterio'].isin(['rdd', 'rpe']) | resultados['tipo'].eq('maximo'))].copy()
    claves = ['hogar_id', 'persona_id', 'nutriente', 'tipo', 'criterio']
    if seleccion.duplicated(claves).any():
        raise ValueError('Hay evaluaciones duplicadas por persona y criterio.')
    if not np.isfinite(seleccion['ponderacion']).all() or seleccion['ponderacion'].le(0).any():
        raise ValueError('Los ponderadores deben ser positivos y finitos.')
    seleccion['condicion'] = np.where(seleccion['tipo'].eq('maximo'), 'Por encima del limite', 'Por debajo de ' + seleccion['criterio'].str.upper())
    seleccion['evaluable'] = np.isfinite(seleccion['aporte']) & np.isfinite(seleccion['objetivo']) & seleccion['objetivo'].gt(0) & seleccion['aporte'].ge(0)
    seleccion['caso'] = seleccion['evaluable'] & np.where(seleccion['tipo'].eq('maximo'), supera_referencia(seleccion['aporte'], seleccion['objetivo']), debajo_referencia(seleccion['aporte'], seleccion['objetivo']))
    seleccion['peso_evaluable'] = seleccion['ponderacion'].where(seleccion['evaluable'], 0)
    seleccion['peso_caso'] = seleccion['ponderacion'].where(seleccion['caso'], 0)
    conteos_por_nutriente = seleccion.groupby(['nutriente', 'condicion'], as_index=False, sort=True).agg(n_registros=('persona_id', 'size'), n_evaluados=('evaluable', 'sum'), n_personas=('caso', 'sum'), poblacion_evaluable=('peso_evaluable', 'sum'), poblacion_estimada=('peso_caso', 'sum'))
    conteos_por_nutriente['n_excluidos'] = conteos_por_nutriente.pop('n_registros') - conteos_por_nutriente['n_evaluados']
    conteos_por_nutriente['porcentaje_muestra'] = 100 * conteos_por_nutriente['n_personas'] / conteos_por_nutriente['n_evaluados'].replace(0, np.nan)
    conteos_por_nutriente['porcentaje_ponderado'] = 100 * conteos_por_nutriente['poblacion_estimada'] / conteos_por_nutriente['poblacion_evaluable'].replace(0, np.nan)
    conteos_por_nutriente = conteos_por_nutriente[['nutriente', 'condicion', 'n_evaluados', 'n_excluidos', 'n_personas', 'porcentaje_muestra', 'poblacion_evaluable', 'poblacion_estimada', 'porcentaje_ponderado']]
    return conteos_por_nutriente


def evaluar_hogares_por_nutriente(resultados):
    """Indicadores del hogar en la dieta base, sin variar el presupuesto."""
    datos = resultados.loc[~resultados['nutriente'].str.startswith('energia', na=False)].copy()
    claves_persona = ['hogar_id', 'persona_id']
    if datos.duplicated(claves_persona + ['nutriente', 'tipo', 'criterio']).any():
        raise ValueError('Hay evaluaciones duplicadas por persona y criterio.')
    if (datos.groupby('hogar_id')[['area', 'ponderacion']].nunique() > 1).any().any():
        raise ValueError('El area y el ponderador deben ser constantes dentro del hogar.')
    personas = datos.drop_duplicates(claves_persona)
    hogares = personas.groupby('hogar_id', as_index=False).agg(area=('area', 'first'), ponderacion=('ponderacion', 'first'), miembros_en_analisis=('persona_id', 'size'))
    datos = datos.loc[(datos['tipo'].eq('minimo') & datos['criterio'].isin(['rdd', 'rpe', 'ia', 'min'])) | datos['tipo'].eq('maximo')].copy()
    datos['evaluable'] = np.isfinite(datos['aporte']) & np.isfinite(datos['objetivo']) & datos['objetivo'].gt(0) & datos['aporte'].ge(0)
    datos['afectado'] = datos['evaluable'] & np.where(datos['tipo'].eq('maximo'), supera_referencia(datos['aporte'], datos['objetivo']), debajo_referencia(datos['aporte'], datos['objetivo']))
    referencias = ['nutriente', 'tipo', 'criterio']
    conteos = datos.groupby(['hogar_id', *referencias], as_index=False).agg(miembros_evaluables=('evaluable', 'sum'), miembros_afectados=('afectado', 'sum'))
    tabla = hogares.merge(datos[referencias].drop_duplicates(), how='cross').merge(conteos, on=['hogar_id', *referencias], how='left', validate='one_to_one')
    for columna in ['miembros_evaluables', 'miembros_afectados']:
        tabla[columna] = tabla[columna].fillna(0).astype(int)
    tabla['condicion'] = np.where(tabla['tipo'].eq('maximo'), 'Por encima del limite', 'Por debajo de ' + tabla['criterio'].str.upper())
    tabla['miembros_no_evaluables'] = tabla['miembros_en_analisis'] - tabla['miembros_evaluables']
    tabla['miembros_por_debajo'] = tabla['miembros_afectados'].where(tabla['tipo'].eq('minimo')).astype('Int64')
    tabla['miembros_por_encima'] = tabla['miembros_afectados'].where(tabla['tipo'].eq('maximo')).astype('Int64')
    tabla['porcentaje_miembros_afectados'] = 100 * tabla['miembros_afectados'] / tabla['miembros_evaluables'].replace(0, np.nan)
    evaluable = tabla['miembros_evaluables'].gt(0)
    tabla['algun_miembro_afectado'] = tabla['miembros_afectados'].gt(0).astype('boolean').where(evaluable)
    tabla['todos_evaluables_afectados'] = tabla['miembros_afectados'].eq(tabla['miembros_evaluables']).astype('boolean').where(evaluable)
    return tabla.sort_values(['hogar_id', *referencias]).reset_index(drop=True)


def calcular_curvas_presupuesto(resultados, factores):
    """Escala proporcionalmente aportes y costo; mantiene las referencias."""
    factores = np.unique(np.asarray(factores, dtype=float))
    if not len(factores) or not np.isfinite(factores).all() or ((factores < 0) | (factores > 1)).any():
        raise ValueError('Usa factores finitos entre 0 y 1.')
    datos = resultados.loc[~resultados['nutriente'].str.startswith('energia', na=False) & (resultados['tipo'].eq('minimo') & resultados['criterio'].isin(['rdd', 'rpe', 'ia']) | resultados['tipo'].eq('maximo'))].copy()
    if datos.duplicated(['hogar_id', 'persona_id', 'nutriente', 'tipo', 'criterio']).any():
        raise ValueError('Hay evaluaciones duplicadas por persona y criterio.')
    if not np.isfinite(datos['ponderacion']).all() or datos['ponderacion'].le(0).any():
        raise ValueError('Los ponderadores deben ser positivos y finitos.')
    filas = []
    for (nutriente, tipo, criterio), grupo in datos.groupby(['nutriente', 'tipo', 'criterio']):
        validos = np.isfinite(grupo['aporte']) & np.isfinite(grupo['objetivo']) & grupo['aporte'].ge(0) & grupo['objetivo'].gt(0)
        aporte = grupo.loc[validos, 'aporte'].to_numpy()
        objetivo = grupo.loc[validos, 'objetivo'].to_numpy()
        pesos = grupo.loc[validos, 'ponderacion'].to_numpy()
        for factor in factores:
            casos = supera_referencia(aporte * factor, objetivo) if tipo == 'maximo' else alcanza_referencia(aporte * factor, objetivo)
            n = len(aporte)
            poblacion = pesos.sum()
            afectados = pesos[casos].sum()
            filas.append({'nutriente': nutriente, 'tipo': tipo, 'criterio': criterio, 'presupuesto_pct': 100 * factor, 'evento': 'Superan el limite' if tipo == 'maximo' else 'Alcanzan la referencia', 'n_evaluados': n, 'n_excluidos': int((~validos).sum()), 'n_personas': int(casos.sum()), 'poblacion_estimada': afectados, 'poblacion_evaluable': poblacion, 'porcentaje_muestra': 100 * casos.sum() / n if n else np.nan, 'porcentaje_ponderado': 100 * afectados / poblacion if poblacion else np.nan})
    return pd.DataFrame(filas, columns=['nutriente', 'tipo', 'criterio', 'presupuesto_pct', 'evento', 'n_evaluados', 'n_excluidos', 'n_personas', 'poblacion_estimada', 'poblacion_evaluable', 'porcentaje_muestra', 'porcentaje_ponderado'])


def calcular_curvas_hogares(resultados, factores):
    """Porcentajes de hogares, ponderados una vez por hogar y referencia."""
    factores = np.unique(np.asarray(factores, dtype=float))
    if not len(factores) or not np.isfinite(factores).all() or ((factores < 0) | (factores > 1)).any():
        raise ValueError('Usa factores finitos entre 0 y 1.')
    datos = resultados.loc[~resultados['nutriente'].str.startswith('energia', na=False)].copy()
    claves = ['hogar_id', 'persona_id', 'nutriente', 'tipo', 'criterio']
    if datos[claves].isna().any().any() or datos.duplicated(claves).any():
        raise ValueError('Hay identificadores ausentes o evaluaciones duplicadas.')
    if not np.isfinite(datos['ponderacion']).all() or datos['ponderacion'].le(0).any():
        raise ValueError('Los ponderadores deben ser positivos y finitos.')
    if datos.groupby('hogar_id')['ponderacion'].nunique().gt(1).any():
        raise ValueError('El ponderador debe ser constante dentro de cada hogar.')
    pesos_hogares = datos.drop_duplicates('hogar_id').set_index('hogar_id')['ponderacion']
    datos = datos.loc[datos['tipo'].eq('minimo') & datos['criterio'].isin(['rdd', 'rpe', 'ia', 'min']) | datos['tipo'].eq('maximo')]
    filas = []
    for (nutriente, tipo, criterio), grupo in datos.groupby(['nutriente', 'tipo', 'criterio']):
        validos = np.isfinite(grupo['aporte']) & np.isfinite(grupo['objetivo']) & grupo['aporte'].ge(0) & grupo['objetivo'].gt(0)
        evaluables = grupo.loc[validos, ['hogar_id', 'aporte', 'objetivo']]
        for factor in factores:
            casos = evaluables.assign(afectado=supera_referencia(evaluables['aporte'] * factor, evaluables['objetivo']) if tipo == 'maximo' else debajo_referencia(evaluables['aporte'] * factor, evaluables['objetivo']))
            hogares = casos.groupby('hogar_id')['afectado'].agg(['any', 'all'])
            pesos = pesos_hogares.reindex(hogares.index)
            eventos = [('alguno_encima', 'any')] if tipo == 'maximo' else [('alguno_debajo', 'any'), ('todos_debajo', 'all')]
            for indicador, columna in eventos:
                n_casos = int(hogares[columna].sum())
                peso_casos = pesos.loc[hogares[columna]].sum()
                denominador = pesos.sum()
                filas.append({'nutriente': nutriente, 'tipo': tipo, 'criterio': criterio, 'indicador': indicador, 'presupuesto_pct': 100 * factor, 'n_hogares_evaluables': len(hogares), 'n_hogares_sin_evaluables': len(pesos_hogares) - len(hogares), 'n_hogares_afectados': n_casos, 'hogares_expandidos_evaluables': denominador, 'hogares_expandidos_afectados': peso_casos, 'porcentaje_muestra': 100 * n_casos / len(hogares) if len(hogares) else np.nan, 'porcentaje_ponderado': 100 * peso_casos / denominador if denominador else np.nan})
    return pd.DataFrame(filas, columns=['nutriente', 'tipo', 'criterio', 'indicador', 'presupuesto_pct', 'n_hogares_evaluables', 'n_hogares_sin_evaluables', 'n_hogares_afectados', 'hogares_expandidos_evaluables', 'hogares_expandidos_afectados', 'porcentaje_muestra', 'porcentaje_ponderado'])
