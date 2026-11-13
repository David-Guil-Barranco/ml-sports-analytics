"""Exploración descriptiva del archivo de premios Quiniela.

Uso desde la raíz del repositorio:
    python src/quiniela/analizar_premios_historicos.py

No calcula rentabilidad de una estrategia: resume asociaciones históricas.
"""

from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "quiniela" / "premios_apuestaquiniela_2024_2026.csv"


def main() -> None:
    df = pd.read_csv(DATA, sep=";")
    print(f"Jornadas: {len(df)}")
    print("Por temporada:")
    print(
        df.groupby("season").agg(
            jornadas=("round_id", "size"),
            mediana_premio_13=("prize13_eur", "median"),
            mediana_ganadores_13=("winners13", "median"),
            media_signos_reales_menos_15=("actual_pct_lt15", "mean"),
        ).round(2).to_string()
    )

    # Correlación de rangos, menos sensible a escalas distintas que Pearson.
    rank_corr = df[
        ["actual_pct_lt15", "mean_actual_winning_lae_pct", "draws",
         "prize13_eur", "winners13"]
    ].rank(method="average").corr(method="pearson")
    print("\nSpearman exploratorio:")
    for a, b in [
        ("actual_pct_lt15", "prize13_eur"),
        ("actual_pct_lt15", "winners13"),
        ("mean_actual_winning_lae_pct", "prize13_eur"),
        ("draws", "prize13_eur"),
    ]:
        print(f"{a} vs {b}: {rank_corr.loc[a, b]:+.3f}")

    print("\nResumen premio por apuesta ganadora:")
    print(df[["prize14_eur", "prize13_eur", "prize12_eur", "prize11_eur", "prize10_eur"]].describe().round(2).to_string())
    print("\nNota: asociaciones descriptivas, no evidencia de rentabilidad predictiva.")


if __name__ == "__main__":
    import sys
    for _flujo in (sys.stdout, sys.stderr):  # consola de Windows: forzar UTF-8
        if hasattr(_flujo, "reconfigure"):
            _flujo.reconfigure(encoding="utf-8", errors="replace")
    main()
