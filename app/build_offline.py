"""Build a phone file that shows the list even if JavaScript never runs.

Safari « Enregistrer dans Fichiers » and iOS Quick Look do not execute JS.
They keep the original HTML, so a SPA stuck on « Chargement… » stays blank.
This writes a static semaine.html (and a .txt fallback) with the list already in the page.
"""
from __future__ import annotations

import html
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
APP = ROOT / "app"
DATA = ROOT / "data"


def esc(value: object) -> str:
    return html.escape(str(value if value is not None else ""), quote=True)


def euro(n: object) -> str:
    return f"{float(n or 0):.2f}".replace(".", ",") + " €"


def load() -> dict:
    return {
        "prices": json.loads((DATA / "prices.json").read_text(encoding="utf-8")),
        "pantry": json.loads((DATA / "pantry.json").read_text(encoding="utf-8")),
        "ratings": json.loads((DATA / "ratings.json").read_text(encoding="utf-8")),
        "recipes": json.loads((DATA / "recipes.json").read_text(encoding="utf-8")),
        "week": json.loads((DATA / "week.json").read_text(encoding="utf-8")),
    }


def shop_items(boot: dict) -> list[dict]:
    prices = boot["prices"]["items"]
    rows = []
    for aisle in boot["week"]["shop"]:
        for sku in aisle["ids"]:
            item = prices.get(sku)
            if not item:
                continue
            rows.append({"id": sku, "aisle": aisle["aisle"], **item})
    return rows


def render_courses(boot: dict) -> str:
    blocks = []
    current = None
    for item in shop_items(boot):
        if item["aisle"] != current:
            current = item["aisle"]
            blocks.append(f'<div class="aisle">{esc(current)}</div>')
        blocks.append(
            f"""<label class="row">
  <input type="checkbox" />
  <span><span class="name">{esc(item["name"])}</span><span class="meta">{esc(item.get("qtyLabel", ""))}</span></span>
  <span class="price">{esc(euro(item.get("price")))}</span>
</label>"""
        )
    return "\n".join(blocks)


def meal_cell(boot: dict, meal_id: str) -> str:
    meal = boot["week"]["meals"].get(meal_id)
    if not meal:
        return esc(meal_id)
    if meal.get("ext"):
        return '<span class="ext">RU</span>'
    recipe = meal.get("recipe") or ""
    href = f"#r-{recipe}" if recipe else "#recettes"
    return (
        f'<a class="link" href="{esc(href)}">{esc(meal["name"])}</a>'
        f'<div class="slot">~{esc(meal.get("protein", "?"))} g</div>'
    )


def render_semaine(boot: dict) -> str:
    week = boot["week"]
    rows = []
    for day in week["days"]:
        rows.append(
            "<tr>"
            f"<td><b>{esc(day['d'])}</b></td>"
            f"<td>{meal_cell(boot, day['matin'])}</td>"
            f"<td>{meal_cell(boot, day['midi'])}</td>"
            f"<td>{meal_cell(boot, day['soir'])}</td>"
            "</tr>"
        )
    batches = []
    for batch in week.get("batches") or []:
        batches.append(
            f"""<div class="card">
  <h3>{esc(batch["name"])} · {esc(batch["portions"])} portions</h3>
  <p>{esc(batch.get("when", ""))}</p>
  <div class="uses">{esc(batch.get("uses", ""))}</div>
</div>"""
        )
    return f"""<p class="note">{esc(week.get("note", ""))}</p>
<table class="week">
  <thead><tr><th></th><th>Matin</th><th>Midi</th><th>Soir</th></tr></thead>
  <tbody>
    {"".join(rows)}
  </tbody>
</table>
<div class="aisle">Préparer samedi</div>
{"".join(batches)}"""


def star_line(n: int) -> str:
    filled = "★" * n
    empty = "☆" * (5 - n)
    if n == 1:
        label = "Ne plus refaire"
    elif n == 5:
        label = "Priorité"
    elif n:
        label = f"{n} / 5"
    else:
        label = "Pas encore noté"
    return f'<p class="stars">{esc(filled + empty)} <span class="meta">{esc(label)}</span></p>'


def render_recettes(boot: dict) -> str:
    stars = (boot["ratings"].get("stars") or {})
    parts = []
    for recipe in boot["recipes"].get("recipes") or []:
        if recipe.get("archived"):
            continue
        rid = recipe["id"]
        n = int(stars.get(rid) or 0)
        prot = recipe.get("proteinPerServing") or recipe.get("protein")
        cost = recipe.get("costPerServing")
        cost_txt = f" · {euro(cost)} / part" if cost else ""
        if recipe.get("sourceUrl"):
            how = (
                f'<p><a class="tiktok" href="{esc(recipe["sourceUrl"])}">'
                "Voir comment faire — TikTok</a></p>"
            )
        else:
            steps = "".join(f"<li>{esc(step)}</li>" for step in recipe.get("steps") or [])
            how = f"<ol>{steps}</ol>" if steps else ""
        extra = f'<p class="meta">{esc(recipe["notes"])}</p>' if recipe.get("notes") else ""
        ings = " · ".join(str(x) for x in recipe.get("ingredients") or [])
        parts.append(
            f"""<details class="recipe" id="r-{esc(rid)}">
  <summary>{esc(recipe["name"])}<span class="sub">{esc(prot or "?")} g{esc(cost_txt)}</span></summary>
  {star_line(n)}
  <p class="meta">{esc(recipe.get("time") or "")} · {esc(recipe.get("keep") or "")}</p>
  <p>{esc(ings)}</p>
  {extra}
  {how}
</details>"""
        )
    return "\n".join(parts)


def render_stock(boot: dict) -> str:
    pantry = boot["pantry"]
    rows = []
    for item in pantry.get("items") or []:
        rows.append(
            f"""<div class="row inv">
  <div><span class="name">{esc(item["name"])}</span><span class="meta">{esc(item.get("unit", ""))}</span></div>
  <div class="price">{esc(item.get("qty", ""))}</div>
</div>"""
        )
    return f'<p class="note">{esc(pantry.get("note", ""))}</p>\n' + "\n".join(rows)


def render_budget(boot: dict) -> str:
    week = boot["week"]
    total = sum(float(i.get("price") or 0) for i in shop_items(boot))
    store = boot["prices"].get("store") or "Super U"
    return f"""<div class="kvs">
  <div><b>{esc(euro(week["budgetMax"]))}</b><span>Plafond courses</span></div>
  <div><b>{esc(euro(total))}</b><span>À la caisse ({esc(store)})</span></div>
  <div><b>{esc(euro(week.get("consumedEstimate", 0)))}</b><span>Consommé cette semaine</span></div>
  <div><b>{esc(euro(float(week["budgetMax"]) - total))}</b><span>Marge</span></div>
</div>
<p class="note">Prix indicatifs — à corriger au crayon au Super U si besoin.</p>"""


def render_txt(boot: dict) -> str:
    week = boot["week"]
    items = shop_items(boot)
    total = sum(float(i.get("price") or 0) for i in items)
    lines = [
        week.get("title") or "Semaine",
        f"{boot['prices'].get('store') or 'Super U'} — {euro(total)} / {euro(week['budgetMax'])}",
        "",
        "COURSES",
        "",
    ]
    aisle = None
    for item in items:
        if item["aisle"] != aisle:
            aisle = item["aisle"]
            lines += ["", aisle.upper(), ""]
        lines.append(
            f"[ ] {item['name']} — {item.get('qtyLabel', '')} — {euro(item.get('price'))}"
        )
    lines += ["", "SEMAINE", "", week.get("note") or "", ""]
    for day in week["days"]:
        def name(mid: str) -> str:
            meal = week["meals"].get(mid) or {}
            return str(meal.get("name") or mid)

        lines.append(
            f"{day['d']}: {name(day['matin'])} / {name(day['midi'])} / {name(day['soir'])}"
        )
    lines += ["", "BATCH SAMEDI", ""]
    for batch in week.get("batches") or []:
        lines.append(f"- {batch['name']} ({batch['portions']} portions) — {batch.get('when', '')}")
        lines.append(f"  {batch.get('uses', '')}")
    lines += ["", "PLACARD", ""]
    for item in boot["pantry"].get("items") or []:
        lines.append(f"- {item['name']}: {item.get('qty', '')} {item.get('unit', '')}")
    return "\n".join(lines).strip() + "\n"


def render_html(boot: dict) -> str:
    week = boot["week"]
    items = shop_items(boot)
    total = sum(float(i.get("price") or 0) for i in items)
    n = len(items)
    return f"""<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover" />
  <meta name="apple-mobile-web-app-capable" content="yes" />
  <meta name="apple-mobile-web-app-status-bar-style" content="black-translucent" />
  <meta name="theme-color" content="#161410" />
  <title>{esc(week.get("title") or "Semaine")}</title>
  <style>
    :root {{
      --bg: #161410; --bg-2: #1e1b16; --ink: #f3eadc; --muted: #b7ae9e;
      --dim: #8a8274; --line: #2f2b24; --accent: #c9d4a3; --warn: #e0b07a;
      --pad: max(16px, env(safe-area-inset-left));
    }}
    * {{ box-sizing: border-box; }}
    html, body {{ margin: 0; background: var(--bg); color: var(--ink); }}
    body {{
      font: 16px/1.45 -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      padding-bottom: calc(28px + env(safe-area-inset-bottom));
    }}
    header.app {{
      position: sticky; top: 0; z-index: 5; background: var(--bg);
      padding: calc(12px + env(safe-area-inset-top)) var(--pad) 10px;
      border-bottom: 1px solid var(--line);
    }}
    header.app h1 {{
      font-size: 13px; font-weight: 600; letter-spacing: .04em;
      text-transform: uppercase; color: var(--dim); margin: 0 0 4px;
    }}
    .totals {{ display: flex; justify-content: space-between; align-items: baseline; gap: 12px; }}
    .totals strong {{ font-size: 20px; font-weight: 650; letter-spacing: -.02em; }}
    .totals span {{ color: var(--muted); font-size: 13px; }}
    .jump {{
      display: flex; flex-wrap: wrap; gap: 8px; margin-top: 10px;
    }}
    .jump a {{
      color: var(--accent); text-decoration: none; font: 650 11px/1 sans-serif;
      letter-spacing: .04em; text-transform: uppercase;
      border: 1px solid var(--line); padding: 8px 10px; border-radius: 8px;
      background: var(--bg-2);
    }}
    main {{ padding: 12px var(--pad) 24px; }}
    section {{ padding-top: 8px; }}
    h2 {{
      font-size: 12px; font-weight: 650; letter-spacing: .08em;
      text-transform: uppercase; color: var(--dim); margin: 22px 0 8px;
    }}
    .aisle {{ margin: 18px 0 8px; font-size: 12px; font-weight: 650;
      letter-spacing: .08em; text-transform: uppercase; color: var(--dim); }}
    .row {{
      display: grid; grid-template-columns: 28px 1fr auto; gap: 12px;
      align-items: center; padding: 12px 0; min-height: 52px;
      border-bottom: 1px solid var(--line);
    }}
    .row.inv {{ grid-template-columns: 1fr auto; }}
    .row input {{ width: 22px; height: 22px; accent-color: var(--accent); }}
    .row:has(input:checked) .name, .row:has(input:checked) .meta, .row:has(input:checked) .price {{
      color: var(--dim); text-decoration: line-through;
    }}
    .name {{ font-weight: 600; }}
    .meta {{ display: inline; color: var(--muted); font-size: 13px; font-weight: 400; }}
    span.meta {{ display: block; }}
    .price {{ font-variant-numeric: tabular-nums; color: var(--muted); font-size: 14px; }}
    table.week {{ width: 100%; border-collapse: collapse; font-size: 14px; }}
    table.week th {{ text-align: left; color: var(--dim); font-size: 11px;
      text-transform: uppercase; letter-spacing: .06em; padding: 8px 6px; font-weight: 650; }}
    table.week td {{ padding: 10px 6px; border-top: 1px solid var(--line); vertical-align: top; }}
    table.week .slot {{ color: var(--muted); font-size: 12px; }}
    a.link {{ color: var(--ink); font-weight: 600; text-decoration: none; }}
    .ext {{ color: var(--dim); font-style: italic; font-weight: 500; }}
    .card {{ background: var(--bg-2); border: 1px solid var(--line); padding: 14px; margin: 10px 0; }}
    .card h3 {{ margin: 0 0 6px; font-size: 16px; }}
    .card p, .card li {{ color: var(--muted); }}
    .kvs {{ display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin: 12px 0; }}
    .kvs div {{ background: var(--bg-2); border: 1px solid var(--line); padding: 12px; }}
    .kvs b {{ display: block; font-size: 20px; font-weight: 650; }}
    .kvs span {{ color: var(--muted); font-size: 12px; }}
    details.recipe {{ border-bottom: 1px solid var(--line); padding: 12px 0; }}
    details.recipe summary {{
      font-weight: 650; cursor: pointer; list-style: none;
      display: flex; justify-content: space-between; gap: 8px; align-items: baseline;
    }}
    details.recipe summary::-webkit-details-marker {{ display: none; }}
    details.recipe .sub {{ color: var(--muted); font-size: 13px; font-weight: 400; }}
    .uses {{ margin-top: 8px; font-size: 13px; color: var(--accent); }}
    .note {{ color: var(--muted); font-size: 14px; margin: 8px 0 16px; }}
    a.tiktok {{ color: var(--accent); font-weight: 650; word-break: break-all; }}
    .stars {{ color: var(--warn); margin: 8px 0; }}
    .hint {{
      background: var(--bg-2); border: 1px solid var(--line);
      padding: 12px; margin: 0 0 16px; font-size: 14px; color: var(--muted);
    }}
    .hint b {{ color: var(--ink); }}
    a.txt {{ color: var(--accent); }}
  </style>
</head>
<body>
  <header class="app">
    <h1>{esc(week.get("title") or "Semaine")}</h1>
    <div class="totals">
      <strong>{esc(euro(total))} / {esc(euro(week["budgetMax"]))}</strong>
      <span>{esc(n)} articles · {esc(boot["prices"].get("store") or "Super U")}</span>
    </div>
    <nav class="jump">
      <a href="#courses">Courses</a>
      <a href="#semaine">Semaine</a>
      <a href="#recettes">Recettes</a>
      <a href="#stock">Stock</a>
      <a href="#budget">Budget</a>
    </nav>
  </header>
  <main>
    <p class="hint">Safari → Partager → <b>Sur l’écran d’accueil</b> (ou Ajouter à l’écran d’accueil).
      Ensuite l’icône ouvre cette liste. Version texte : <a class="txt" href="semaine.txt">semaine.txt</a>.</p>
    <section id="courses">
      <h2>Courses</h2>
      {render_courses(boot)}
    </section>
    <section id="semaine">
      <h2>Semaine</h2>
      {render_semaine(boot)}
    </section>
    <section id="recettes">
      <h2>Recettes</h2>
      {render_recettes(boot)}
    </section>
    <section id="stock">
      <h2>Stock</h2>
      {render_stock(boot)}
    </section>
    <section id="budget">
      <h2>Budget</h2>
      {render_budget(boot)}
    </section>
  </main>
</body>
</html>
"""


def main() -> None:
    boot = load()
    html_doc = render_html(boot)
    txt_doc = render_txt(boot)
    html_path = APP / "semaine.html"
    offline_path = APP / "semaine-offline.html"
    txt_path = APP / "semaine.txt"
    docs = ROOT / "docs"
    docs.mkdir(parents=True, exist_ok=True)
    (docs / ".nojekyll").write_text("", encoding="utf-8")
    (docs / "index.html").write_text(html_doc, encoding="utf-8")
    (docs / "semaine.txt").write_text(txt_doc, encoding="utf-8")
    html_path.write_text(html_doc, encoding="utf-8")
    offline_path.write_text(html_doc, encoding="utf-8")
    txt_path.write_text(txt_doc, encoding="utf-8")
    zpath = APP / "semaine.zip"
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("semaine.html", html_doc)
        zf.writestr("semaine.txt", txt_doc)
    print(html_path)
    print(docs / "index.html")
    print(txt_path)
    print(zpath)


if __name__ == "__main__":
    main()
