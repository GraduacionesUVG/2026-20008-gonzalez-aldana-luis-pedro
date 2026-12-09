# Estaturas de referencia para perfiles artificiales

Tablas oficiales de la OMS descargadas el 2026-10-06, sin modificar sus valores.

La columna `M` contiene la mediana en centimetros, por edad mensual y sexo. El cargador convierte a metros y elimina espacios de los nombres de columnas.

Fuentes: [longitud/talla de 0 a 5 anos](https://www.who.int/tools/child-growth-standards/standards/length-height-for-age) y [talla de 5 a 19 anos](https://www.who.int/toolkits/growth-reference-data-for-5to19-years/indicators/height-for-age).

Para coincidir con `Peso.evaluacion_peso`, se usa longitud a los 24 meses y talla desde los 25 meses. Las referencias juveniles cubren de 61 a 228 meses.

Las alturas adultas configuradas en el notebook son supuestos de escenario; no proceden de estas tablas.

## Archivos y verificacion

- [lhfa_boys_0-to-2-years_zscores.xlsx](https://cdn.who.int/media/docs/default-source/child-growth/child-growth-standards/indicators/length-height-for-age/lhfa_boys_0-to-2-years_zscores.xlsx?sfvrsn=30e044c_9)
  SHA-256: `ccfd8e455141c9a39dd728d99b7d7e080a925b06ea4a4d7592229665713dba54`

- [lhfa_girls_0-to-2-years_zscores.xlsx](https://cdn.who.int/media/docs/default-source/child-growth/child-growth-standards/indicators/length-height-for-age/lhfa_girls_0-to-2-years_zscores.xlsx?sfvrsn=e9e66a95_11)
  SHA-256: `6757f5eb96b51ab5cdb4828105929c78b1fb3d73b0fd8fa65682ad9f60f8c083`

- [lhfa_girls_2-to-5-years_zscores.xlsx](https://cdn.who.int/media/docs/default-source/child-growth/child-growth-standards/indicators/length-height-for-age/lhfa_girls_2-to-5-years_zscores.xlsx?sfvrsn=2ec187b9_11)
  SHA-256: `a976c56a6d36885cc32bf77c5539ca066e396ef2adad06011cd71d9eb0f0eb5c`

- [lhfa_boys_2-to-5-years_zscores.xlsx](https://cdn.who.int/media/docs/default-source/child-growth/child-growth-standards/indicators/length-height-for-age/lhfa_boys_2-to-5-years_zscores.xlsx?sfvrsn=17e5ad91_9)
  SHA-256: `a44ed06039e0a9dd6920e4a4d928395c541c9732662e49eacd489d2194ccc80d`

- [hfa-girls-z-who-2007-exp.xlsx](https://cdn.who.int/media/docs/default-source/child-growth/growth-reference-5-19-years/height-for-age-%285-19-years%29/hfa-girls-z-who-2007-exp.xlsx?sfvrsn=79d310ee_2)
  SHA-256: `df07ee16d3d2916569f1d869b7c874d7b880a41321d871215ed0254cb16679b3`

- [hfa-boys-z-who-2007-exp.xlsx](https://cdn.who.int/media/docs/default-source/child-growth/growth-reference-5-19-years/height-for-age-%285-19-years%29/hfa-boys-z-who-2007-exp.xlsx?sfvrsn=7fa263d_2)
  SHA-256: `d78fa8cafcab77dcb5f03d71506d92bdcb28f89c642816b6bb0eef466b007466`
