"""Build the portfolio page and card preview from the SQL results.

Usage:  python run_analysis.py && python build_page.py
Writes ../healthcare_ed_throughput.html and ../healthcare_ed_preview.svg.
"""
import csv
import html
from pathlib import Path

HERE = Path(__file__).resolve().parent
SITE = HERE.parent
R = HERE / "results"

NAVY, GOLD, MUTED, GRID = "#0F2040", "#C9A84C", "#5A6272", "#E8EAED"


def read(name):
    with open(R / f"{name}.csv", newline="") as f:
        return list(csv.DictReader(f))


def fmt(x):
    x = float(x)
    return f"{x:.0f}" if x.is_integer() else f"{x:.1f}"


def bar_chart(rows, label_key, value_key, title, unit="", highlight=None,
              width=560, bar_h=30, label_w=150, value_fmt=fmt):
    """Horizontal bar chart as inline SVG."""
    gap, top = 12, 8
    vmax = max(float(r[value_key]) for r in rows)
    plot_w = width - label_w - 95
    height = top + len(rows) * (bar_h + gap)
    parts = [f'<svg viewBox="0 0 {width} {height}" width="100%" role="img" '
             f'aria-label="{html.escape(title)}" xmlns="http://www.w3.org/2000/svg" '
             f'style="font-family:DM Sans,system-ui,sans-serif">']
    for i, r in enumerate(rows):
        y = top + i * (bar_h + gap)
        v = float(r[value_key])
        w = max(2, plot_w * v / vmax)
        color = GOLD if highlight and highlight(r) else NAVY
        parts.append(
            f'<text x="{label_w - 10}" y="{y + bar_h * 0.66}" text-anchor="end" '
            f'font-size="14" fill="{NAVY}">{html.escape(r[label_key])}</text>'
            f'<rect x="{label_w}" y="{y}" width="{w:.1f}" height="{bar_h}" rx="4" fill="{color}"/>'
            f'<text x="{label_w + w + 8:.1f}" y="{y + bar_h * 0.66}" font-size="14" '
            f'font-weight="600" fill="{NAVY}">{value_fmt(v)}{unit}</text>')
    parts.append("</svg>")
    return "".join(parts)


def main():
    cov = read("q01_coverage")[0]
    vol = read("q02_ed_time_by_volume")
    lwbs = read("q03_left_without_seen_by_quartile")
    psych = read("q04_psych_gap")[0]
    states = read("q05_state_ranking")
    stars = read("q06_ed_time_by_star_rating")

    vol_rows = [{"label": r["ed_volume"].capitalize() + " volume", "v": r["median_minutes"]} for r in vol]
    lw_rows = [{"label": f'Q{r["time_quartile"]}: {fmt(r["min_minutes"])}–{fmt(r["max_minutes"])} min',
                "v": r["avg_left_without_seen_pct"]} for r in lwbs]
    ps_rows = [{"label": "All discharged", "v": psych["median_general_minutes"]},
               {"label": "Mental health", "v": psych["median_psych_minutes"]}]
    top5, bottom5 = states[:5], states[-5:]
    st_rows = [{"label": r["state"], "v": r["median_minutes"], "top": True} for r in top5] + \
              [{"label": r["state"], "v": r["median_minutes"], "top": False} for r in bottom5]
    star_rows = [{"label": "★" * int(r["star_rating"]), "v": r["median_minutes"]} for r in stars]

    low, vhigh = float(vol[0]["median_minutes"]), float(vol[-1]["median_minutes"])
    q1, q4 = float(lwbs[0]["avg_left_without_seen_pct"]), float(lwbs[-1]["avg_left_without_seen_pct"])
    star_min = min(float(r["median_minutes"]) for r in stars)
    star_max = max(float(r["median_minutes"]) for r in stars)

    c_vol = bar_chart(vol_rows, "label", "v", "Median ED minutes by ED volume", " min",
                      highlight=lambda r: r is vol_rows[-1])
    c_lw = bar_chart(lw_rows, "label", "v", "Patients who left before being seen, by ED time quartile",
                     "%", label_w=190, highlight=lambda r: r is lw_rows[-1],
                     value_fmt=lambda x: f"{x:.2f}".rstrip("0").rstrip("."))
    c_ps = bar_chart(ps_rows, "label", "v", "Median ED minutes, mental health vs all discharged patients",
                     " min", label_w=150, highlight=lambda r: r is ps_rows[-1])
    c_st = bar_chart(st_rows, "label", "v", "Five longest and five shortest state medians", " min",
                     label_w=60, bar_h=24, highlight=lambda r: r["top"])
    c_star = bar_chart(star_rows, "label", "v", "Median ED minutes by CMS star rating", " min",
                       label_w=90, bar_h=24)

    stat = lambda big, small: (f'<div class="stat"><strong>{big}</strong><span>{small}</span></div>')
    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>Emergency Department Wait Times Across U.S. Hospitals (SQL) | Cameron Batts</title>
<meta name="description" content="SQL analysis of CMS Care Compare data for {int(cov['report_median_ed_time']):,} U.S. hospitals: how ED volume, patients leaving before being seen and mental health visits relate to emergency department time."/>
<link href="https://fonts.googleapis.com/css2?family=DM+Serif+Display&amp;family=DM+Sans:wght@400;500;600&amp;display=swap" rel="stylesheet"/>
<style>
*{{box-sizing:border-box}}
body{{margin:0;background:#F7F8FA;color:{NAVY};font:16px/1.65 'DM Sans',system-ui,sans-serif}}
header{{background:#0D1B2E;color:#fff;padding:2.5rem 1.25rem 2rem}}
header .wrap,main{{max-width:900px;margin:0 auto}}
header a{{color:#E8C97A;text-decoration:none;font-size:.9rem}}
h1{{font-family:'DM Serif Display',serif;font-weight:400;font-size:clamp(1.9rem,4vw,2.6rem);line-height:1.15;margin:.8rem 0 .4rem}}
header p{{color:#A8AFBA;margin:0}}
.tags{{margin-top:1rem;display:flex;flex-wrap:wrap;gap:.5rem}}
.tags span{{border:1px solid rgba(232,201,122,.45);color:#E8C97A;border-radius:999px;padding:.15rem .7rem;font-size:.8rem}}
main{{padding:2rem 1.25rem 3rem}}
h2{{font-family:'DM Serif Display',serif;font-weight:400;font-size:1.6rem;margin:2.4rem 0 .6rem;padding-bottom:.3rem;border-bottom:2px solid #E8C97A;display:inline-block}}
.stats{{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:.75rem;margin:1rem 0}}
.stat{{background:#fff;border:1px solid {GRID};border-radius:12px;padding:.9rem}}
.stat strong{{display:block;font-family:'DM Serif Display',serif;font-weight:400;font-size:1.7rem;line-height:1.2}}
.stat span{{font-size:.85rem;color:{MUTED}}}
figure{{background:#fff;border:1px solid {GRID};border-radius:12px;padding:1.25rem;margin:1rem 0 1.5rem}}
figure svg{{min-width:440px}}
figure{{overflow-x:auto}}
figcaption{{font-size:.9rem;color:{MUTED};margin-top:.6rem}}
h3{{font-size:1.1rem;margin:1.6rem 0 .3rem}}
pre{{background:#0D1B2E;color:#F2DFA0;border-radius:12px;padding:1rem 1.2rem;overflow-x:auto;font-size:.85rem;line-height:1.5}}
a{{color:#1A3560}}
.links a{{display:inline-block;margin:.3rem .5rem .3rem 0;padding:.45rem .9rem;border:1px solid {NAVY};border-radius:8px;text-decoration:none}}
@media(max-width:640px){{.stats{{grid-template-columns:repeat(2,minmax(0,1fr))}}}}
</style>
</head>
<body>
<header><div class="wrap">
<a href="https://cameron-batts.github.io/">← Portfolio</a>
<h1>Emergency Department Wait Times Across U.S. Hospitals</h1>
<p>Cameron Batts · SQL analysis of CMS Care Compare data</p>
<div class="tags"><span>SQL</span><span>SQLite</span><span>Window functions</span><span>Healthcare operations</span><span>CMS data</span></div>
</div></header>
<main>

<h2>Question</h2>
<p>Where do patients spend the longest time in U.S. emergency departments, and what goes with long ED stays? I looked at how ED time relates to ED volume, to patients leaving before a clinician sees them, and to mental health visits.</p>

<div class="stats">
{stat(f"{int(cov['report_median_ed_time']):,}", "hospitals with reported ED times")}
{stat(f"{fmt(cov['national_median_minutes'])} min", "national median time in the ED")}
{stat(f"{q4 / q1:.1f}x", "more patients leave unseen at the slowest EDs")}
{stat(f"+{fmt(psych['median_gap_minutes'])} min", "extra time for mental health patients")}
</div>

<h2>Findings</h2>

<h3>1. Busier EDs keep patients longer</h3>
<figure>{c_vol}<figcaption>Median of hospital ED times (discharged patients, measure OP-18b) by CMS volume category. {int(vol[-1]["hospitals"])} very high volume and {int(vol[0]["hospitals"])} low volume hospitals.</figcaption></figure>
<p>Patients at very high volume EDs spend a median of {fmt(vhigh)} minutes, about {fmt(vhigh - low)} minutes longer than at low volume EDs ({fmt(low)} minutes). The jump is largest between low and medium volume.</p>

<h3>2. Long ED times go with more patients leaving unseen</h3>
<figure>{c_lw}<figcaption>Hospitals split into four equal groups by median ED time (SQL <code>NTILE(4)</code>), with the average share of patients who left before being seen (OP-22).</figcaption></figure>
<p>In the slowest quarter of hospitals, {q4:.2f}% of ED patients left before being seen, compared with {q1:.1f}% in the fastest quarter.</p>

<h3>3. Mental health patients wait much longer</h3>
<figure>{c_ps}<figcaption>Same {int(psych['hospitals']):,} hospitals reporting both measures (OP-18b and OP-18c).</figcaption></figure>
<p>At hospitals reporting both measures, mental health patients spend a median of {fmt(psych['median_psych_minutes'])} minutes in the ED versus {fmt(psych['median_general_minutes'])} minutes for all discharged patients. At {psych['pct_psych_at_least_double']}% of these hospitals, mental health patients spend at least twice as long.</p>

<h3>4. State differences are large</h3>
<figure>{c_st}<figcaption>States with at least 10 reporting hospitals, ranked by the median of their hospitals' ED times. Gold: five longest. Navy: five shortest.</figcaption></figure>
<p>{top5[0]['state']} has the longest median at {fmt(top5[0]['median_minutes'])} minutes, more than double {bottom5[-1]['state']} at {fmt(bottom5[-1]['median_minutes'])} minutes. States with many rural, low volume EDs rank shortest, so part of this gap reflects the volume pattern in finding 1.</p>

<h3>5. Star ratings say little about ED speed</h3>
<figure>{c_star}<figcaption>Median ED time by CMS overall hospital star rating.</figcaption></figure>
<p>Median ED time only ranges from {fmt(star_min)} to {fmt(star_max)} minutes across one to five star hospitals. The overall rating is not a good guide to ED throughput, so ED measures need to be tracked on their own.</p>

<h2>What this means for operations</h2>
<ul>
<li>Track left-before-seen alongside ED time. They move together, and left-before-seen counts the patients the ED lost.</li>
<li>Treat mental health boarding as its own throughput problem, with its own targets and capacity plan.</li>
<li>Benchmark against EDs of similar volume, not the national average.</li>
</ul>

<h2>How I built it</h2>
<p>I loaded three CMS files into SQLite as raw text tables, then used SQL views to type and clean them (CMS reports suppressed values as text like "Not Available", which I set to NULL so they don't count as zero). I pivoted the long measure table to one row per hospital and wrote the analysis as named queries. SQLite has no <code>MEDIAN()</code>, so medians use window functions:</p>
<pre><code>WITH ordered AS (
    SELECT ed_volume, median_ed_minutes AS v,
           ROW_NUMBER() OVER (PARTITION BY ed_volume ORDER BY median_ed_minutes) AS rn,
           COUNT(*)     OVER (PARTITION BY ed_volume)                            AS n
    FROM ed_hospital
    WHERE ed_volume IS NOT NULL AND median_ed_minutes IS NOT NULL
)
SELECT ed_volume, MAX(n) AS hospitals,
       AVG(CASE WHEN rn IN ((n + 1) / 2, (n + 2) / 2) THEN v END) AS median_minutes
FROM ordered
GROUP BY ed_volume;</code></pre>
<p>SQL used: CTEs, conditional aggregation for the pivot, <code>JOIN</code>s, <code>ROW_NUMBER</code>, <code>NTILE</code>, <code>RANK</code> and windowed <code>SUM</code>. A short Python script loads the CSVs, runs the queries and builds this page from the results.</p>

<h2>Data</h2>
<p><a href="https://data.cms.gov/provider-data/topics/hospitals">CMS Hospital Care Compare</a>, hospitals data released August 2026. ED time measures cover October 2024 to September 2025; ED volume and left-before-seen cover calendar year 2024. {int(cov['hospitals_in_file']):,} hospitals are in the ED file and {int(cov['report_median_ed_time']):,} report a median ED time. These are hospital-level results, so they show patterns across hospitals, not causes.</p>

<div class="links">
<a href="https://github.com/Cameron-Batts/Cameron-Batts.github.io/tree/main/healthcare-ed-throughput">View SQL &amp; code</a>
<a href="https://github.com/Cameron-Batts/Cameron-Batts.github.io/blob/main/healthcare-ed-throughput/sql/02_analysis.sql">Analysis queries</a>
</div>
</main>
</body>
</html>
"""
    (SITE / "healthcare_ed_throughput.html").write_text(page, encoding="utf-8")

    # Card preview: volume chart on white with a title.
    preview = (f'<svg viewBox="0 0 500 345" xmlns="http://www.w3.org/2000/svg" '
               f'style="font-family:DM Sans,system-ui,sans-serif"><rect width="500" height="345" fill="#fff"/>'
               f'<text x="20" y="40" font-size="20" font-weight="600" fill="{NAVY}">Median ED minutes by ED volume</text>'
               f'<text x="20" y="66" font-size="14" fill="{MUTED}">CMS Care Compare · {int(cov["report_median_ed_time"]):,} U.S. hospitals</text>'
               f'<g transform="translate(20,90)">{bar_chart(vol_rows, "label", "v", "Median ED minutes by ED volume", " min", highlight=lambda r: r is vol_rows[-1], width=460, bar_h=42)}</g></svg>')
    preview = preview.replace('width="100%" ', 'width="460" height="230" ', 1)
    (SITE / "healthcare_ed_preview.svg").write_text(preview, encoding="utf-8")
    print("wrote healthcare_ed_throughput.html and healthcare_ed_preview.svg")


if __name__ == "__main__":
    main()
