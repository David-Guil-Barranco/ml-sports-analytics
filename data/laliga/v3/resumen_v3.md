# Evaluación v3



Selección: 2009/10–2020/21. Confirmación prefijada: 2021/22–2025/26.

Cuotas usadas únicamente como comparación de mercado. Understat encontrado: `understat_xg_per_team_match_2014-2020.csv`; cobertura parcial, no incorporado por falta de validación de claves.

Proxy_xg usa HST/AST como señal de ataque cuando existen; si faltan, cae a los goles observados.

Hiperparámetros elegidos solo con selección: {'rating': {'retention': 0.94, 'summer_regression': 0.0, 'rejilla': [(0.9, 0.0), (0.9, 0.3), (0.9, 0.5), (0.94, 0.0), (0.94, 0.3), (0.94, 0.5), (0.97, 0.0), (0.97, 0.3), (0.97, 0.5)]}, 'bivar_poisson': {'lambda3_por_temporada': [0.02615357514178758, 4.272988248973795e-06, 5.893527039101376e-06, 4.594987535802072e-06, 4.159994356334221e-06, 4.707615784815346e-06, 4.7689328188877545e-06, 4.679187519625727e-06, 4.767651478463163e-06, 0.0009641981806446857, 0.005272093432600941, 0.002095965355395456, 0.003560342150779413, 0.007906926461194742, 0.010515186807489873, 0.012964081776517387], 'n_configuraciones': 16, 'tipo': 'Poisson bivariado con tasas Poisson estimadas en temporadas previas'}}.

Poisson bivariado: tasas de goles ajustadas por máxima verosimilitud en temporadas previas y lambda3 ajustada por verosimilitud de marcadores; no usa constantes de tasas prefijadas.

Configuraciones/candidatos evaluados en esta ejecución: 33 (incluye rejilla de rating: 9).



## descanso — selección
Delta log loss (candidato−v2): +0.00101; IC95% bootstrap temporadas [+0.00008, +0.00232]; temporadas mejores: 4/12.
Bootstrap pareado de partidos dentro de cada temporada: delta=+0.00101; IC95% [+0.00036, +0.00163].

## descanso — confirmación
Delta log loss (candidato−v2): +0.00012; IC95% bootstrap temporadas [-0.00050, +0.00072]; temporadas mejores: 2/5.
Bootstrap pareado de partidos dentro de cada temporada: delta=+0.00012; IC95% [-0.00050, +0.00072].

Veredicto prefijado: no supera a v2.

Comparación mercado en partidos con cuotas disponibles: log loss v2=1.01802; mercado=0.99917.

Mercado — selección: delta candidato−mercado=+0.02003 log loss en los mismos partidos disponibles.

Mercado — confirmación: delta candidato−mercado=+0.01857 log loss en los mismos partidos disponibles.

## rating — selección
Delta log loss (candidato−v2): +0.00082; IC95% bootstrap temporadas [-0.00012, +0.00211]; temporadas mejores: 5/12.
Bootstrap pareado de partidos dentro de cada temporada: delta=+0.00082; IC95% [+0.00015, +0.00150].

## rating — confirmación
Delta log loss (candidato−v2): -0.00006; IC95% bootstrap temporadas [-0.00077, +0.00065]; temporadas mejores: 2/5.
Bootstrap pareado de partidos dentro de cada temporada: delta=-0.00006; IC95% [-0.00072, +0.00057].

Veredicto prefijado: no supera a v2.

Comparación mercado en partidos con cuotas disponibles: log loss v2=1.01802; mercado=0.99917.

Mercado — selección: delta candidato−mercado=+0.01983 log loss en los mismos partidos disponibles.

Mercado — confirmación: delta candidato−mercado=+0.01840 log loss en los mismos partidos disponibles.

## proxy_xg — selección
Delta log loss (candidato−v2): +0.00087; IC95% bootstrap temporadas [-0.00005, +0.00218]; temporadas mejores: 6/12.
Bootstrap pareado de partidos dentro de cada temporada: delta=+0.00087; IC95% [+0.00022, +0.00152].

## proxy_xg — confirmación
Delta log loss (candidato−v2): +0.00005; IC95% bootstrap temporadas [-0.00065, +0.00072]; temporadas mejores: 2/5.
Bootstrap pareado de partidos dentro de cada temporada: delta=+0.00005; IC95% [-0.00058, +0.00065].

Veredicto prefijado: no supera a v2.

Comparación mercado en partidos con cuotas disponibles: log loss v2=1.01802; mercado=0.99917.

Mercado — selección: delta candidato−mercado=+0.01988 log loss en los mismos partidos disponibles.

Mercado — confirmación: delta candidato−mercado=+0.01850 log loss en los mismos partidos disponibles.

## todas_features — selección
Delta log loss (candidato−v2): +0.00095; IC95% bootstrap temporadas [-0.00002, +0.00228]; temporadas mejores: 5/12.
Bootstrap pareado de partidos dentro de cada temporada: delta=+0.00095; IC95% [+0.00025, +0.00164].

## todas_features — confirmación
Delta log loss (candidato−v2): -0.00000; IC95% bootstrap temporadas [-0.00066, +0.00066]; temporadas mejores: 2/5.
Bootstrap pareado de partidos dentro de cada temporada: delta=-0.00000; IC95% [-0.00068, +0.00063].

Veredicto prefijado: no supera a v2.

Comparación mercado en partidos con cuotas disponibles: log loss v2=1.01802; mercado=0.99917.

Mercado — selección: delta candidato−mercado=+0.01995 log loss en los mismos partidos disponibles.

Mercado — confirmación: delta candidato−mercado=+0.01846 log loss en los mismos partidos disponibles.

## bivar_poisson — selección
Delta log loss (candidato−v2): +0.04403; IC95% bootstrap temporadas [+0.03358, +0.05293]; temporadas mejores: 0/12.
Bootstrap pareado de partidos dentro de cada temporada: delta=+0.04403; IC95% [+0.03904, +0.04861].

## bivar_poisson — confirmación
Delta log loss (candidato−v2): +0.04433; IC95% bootstrap temporadas [+0.03811, +0.05055]; temporadas mejores: 0/5.
Bootstrap pareado de partidos dentro de cada temporada: delta=+0.04433; IC95% [+0.03722, +0.05149].

Veredicto prefijado: no supera a v2.

Comparación mercado en partidos con cuotas disponibles: log loss v2=1.01802; mercado=0.99917.

Mercado — selección: delta candidato−mercado=+0.06278 log loss en los mismos partidos disponibles.

Mercado — confirmación: delta candidato−mercado=+0.06279 log loss en los mismos partidos disponibles.

## dc — selección
Delta log loss (candidato−v2): +0.00696; IC95% bootstrap temporadas [+0.00337, +0.01026]; temporadas mejores: 2/12.
Bootstrap pareado de partidos dentro de cada temporada: delta=+0.00696; IC95% [+0.00381, +0.01037].

## dc — confirmación
Delta log loss (candidato−v2): +0.00960; IC95% bootstrap temporadas [+0.00280, +0.01640]; temporadas mejores: 1/5.
Bootstrap pareado de partidos dentro de cada temporada: delta=+0.00960; IC95% [+0.00477, +0.01466].

Veredicto prefijado: no supera a v2.

Comparación mercado en partidos con cuotas disponibles: log loss v2=1.01802; mercado=0.99917.

Mercado — selección: delta candidato−mercado=+0.02550 log loss en los mismos partidos disponibles.

Mercado — confirmación: delta candidato−mercado=+0.02806 log loss en los mismos partidos disponibles.

## calibracion — selección
Delta log loss (candidato−v2): +0.00074; IC95% bootstrap temporadas [+0.00003, +0.00178]; temporadas mejores: 4/12.
Bootstrap pareado de partidos dentro de cada temporada: delta=+0.00074; IC95% [-0.00002, +0.00151].

## calibracion — confirmación
Delta log loss (candidato−v2): -0.00010; IC95% bootstrap temporadas [-0.00047, +0.00025]; temporadas mejores: 2/5.
Bootstrap pareado de partidos dentro de cada temporada: delta=-0.00010; IC95% [-0.00058, +0.00040].

Veredicto prefijado: no supera a v2.

Comparación mercado en partidos con cuotas disponibles: log loss v2=1.01802; mercado=0.99917.

Mercado — selección: delta candidato−mercado=+0.01975 log loss en los mismos partidos disponibles.

Mercado — confirmación: delta candidato−mercado=+0.01836 log loss en los mismos partidos disponibles.

## stacking — selección
Delta log loss (candidato−v2): -0.00131; IC95% bootstrap temporadas [-0.00275, +0.00017]; temporadas mejores: 8/12.
Bootstrap pareado de partidos dentro de cada temporada: delta=-0.00131; IC95% [-0.00261, -0.00000].

## stacking — confirmación
Delta log loss (candidato−v2): -0.00201; IC95% bootstrap temporadas [-0.00527, +0.00051]; temporadas mejores: 3/5.
Bootstrap pareado de partidos dentro de cada temporada: delta=-0.00201; IC95% [-0.00433, +0.00036].

Veredicto prefijado: no supera a v2.

Comparación mercado en partidos con cuotas disponibles: log loss v2=1.01802; mercado=0.99917.

Mercado — selección: delta candidato−mercado=+0.01770 log loss en los mismos partidos disponibles.

Mercado — confirmación: delta candidato−mercado=+0.01645 log loss en los mismos partidos disponibles.