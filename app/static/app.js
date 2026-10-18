(function () {
  "use strict";

  const $ = (id) => document.getElementById(id);
  const fmtInt = new Intl.NumberFormat("fr-FR");

  const fmtPct = (v) => (v === null || v === undefined ? "–" : `${v.toLocaleString("fr-FR", { maximumFractionDigits: 1 })} %`);
  const usd = (v) => (v === null || v === undefined ? "–" : `${fmtInt.format(Math.round(v))} $`);

  const css = getComputedStyle(document.documentElement);
  const color = (name) => css.getPropertyValue(name).trim();
  const DATA = color("--data");
  const DATA_2 = color("--data-2");
  const INK = color("--muted");
  const LINE = color("--line");

  if (window.Chart) {
    Chart.defaults.color = INK;
    Chart.defaults.borderColor = LINE;
    Chart.defaults.font.family = css.getPropertyValue("--font");
    Chart.defaults.maintainAspectRatio = false;
    Chart.defaults.plugins.legend.display = false;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) Chart.defaults.animation = false;
  }

  // ---------- Filtres ----------
  const fCountry = $("f-country");
  const fCategory = $("f-category");

  function readFiltersFromUrl() {
    const p = new URLSearchParams(location.search);
    fCountry.value = p.get("country") || "";
    fCategory.value = p.get("job_category") || "";
  }

  function query() {
    const p = new URLSearchParams();
    if (fCountry.value) p.set("country", fCountry.value);
    if (fCategory.value) p.set("job_category", fCategory.value);
    const s = p.toString();
    return s ? `?${s}` : "";
  }

  function onFilterChange() {
    history.replaceState(null, "", `/${query()}`);
    loadAll();
  }
  fCountry.addEventListener("change", onFilterChange);
  fCategory.addEventListener("change", onFilterChange);
  $("f-reset").addEventListener("click", (e) => {
    e.preventDefault();
    fCountry.value = "";
    fCategory.value = "";
    onFilterChange();
  });

  // ---------- Chargement ----------
  async function getJson(url) {
    const r = await fetch(url, { cache: "no-store" });
    const body = await r.json();
    if (!r.ok) throw new Error(body.error || `HTTP ${r.status}`);
    return body;
  }

  function setStatus(text, isError) {
    const el = $("status");
    el.textContent = text || "";
    el.classList.toggle("error", !!isError);
  }

  async function loadAll() {
    const q = query();
    setStatus("Chargement…");
    try {
      const [stats, charts, jobs] = await Promise.all([
        getJson(`/api/stats${q}`),
        getJson(`/api/charts${q}`),
        getJson(`/api/jobs${q}`),
      ]);
      renderKpis(stats.stats, charts.llm_premium);
      renderCharts(charts);
      renderJobs(jobs);
      if (stats.stats.jobs === 0) {
        setStatus("Aucune offre ne correspond à ce pays dans cette catégorie. Change l'un des deux filtres.");
      } else {
        setStatus("");
      }
    } catch (err) {
      setStatus(`Impossible de charger les données : ${err.message}`, true);
    }
  }

  // ---------- KPI ----------
  function renderKpis(s, llm) {
    $("k-jobs").textContent = fmtInt.format(s.jobs);
    $("k-salary").textContent = usd(s.avg_salary);
    $("k-salary-sub").textContent = s.jobs
      ? `médiane ${usd(s.median_salary)}, de ${usd(s.min_salary)} à ${usd(s.max_salary)}`
      : "";
    $("k-demand").textContent = s.avg_demand === null ? "–" : s.avg_demand.toLocaleString("fr-FR");
    $("k-remote").textContent = fmtPct(s.remote_pct);
    $("k-llm").textContent = fmtPct(s.llm_pct);
    if (llm.premium_pct === null) {
      $("k-llm-sub").textContent = "";
    } else {
      const sign = llm.premium_pct >= 0 ? "+" : "";
      $("k-llm-sub").textContent = `salaire moyen ${sign}${llm.premium_pct.toLocaleString("fr-FR")} % vs autres rôles`;
    }
  }

  // ---------- Graphiques ----------
  const charts = {};

  function upsert(id, config) {
    if (!window.Chart) return;
    if (charts[id]) {
      charts[id].data = config.data;
      charts[id].update();
      return;
    }
    charts[id] = new Chart($(id), config);
  }

  function hbar(labels, values, opts) {
    return {
      type: "bar",
      data: { labels, datasets: [{ data: values, backgroundColor: DATA, borderRadius: 3, maxBarThickness: 22 }] },
      options: {
        indexAxis: "y",
        scales: { x: { beginAtZero: true, ticks: opts && opts.ticks }, y: { grid: { display: false } } },
        plugins: { tooltip: { callbacks: opts && opts.tooltip } },
      },
    };
  }

  function renderCharts(c) {
    const sal = c.salary_by_category;
    upsert("c-salary", {
      type: "bar",
      data: {
        labels: sal.map((d) => d.category),
        datasets: [
          { label: "Moyenne", data: sal.map((d) => d.mean), backgroundColor: DATA, borderRadius: 3, maxBarThickness: 28 },
          { label: "Médiane", data: sal.map((d) => d.median), backgroundColor: DATA_2, borderRadius: 3, maxBarThickness: 28 },
        ],
      },
      options: {
        plugins: {
          legend: { display: true, position: "top", align: "end" },
          tooltip: {
            callbacks: {
              label: (ctx) => `${ctx.dataset.label} : ${usd(ctx.parsed.y)}`,
              afterBody: (items) => {
                const d = sal[items[0].dataIndex];
                return `min ${usd(d.min)}, max ${usd(d.max)}, ${d.count} offres`;
              },
            },
          },
        },
        scales: {
          y: { beginAtZero: true, ticks: { callback: (v) => `${v / 1000}k` } },
          x: { grid: { display: false } },
        },
      },
    });

    upsert("c-countries", hbar(c.top_countries.map((d) => d.country), c.top_countries.map((d) => d.count)));
    upsert("c-skills", hbar(c.top_skills.map((d) => d.skill), c.top_skills.map((d) => d.count)));
    upsert("c-demand", hbar(
      c.demand_by_category.map((d) => d.category),
      c.demand_by_category.map((d) => d.avg_demand),
    ));

    upsert("c-remote", {
      type: "doughnut",
      data: {
        labels: c.remote_breakdown.map((d) => d.mode),
        datasets: [{ data: c.remote_breakdown.map((d) => d.count), backgroundColor: [DATA, DATA_2, LINE], borderWidth: 0 }],
      },
      options: { cutout: "62%", plugins: { legend: { display: true, position: "right" } } },
    });
  }

  // ---------- Tableau ----------
  function cell(text, cls) {
    const td = document.createElement("td");
    td.textContent = text;
    if (cls) td.className = cls;
    return td;
  }

  function renderJobs(data) {
    const body = $("jobs-body");
    body.replaceChildren();
    $("jobs-count").textContent = data.total
      ? `(${data.jobs.length} sur ${fmtInt.format(data.total)})`
      : "";
    if (!data.jobs.length) {
      const tr = document.createElement("tr");
      const td = cell("Aucune offre pour ces filtres.");
      td.colSpan = 7;
      tr.appendChild(td);
      body.appendChild(tr);
      return;
    }
    for (const j of data.jobs) {
      const tr = document.createElement("tr");
      tr.append(
        cell(j.job_title),
        cell(j.job_category),
        cell(j.experience_level),
        cell(`${j.city}, ${j.country}`),
        cell(j.remote_work),
        cell(usd(j.annual_salary_usd), "num"),
        cell(String(j.demand_score), "num"),
      );
      body.appendChild(tr);
    }
  }

  // ---------- Sonde "qui répond ?" ----------
  // Interroge /api/infra toutes les 2 s. Derrière HAProxy, on voit les
  // réponses alterner entre clusters, puis basculer quand un cluster tombe.
  const CLUSTER_COLORS = { "cluster-a": "#0E7C6B", "cluster-b": "#6A4CBF", local: "#5B6676" };
  function clusterColor(name) {
    if (CLUSTER_COLORS[name]) return CLUSTER_COLORS[name];
    let h = 0;
    for (const ch of name) h = (h * 31 + ch.charCodeAt(0)) % 360;
    return `hsl(${h} 45% 42%)`;
  }
  function clusterLetter(name) {
    const m = /cluster-(\w)/i.exec(name);
    return (m ? m[1] : name.charAt(0)).toUpperCase();
  }

  const track = $("probe-track");
  const toggle = $("probe-toggle");
  const MAX_DOTS = 24;
  let timer = null;

  function pushDot(info) {
    const li = document.createElement("li");
    if (info) {
      li.style.setProperty("--dot", clusterColor(info.cluster));
      li.textContent = clusterLetter(info.cluster);
      li.title = `${info.cluster} / ${info.pod} / ${info.node}`;
    } else {
      li.className = "fail";
      li.textContent = "×";
      li.title = "Pas de réponse en moins de 1,5 s";
    }
    track.prepend(li);
    while (track.children.length > MAX_DOTS) track.lastElementChild.remove();
  }

  async function probeOnce() {
    const ctrl = new AbortController();
    const t = setTimeout(() => ctrl.abort(), 1500);
    try {
      const r = await fetch("/api/infra", { cache: "no-store", signal: ctrl.signal });
      if (!r.ok) throw new Error(r.status);
      const info = await r.json();
      pushDot(info);
      $("probe-hint").textContent = `Dernière réponse : ${info.cluster}, pod ${info.pod}, nœud ${info.node}`;
    } catch (e) {
      pushDot(null);
      $("probe-hint").textContent = "Dernière requête sans réponse.";
    } finally {
      clearTimeout(t);
    }
  }

  toggle.addEventListener("click", () => {
    const on = !timer;
    toggle.setAttribute("aria-pressed", String(on));
    toggle.textContent = on ? "Arrêter" : "Démarrer";
    if (on) {
      probeOnce();
      timer = setInterval(probeOnce, 2000);
    } else {
      clearInterval(timer);
      timer = null;
    }
  });

  readFiltersFromUrl();
  loadAll();
})();
