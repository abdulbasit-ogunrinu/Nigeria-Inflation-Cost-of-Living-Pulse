from __future__ import annotations

from html import escape
from pathlib import Path
from string import Template

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
CLEAN = ROOT / "data" / "clean"
TABLES = OUT / "tables"
NEW = "2024_base"


def e(value) -> str:
    return escape(str(value))


def fmt(value, digits: int = 1) -> str:
    if pd.isna(value):
        return "n/a"
    return f"{value:,.{digits}f}"


def main() -> None:
    national = pd.read_csv(CLEAN / "national_monthly.csv")
    states = pd.read_csv(TABLES / "state_latest.csv")
    divisions = pd.read_csv(TABLES / "division_contributions_latest.csv")
    food = pd.read_csv(TABLES / "food_groups_latest.csv")
    momentum = pd.read_csv(TABLES / "momentum_decomposition.csv")
    overlap = pd.read_csv(TABLES / "rebasing_overlap.csv")
    phases = pd.read_csv(TABLES / "phase_summary.csv")

    latest = national[national["regime"] == NEW].sort_values("month").iloc[-1]
    month = latest["month"]
    headline = float(latest["yoy_all"])
    mom = float(latest["mom_all"])
    food_yoy = float(latest["yoy_food"])
    core_yoy = float(latest["yoy_core"])
    annualised = float(momentum.iloc[-1]["annualised_mom"])
    inherited = float(momentum.iloc[-1]["inherited_pp"])
    current = float(momentum.iloc[-1]["current_plus_interaction_pp"])
    state_low = states.iloc[0]
    state_high = states.iloc[-1]
    spread = float(state_high["yoy_all"] - state_low["yoy_all"])
    overlap_abs = float(overlap["diff_yoy_all"].abs().mean())

    food_div = divisions[divisions["division"] == "Food and non-alcoholic beverages"].iloc[0]
    food_share = float(food_div["contribution_pp"]) / headline * 100
    shock = phases[(phases["regime"] == NEW) & (phases["phase"] == "Devaluation and subsidy removal")]
    rebased_phase = phases[(phases["regime"] == NEW) & (phases["phase"] == "Rebased series")]
    shock_headline = float(shock.iloc[0]["headline"]) if not shock.empty else float("nan")
    rebased_headline = float(rebased_phase.iloc[0]["headline"]) if not rebased_phase.empty else float("nan")

    driver_rows = []
    for row in divisions.head(5).itertuples():
        driver_rows.append(
            "<tr><td class='rank'>{rank}</td><td>{name}</td>"
            "<td class='num'>{yoy}</td><td class='num strong'>{contribution}</td></tr>".format(
                rank=len(driver_rows) + 1,
                name=e(row.division),
                yoy=fmt(row.yoy),
                contribution=fmt(row.contribution_pp, 2),
            )
        )

    food_bits = []
    for group in ["Food", "Farm produce", "Imported food"]:
        part = food[food["group"] == group]
        if not part.empty:
            row = part.iloc[0]
            food_bits.append(f"<span class='chip'><b>{e(group)}</b> {fmt(row['yoy'])}%</span>")

    template = Template(
        """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Nigeria Inflation &amp; Cost-of-Living Pulse — Dashboard</title>
<style>
@import url('https://fonts.googleapis.com/css2?family=Montserrat:wght@400;500;600;700;800&amp;display=swap');
* { box-sizing: border-box; }
html { scroll-behavior: smooth; }
body {
  margin: 0; min-width: 320px; overflow-x: hidden;
  font-family: 'Montserrat', 'Segoe UI', Arial, sans-serif;
  color: #16283f;
  background:
    radial-gradient(circle at 10% 12%, rgba(119, 178, 255, .55), transparent 32%),
    radial-gradient(circle at 90% 8%, rgba(178, 140, 255, .45), transparent 28%),
    radial-gradient(circle at 75% 94%, rgba(91, 211, 202, .42), transparent 30%),
    linear-gradient(135deg, #eaf2ff 0%, #e9e5fb 46%, #e5f6f3 100%);
}
.orb { position: absolute; border-radius: 50%; filter: blur(4px); opacity: .45; pointer-events: none; }
.orb.one { width: 300px; height: 300px; left: -70px; top: 130px; background: #7db7ff; }
.orb.two { width: 260px; height: 260px; right: 40px; top: 150px; background: #b99cf7; }
.orb.three { width: 240px; height: 240px; left: 42%; bottom: -100px; background: #78d9cd; }
.dashboard { position: relative; z-index: 1; width: min(1600px, 100%); margin: 0 auto; padding: 24px; display: flex; flex-direction: column; gap: 16px; }
.glass {
  background: linear-gradient(135deg, rgba(255,255,255,.76), rgba(255,255,255,.54));
  border: 1px solid rgba(255,255,255,.86);
  border-radius: 22px;
  box-shadow: 0 18px 44px rgba(39, 62, 104, .14), inset 0 1px 0 rgba(255,255,255,.9);
  backdrop-filter: blur(18px) saturate(150%);
  -webkit-backdrop-filter: blur(18px) saturate(150%);
}
.header { min-height: 78px; padding: 18px 24px; display: flex; flex-wrap: wrap; gap: 12px; align-items: center; justify-content: space-between; }
.title { font-size: clamp(19px, 2vw, 26px); font-weight: 800; letter-spacing: -.02em; color: #122b46; line-height: 1.15; }
.subtitle { margin-top: 5px; font-size: clamp(10px, 1vw, 12px); color: #5d6f86; font-weight: 500; }
.badge { display: flex; gap: 8px; align-items: center; font-size: 11px; font-weight: 700; color: #33506d; text-transform: uppercase; letter-spacing: .08em; }
.pill { padding: 8px 14px; border-radius: 999px; background: rgba(255,255,255,.66); border: 1px solid rgba(255,255,255,.92); white-space: nowrap; }
.kpis { display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 14px; }
.kpi { min-height: 106px; padding: 16px 18px; display: flex; flex-direction: column; justify-content: center; }
.label { font-size: 10px; font-weight: 800; letter-spacing: .11em; text-transform: uppercase; color: #60768d; }
.value { margin-top: 5px; font-size: clamp(22px, 2vw, 29px); font-weight: 800; line-height: 1; color: #15364f; }
.sub { margin-top: 8px; font-size: 10px; color: #6d7f92; font-weight: 500; line-height: 1.35; }
.content { display: grid; grid-template-columns: repeat(12, minmax(0, 1fr)); gap: 16px; }
.panel { grid-column: span 12; min-width: 0; padding: 18px; display: flex; flex-direction: column; }
.trend { grid-column: span 7; min-height: 460px; }
.drivers { grid-column: span 5; min-height: 460px; }
.momentum, .states, .rebasing, .foodgroups { grid-column: span 6; min-height: 360px; }
.heatmap { grid-column: span 12; min-height: 330px; }
.panel h2 { margin: 0 0 7px; font-size: clamp(12px, 1.1vw, 14px); font-weight: 800; color: #173450; letter-spacing: -.01em; }
.kicker { font-size: 10px; color: #708395; font-weight: 500; margin-bottom: 10px; line-height: 1.35; }
.chart { flex: 1; min-height: 220px; display: flex; align-items: center; justify-content: center; }
.chart img { width: 100%; height: 100%; max-height: 380px; object-fit: contain; }
.table { width: 100%; border-collapse: collapse; font-size: 10.5px; }
.table th { text-align: left; font-size: 9px; letter-spacing: .07em; text-transform: uppercase; color: #6d7f92; padding: 5px 6px; border-bottom: 1px solid rgba(91,112,139,.18); }
.table td { padding: 6px; border-bottom: 1px solid rgba(91,112,139,.1); vertical-align: top; }
.table .rank { color: #8a9aab; width: 18px; font-weight: 700; }
.table .num { text-align: right; white-space: nowrap; }
.table .strong { font-weight: 800; color: #123c5a; }
.notes { margin-top: 12px; display: flex; flex-direction: column; gap: 8px; }
.note { font-size: 10px; color: #405a73; line-height: 1.45; }
.note strong { color: #123c5a; }
.chips { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 2px; }
.chip { font-size: 9.5px; padding: 5px 9px; border-radius: 999px; background: rgba(255,255,255,.62); border: 1px solid rgba(255,255,255,.88); color: #405a73; }
.chip b { color: #173450; }
.footer { padding: 14px 20px; display: flex; flex-wrap: wrap; gap: 6px; align-items: center; justify-content: space-between; font-size: 9.5px; color: #5c7186; line-height: 1.4; }
@media (max-width: 1100px) {
  .dashboard { padding: 18px; }
  .kpis { grid-template-columns: repeat(3, minmax(0, 1fr)); }
  .trend, .drivers, .momentum, .states, .rebasing, .foodgroups { grid-column: span 12; min-height: 380px; }
  .heatmap { min-height: 300px; }
}
@media (max-width: 700px) {
  .orb.one, .orb.two { display: none; }
  .orb.three { left: 8%; right: auto; bottom: -80px; width: 200px; height: 200px; }
  .dashboard { padding: 12px; gap: 12px; }
  .header { padding: 16px; }
  .badge { width: 100%; flex-wrap: wrap; }
  .kpis { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }
  .kpi { min-height: 100px; padding: 14px; }
  .kpi:last-child { grid-column: span 2; }
  .content { gap: 12px; }
  .panel { padding: 14px; }
  .trend, .drivers, .momentum, .states, .rebasing, .foodgroups, .heatmap { min-height: 320px; }
  .chart { min-height: 210px; }
  .chart img { max-height: 300px; }
  .table { font-size: 9.5px; }
  .footer { flex-direction: column; align-items: flex-start; padding: 14px; }
}
@media (max-width: 420px) {
  .kpis { grid-template-columns: 1fr; }
  .kpi:last-child { grid-column: auto; }
  .value { font-size: 24px; }
}
</style>
</head>
<body>
<div class="orb one"></div><div class="orb two"></div><div class="orb three"></div>
<div class="dashboard">
  <header class="glass header">
    <div>
      <div class="title">Nigeria Inflation &amp; Cost-of-Living Pulse</div>
      <div class="subtitle">National CPI dashboard · January 2019 – October 2026 · NBS monthly CPI workbooks</div>
    </div>
    <div class="badge"><span class="pill">Latest month · $month</span></div>
  </header>

  <section class="kpis">
    <div class="glass kpi"><div class="label">Headline YoY</div><div class="value">$headline%</div><div class="sub">$month · 2024 base</div></div>
    <div class="glass kpi"><div class="label">Headline MoM</div><div class="value">$mom%</div><div class="sub">$annualised% annualised</div></div>
    <div class="glass kpi"><div class="label">Food YoY</div><div class="value">$food_yoy%</div><div class="sub">NBS Food index</div></div>
    <div class="glass kpi"><div class="label">Core YoY</div><div class="value">$core_yoy%</div><div class="sub">Less farm produce &amp; energy</div></div>
    <div class="glass kpi"><div class="label">State spread</div><div class="value">$spread pp</div><div class="sub">$state_low_name $state_low% → $state_high_name $state_high%</div></div>
  </section>

  <section class="content">
    <div class="glass panel trend">
      <h2>Trends, divergence and drivers</h2>
      <div class="kicker">Headline / food / core · gaps · division contributions · state ranking</div>
      <div class="chart"><img src="small_multiples.png" alt="Small multiples chart"></div>
    </div>

    <div class="glass panel drivers">
      <h2>Latest division contributions</h2>
      <div class="kicker">Percentage points of headline YoY · $month</div>
      <table class="table">
        <thead><tr><th></th><th>Division</th><th class="num">YoY</th><th class="num">Contribution</th></tr></thead>
        <tbody>$driver_rows</tbody>
      </table>
      <div class="notes">
        <div class="note"><strong>Food &amp; non-alcoholic beverages</strong> contributed $food_contribution pp, or $food_share% of headline.</div>
        <div class="note"><strong>$inherited pp</strong> of the $headline% YoY was inherited from the previous 11 months; current month + interaction added $current pp.</div>
        <div class="note"><strong>Phase averages:</strong> $shock_headline% during devaluation and subsidy removal; $rebased_headline% in the rebased series.</div>
        <div class="note"><strong>Rebasing:</strong> 21 overlap months, mean headline YoY difference $overlap pp; index levels never spliced.</div>
        <div class="chips">$food_bits</div>
      </div>
    </div>

    <div class="glass panel momentum">
      <h2>YoY versus current price momentum</h2>
      <div class="kicker">Annualised MoM and decomposition of the latest headline rate</div>
      <div class="chart"><img src="momentum.png" alt="Momentum decomposition chart"></div>
    </div>

    <div class="glass panel states">
      <h2>State dispersion</h2>
      <div class="kicker">Highest, lowest and national headline inflation · 2024 base</div>
      <div class="chart"><img src="state_dispersion.png" alt="State dispersion chart"></div>
    </div>

    <div class="glass panel rebasing">
      <h2>Rebasing diagnostic</h2>
      <div class="kicker">Same months measured under both bases · mean YoY difference $overlap pp</div>
      <div class="chart"><img src="rebasing_comparison.png" alt="Rebasing comparison chart"></div>
    </div>

    <div class="glass panel foodgroups">
      <h2>Food-related aggregates</h2>
      <div class="kicker">Food, farm produce, imported food and COICOP food and non-alcoholic beverages</div>
      <div class="chart"><img src="food_groups.png" alt="Food groups chart"></div>
    </div>

    <div class="glass panel heatmap">
      <h2>Annual COICOP contribution heatmap</h2>
      <div class="kicker">Mean division contribution to headline inflation by regime and year</div>
      <div class="chart"><img src="contribution_heatmap.png" alt="Contribution heatmap"></div>
    </div>
  </section>

  <footer class="glass footer">
    <span>Source: NBS monthly CPI workbooks · 91 files · cleaned in scripts/build_dataset.py</span>
    <span>Full tables in outputs/tables/ · method and caveats in README.md</span>
  </footer>
</div>
</body>
</html>
"""
    )

    html = template.substitute(
        month=e(month),
        headline=fmt(headline),
        mom=fmt(mom, 2),
        annualised=fmt(annualised),
        food_yoy=fmt(food_yoy),
        core_yoy=fmt(core_yoy),
        spread=fmt(spread),
        state_low_name=e(state_low["state"]),
        state_high_name=e(state_high["state"]),
        state_low=fmt(state_low["yoy_all"]),
        state_high=fmt(state_high["yoy_all"]),
        driver_rows="".join(driver_rows),
        food_contribution=fmt(food_div["contribution_pp"], 2),
        food_share=fmt(food_share),
        inherited=fmt(inherited, 2),
        current=fmt(current, 2),
        overlap=fmt(overlap_abs, 2),
        shock_headline=fmt(shock_headline),
        rebased_headline=fmt(rebased_headline),
        food_bits="".join(food_bits),
    )
    html_path = OUT / "dashboard.html"
    html_path.write_text(html, encoding="utf-8")

    from playwright.sync_api import sync_playwright

    chrome_candidates = [
        Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
        Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
        Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
        Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    ]
    executable = next((path for path in chrome_candidates if path.exists()), None)
    with sync_playwright() as playwright:
        launch_args = {"headless": True}
        if executable is not None:
            launch_args["executable_path"] = str(executable)
        browser = playwright.chromium.launch(**launch_args)
        page = browser.new_page(viewport={"width": 1600, "height": 1000}, device_scale_factor=2)
        page.goto(html_path.as_uri(), wait_until="load")
        page.wait_for_timeout(1500)
        page.screenshot(path=str(OUT / "dashboard.png"), full_page=True)
        browser.close()

    print("wrote", html_path)
    print("wrote", OUT / "dashboard.png")


if __name__ == "__main__":
    main()
