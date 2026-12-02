# AI Jobs Market - MicroK8s HA

Dashboard Flask d'analyse du marché.

## Arborescence

```
ai-jobs-ha/
├── app/
│   ├── app.py            # serveur Flask (routes HTML + API)
│   ├── analytics.py      # calculs pandas, indépendants de Flask
│   ├── templates/index.html
│   └── static/           # style.css, app.js, vendor/chart.umd.js (Chart.js embarqué)
├── data/ai_jobs_market_2025_2026.csv
├── scripts/explore_data.py   # checkpoint section 2 : réponses aux 6 questions Data
├── tests/                    # pytest
├── requirements.txt          # dépendances de l'image
├── requirements-dev.txt      # + pytest
├── Dockerfile
└── .dockerignore
```

## Routes

| Route | Rôle |
|---|---|
| `GET /` | Dashboard (KPI, graphiques, tableau, bloc infrastructure) |
| `GET /health` | Probe légère, toujours 200 si le processus tourne |
| `GET /api/stats` | KPI globaux en JSON |
| `GET /api/charts` | Données des graphiques |
| `GET /api/jobs?limit=25` | Offres les mieux payées |
| `GET /api/filters` | Valeurs possibles des filtres |
| `GET /api/infra` | Cluster, Pod, nœud, version qui ont répondu |

## Lancer en local (sans Docker)

```bash
cd ai-jobs-ha
python3 -m venv .venv
source .venv/bin/activate          # Windows : .venv\Scripts\activate
pip install -r requirements-dev.txt

python scripts/explore_data.py     # checkpoint section 2
pytest -q                          # 11 tests doivent passer
python app/app.py                  # http://localhost:8000
```

## Choix techniques

- **CSV chargé une seule fois** au démarrage : il ne change pas. S'il est absent
  ou incomplet, le processus échoue immédiatement (visible en CrashLoopBackOff)
  plutôt que de servir une page vide.
- **`/health` ne fait aucun calcul** : une probe lente deviendrait une source de panne.
- **Calcul séparé du web** (`analytics.py`) : testable sans serveur.
- **Chart.js embarqué dans l'image** plutôt que chargé depuis un CDN : la page
  ne dépend d'aucun service externe (pas de SPOF caché).
- **Image non-root**, versions de dépendances figées.
- **Logs JSON** : timestamp, route, code HTTP, durée, cluster, pod, nœud.

## Observations sur les données

- 1 500 offres, 25 colonnes, aucune valeur manquante.
- Compétences : certaines offres listent deux fois la même (ex. `SQL`) ;
  elles sont dédoublonnées par offre avant comptage.
- 288 offres ont un `annual_salary_usd` supérieur à leur `salary_max_usd` :
  incohérence du dataset, à signaler dans le rapport.
