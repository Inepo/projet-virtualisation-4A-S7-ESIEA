"""
- Calculs metier sur le dataset AI Jobs Market
- Ce module ne connaît pas Flask : il prend un DataFrame et renvoie des
structures Python simples (dict, list)
"""

import pandas as pd

REQUIRED_COLUMNS = {
    "job_id", "job_title", "job_category", "experience_level",
    "annual_salary_usd", "city", "country", "remote_work",
    "company_size", "required_skills", "demand_score",
    "is_remote_friendly", "is_llm_role",
}


def load_data(path):
    # Charge le CSV une seule fois et verifie qu'il a les colonnes attendues
    df = pd.read_csv(path)
    missing = REQUIRED_COLUMNS - set(df.columns)
    
    if missing:
        raise ValueError(f"Colonnes manquantes dans le CSV : {sorted(missing)}")
    
    # Liste des competences de chaque offre, sans doublon dans une même offre
    df["skills_list"] = (
        df["required_skills"].fillna("").str.split("|")
        .apply(lambda items: sorted({s.strip() for s in items if s.strip()}))
    )
    
    return df



# Valeurs proposees dans les listes deroulantes
def filter_options(df):
    return 
    {
        "countries": sorted(df["country"].unique().tolist()),
        "categories": sorted(df["job_category"].unique().tolist()),
    }



# Filtre le DataFrame. Une valeur vide ou None = pas de filtre
def apply_filters(df, country=None, category=None):
    out = df
    
    # Verifier si les valeurs existes si OUI filtrer
    if country:
        if country not in set(df["country"]):
            raise ValueError(f"Pays inconnu : {country}")
        
        out = out[out["country"] == country]
        
    if category:
        if category not in set(df["job_category"]):
            raise ValueError(f"Catégorie inconnue : {category}")
        
        out = out[out["job_category"] == category]
        
    return out



# Arrondi qui renvoie None si la valeur n'est pas calculable (filtre vide)
def _r(value, digits=2):
    if value is None or pd.isna(value):
        return None
    
    return round(float(value), digits)



# KPI principaux, fonctionne aussi sur un DataFrame vide
def global_stats(df):
    salary = df["annual_salary_usd"]
    
    return 
    {
        "jobs": int(len(df)),
        "avg_salary": _r(salary.mean()),
        "median_salary": _r(salary.median()),
        "min_salary": _r(salary.min()),
        "max_salary": _r(salary.max()),
        "avg_demand": _r(df["demand_score"].mean()),
        "remote_pct": _r(df["is_remote_friendly"].mean() * 100) if len(df) else None,
        "llm_pct": _r(df["is_llm_role"].mean() * 100) if len(df) else None,
    }



# Moyenne, mediane, min, max et nombre d'offres par categorie
def salary_by_category(df):
    if df.empty:
        return []
    
    g = (
        df.groupby("job_category")["annual_salary_usd"]
        .agg(["mean", "median", "min", "max", "count"])
        .sort_values("mean", ascending=False)
    )
    
    return [
        {
            "category": cat,
            "mean": _r(row["mean"], 0),
            "median": _r(row["median"], 0),
            "min": _r(row["min"], 0),
            "max": _r(row["max"], 0),
            "count": int(row["count"]),
        }
        
        for cat, row in g.iterrows()
    ]



def top_countries(df, n=10):
    counts = df["country"].value_counts().head(n)
    return [{"country": c, "count": int(v)} for c, v in counts.items()]



def top_skills(df, n=10):
    counts = df["skills_list"].explode().dropna().value_counts().head(n)
    return [{"skill": s, "count": int(v)} for s, v in counts.items()]



# Salaire moyen des roles LLM vs non-LLM, et ecart en %
def llm_premium(df):
    llm = df.loc[df["is_llm_role"] == 1, "annual_salary_usd"]
    other = df.loc[df["is_llm_role"] == 0, "annual_salary_usd"]
    
    llm_mean, other_mean = llm.mean(), other.mean()
    
    premium = None
    
    if len(llm) and len(other) and other_mean:
        premium = (llm_mean - other_mean) / other_mean * 100
        
    return 
    {
        "llm_avg": _r(llm_mean, 0),
        "llm_count": int(len(llm)),
        "other_avg": _r(other_mean, 0),
        "other_count": int(len(other)),
        "premium_pct": _r(premium, 1),
    }



def demand_by_category(df):
    if df.empty:
        return []
    
    s = df.groupby("job_category")["demand_score"].mean().sort_values(ascending=False)
    
    return [{"category": c, "avg_demand": _r(v, 1)} for c, v in s.items()]



def remote_breakdown(df):
    counts = df["remote_work"].value_counts()
    return [{"mode": m, "count": int(v)} for m, v in counts.items()]



def jobs_sample(df, limit=25):
    # Quelques offres, les mieux payees
    cols = ["job_id", "job_title", "job_category", "experience_level",
            "city", "country", "remote_work", "annual_salary_usd", "demand_score"]
    
    rows = df.sort_values("annual_salary_usd", ascending=False).head(limit)[cols]
    
    return [
        {**rec, "annual_salary_usd": int(rec["annual_salary_usd"]),
         "demand_score": int(rec["demand_score"])}
        for rec in rows.to_dict(orient="records")
    ]
