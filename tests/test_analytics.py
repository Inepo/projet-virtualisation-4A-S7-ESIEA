from pathlib import Path

import analytics

CSV = Path(__file__).resolve().parent.parent / "data" / "ai_jobs_market_2025_2026.csv"
df = analytics.load_data(CSV)


def test_empty_selection_does_not_crash():
    empty = df.iloc[0:0]
    s = analytics.global_stats(empty)
    
    assert s["jobs"] == 0 and s["avg_salary"] is None
    assert analytics.salary_by_category(empty) == []
    assert analytics.llm_premium(empty)["premium_pct"] is None


def test_skills_counted_once_per_job():
    # Une competence ne peut pas apparaitre plus de fois qu'il n'y a d'offres
    top = analytics.top_skills(df, 1)[0]
    
    assert top["count"] <= len(df)
