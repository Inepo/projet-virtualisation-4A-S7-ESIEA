"""
- charger le CSV + répondre aux 6 questions Data (section 2)
- python scripts/explore_data.py
"""

from pathlib import Path

import pandas as pd

pd.set_option("display.width", 120)
CSV = Path(__file__).resolve().parent.parent / "data" / "ai_jobs_market_2025_2026.csv"
df = pd.read_csv(CSV)

print("=== Forme et colonnes ===")
print(df.shape)
print(list(df.columns))

print("\n=== KPI globaux ===")
print("Salaire moyen      :", round(df["annual_salary_usd"].mean(), 2))
print("Demand score moyen :", round(df["demand_score"].mean(), 2))
print("Remote-friendly %  :", round(df["is_remote_friendly"].mean() * 100, 1))
print("Rôles LLM %        :", round(df["is_llm_role"].mean() * 100, 1))

print("\n=== Q1. Catégories qui paient le plus (moyenne seule ne suffit pas) ===")
print(df.groupby("job_category")["annual_salary_usd"]
      .agg(["mean", "median", "min", "max", "count"])
      .sort_values("mean", ascending=False).round(0))

print("\n=== Q2. Pays qui concentrent le plus d'offres ===")
print(df["country"].value_counts().head(10))

print("\n=== Q3. Compétences les plus fréquentes (comptées une fois par offre) ===")
skills = (df["required_skills"].str.split("|")
          .apply(lambda xs: {s.strip() for s in xs}).explode())
print(skills.value_counts().head(10))

print("\n=== Q4. Premium salarial des rôles LLM ===")
by_llm = df.groupby("is_llm_role")["annual_salary_usd"].agg(["mean", "median", "count"]).round(0)
print(by_llm)
print("Écart moyen : {:.1f} %".format((by_llm.loc[1, "mean"] / by_llm.loc[0, "mean"] - 1) * 100))

print("\n=== Q5. Demand score par catégorie ===")
print(df.groupby("job_category")["demand_score"].mean().sort_values(ascending=False).round(1))

print("\n=== Q6. Part remote-friendly et modes de travail ===")
print(df["remote_work"].value_counts(normalize=True).mul(100).round(1))

print("\n=== Qualité des données (à mentionner dans le rapport) ===")
over = (df["annual_salary_usd"] > df["salary_max_usd"]).sum()
print(f"Offres dont le salaire annoncé dépasse salary_max_usd : {over}")
print("Valeurs manquantes :", int(df.isna().sum().sum()))
