# Quiniela simulada: jornada de 15 partidos, 17–19 octubre 2026

Predicciones congeladas antes del Espanyol–Atlético, con los resultados disponibles hasta el 12 de octubre. Se excluye Deportivo–Levante tal como pidió el usuario. Los 15 partidos se tratan como 15 signos 1-X-2; no se estima aquí el marcador especial del Pleno al 15.

Datos actuales: 177 resultados con marcador de SP1/SP2, con corte previo a la jornada. Elo+forma conserva coeficientes entrenados con 2008/09–2025/26 y actualiza el estado de los equipos con esos marcadores; Poisson/Dixon-Coles ajustan ataque y defensa con ese historial más los resultados actuales; el detector de empates se entrena solo con predicciones históricas fuera de muestra. Las cuotas descargadas se excluyen de las variables.

## Probabilidades 1-X-2

| # | División | Partido | Elo+forma 1/X/2 | Poisson 1/X/2 | Dixon-Coles 1/X/2 | Detector X 1/X/2 | Marcador modal DC |
|---:|---|---|---:|---:|---:|---:|:---:|
| 1 | SP1 | Espanyol–Atletico Madrid | 28%/24%/48% | 24%/27%/49% | 24%/28%/48% | 27%/27%/46% | 0-1 |
| 2 | SP1 | Villarreal–Elche | 59%/22%/19% | 64%/22%/15% | 64%/22%/14% | 60%/21%/19% | 1-0 |
| 3 | SP1 | Betis–Barcelona | 23%/22%/55% | 17%/20%/63% | 17%/20%/63% | 23%/22%/55% | 1-2 |
| 4 | SP1 | Valencia–Athletic Club | 41%/30%/29% | 47%/27%/26% | 47%/27%/26% | 41%/30%/29% | 1-1 |
| 5 | SP1 | Osasuna–Racing Santander | 36%/27%/37% | 48%/27%/25% | 48%/28%/24% | 37%/26%/37% | 1-0 |
| 6 | SP1 | Celta–Alaves | 49%/27%/24% | 52%/26%/22% | 51%/27%/22% | 49%/27%/24% | 1-0 |
| 7 | SP1 | Malaga–Real Sociedad | 45%/27%/28% | 35%/29%/36% | 35%/30%/36% | 43%/30%/27% | 1-1 |
| 8 | SP1 | Real Madrid–Sevilla | 69%/17%/14% | 73%/16%/11% | 73%/16%/11% | 71%/15%/14% | 2-0 |
| 9 | SP1 | Getafe–Rayo Vallecano | 38%/30%/32% | 48%/27%/25% | 47%/28%/25% | 38%/29%/32% | 1-0 |
| 10 | SP2 | Eibar–Mallorca | 56%/25%/19% | 46%/28%/26% | 45%/30%/25% | 54%/28%/18% | 1-0 |
| 11 | SP2 | Sporting Gijon–Albacete | 62%/23%/14% | 53%/26%/21% | 52%/27%/21% | 63%/23%/15% | 1-0 |
| 12 | SP2 | Las Palmas–Castellon | 33%/32%/35% | 48%/26%/26% | 48%/27%/25% | 34%/31%/35% | 1-1 |
| 13 | SP2 | Ceuta–Real Oviedo | 42%/31%/28% | 34%/27%/39% | 34%/28%/39% | 42%/31%/27% | 1-1 |
| 14 | SP2 | Granada–Cadiz | 55%/26%/20% | 47%/28%/25% | 46%/29%/25% | 54%/27%/19% | 1-0 |
| 15 | SP2 | Valladolid–Eldense | 46%/28%/26% | 58%/23%/19% | 58%/24%/18% | 48%/25%/27% | 1-0 |

## Sistemas por presupuesto

El múltiple principal asigna dobles y triples para maximizar P(modelo de 13 o más aciertos entre 15), mediante una búsqueda acotada. Las columnas complementarias restantes se eligen por su cobertura marginal adicional. La probabilidad estimada supone independencia entre partidos y no es una garantía. Coste aplicado: 0,75 € por columna.

| Modelo | Presupuesto | Columnas totales | Coste | Dobles | Triples | P(modelo ≥13/15) | Marcas múltiples del sistema |
|---|---:|---:|---:|---:|---:|---:|---|
| Elo + forma/goles | 10 € | 13 | 9.75 € | 2 | 1 | 1.58% | 5:12; 9:12; 12:1X2 |
| Elo + forma/goles | 100 € | 133 | 99.75 € | 7 | 0 | 5.04% | 4:1X; 5:12; 7:12; 9:12; 12:12; 13:1X; 15:1X |
| Elo + forma/goles | 1000 € | 1333 | 999.75 € | 4 | 4 | 17.78% | 1:12; 4:1X2; 5:12; 7:12; 9:1X2; 12:1X2; 13:1X2; 15:1X |
| Poisson independiente | 10 € | 13 | 9.75 € | 2 | 1 | 2.30% | 7:1X2; 10:1X; 13:12 |
| Poisson independiente | 100 € | 133 | 99.75 € | 7 | 0 | 6.35% | 4:1X; 5:1X; 7:12; 9:1X; 10:1X; 13:12; 14:1X |
| Poisson independiente | 1000 € | 1333 | 999.75 € | 4 | 4 | 19.59% | 1:X2; 4:1X2; 5:1X; 7:1X2; 9:1X; 10:1X2; 13:1X2; 14:1X |
| Dixon-Coles | 10 € | 13 | 9.75 € | 2 | 1 | 2.17% | 7:1X2; 10:1X; 13:12 |
| Dixon-Coles | 100 € | 133 | 99.75 € | 7 | 0 | 6.15% | 4:1X; 5:1X; 7:12; 9:1X; 10:1X; 13:12; 14:1X |
| Dixon-Coles | 1000 € | 1333 | 999.75 € | 4 | 4 | 19.33% | 1:X2; 4:1X2; 5:1X; 7:1X2; 9:1X; 10:1X2; 13:1X2; 14:1X |
| Detector de empates | 10 € | 13 | 9.75 € | 2 | 1 | 1.57% | 5:12; 9:12; 12:1X2 |
| Detector de empates | 100 € | 133 | 99.75 € | 7 | 0 | 5.15% | 1:12; 4:1X; 5:12; 7:1X; 9:12; 12:12; 13:1X |
| Detector de empates | 1000 € | 1333 | 999.75 € | 4 | 4 | 17.69% | 1:12; 4:1X2; 5:12; 7:1X; 9:1X2; 12:1X2; 13:1X2; 15:12 |

Secuencia completa de signos del sistema múltiple (1–15; una marca es sencillo, dos son doble, tres son triple):

- **Elo + forma/goles, 10 €:** `2,1,2,1,12,1,1,1,12,1,1,1X2,1,1,1`. Incluye 1 columnas sencillas complementarias.
- **Elo + forma/goles, 100 €:** `2,1,2,1X,12,1,12,1,12,1,1,12,1X,1,1X`. Incluye 5 columnas sencillas complementarias.
- **Elo + forma/goles, 1000 €:** `12,1,2,1X2,12,1,12,1,1X2,1,1,1X2,1X2,1,1X`. Incluye 37 columnas sencillas complementarias.
- **Poisson independiente, 10 €:** `2,1,2,1,1,1,1X2,1,1,1X,1,1,12,1,1`. Incluye 1 columnas sencillas complementarias.
- **Poisson independiente, 100 €:** `2,1,2,1X,1X,1,12,1,1X,1X,1,1,12,1X,1`. Incluye 5 columnas sencillas complementarias.
- **Poisson independiente, 1000 €:** `X2,1,2,1X2,1X,1,1X2,1,1X,1X2,1,1,1X2,1X,1`. Incluye 37 columnas sencillas complementarias.
- **Dixon-Coles, 10 €:** `2,1,2,1,1,1,1X2,1,1,1X,1,1,12,1,1`. Incluye 1 columnas sencillas complementarias.
- **Dixon-Coles, 100 €:** `2,1,2,1X,1X,1,12,1,1X,1X,1,1,12,1X,1`. Incluye 5 columnas sencillas complementarias.
- **Dixon-Coles, 1000 €:** `X2,1,2,1X2,1X,1,1X2,1,1X,1X2,1,1,1X2,1X,1`. Incluye 37 columnas sencillas complementarias.
- **Detector de empates, 10 €:** `2,1,2,1,12,1,1,1,12,1,1,1X2,1,1,1`. Incluye 1 columnas sencillas complementarias.
- **Detector de empates, 100 €:** `12,1,2,1X,12,1,1X,1,12,1,1,12,1X,1,1`. Incluye 5 columnas sencillas complementarias.
- **Detector de empates, 1000 €:** `12,1,2,1X2,12,1,1X,1,1X2,1,1,1X2,1X2,1,12`. Incluye 37 columnas sencillas complementarias.

## Alcance

La fila de signo más probable no equivale a una apuesta con valor esperado: para eso habría que contrastar probabilidades contra cuotas de la jornada. En Segunda, Ceuta es un equipo nuevo para el historial y el modelo lo acerca a la media por regularización; sus estimaciones son especialmente inciertas. Esta tabla usa 15 signos 1-X-2, no un boleto oficial de 14 signos más marcador exacto del Pleno.

CSV probabilidades: `data\laliga\quiniela_jornada_2026-10-17_probabilidades.csv`. Sistemas: `data\laliga\quiniela_jornada_2026-10-17_sistemas.csv`. Todas las columnas: `data\laliga\quiniela_jornada_2026-10-17_columnas.csv`.
