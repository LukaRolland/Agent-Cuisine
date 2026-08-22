---
name: weekly-meal-plan
description: >-
  Plans the weekly vegetarian student meal schedule (budget, proteins, batch
  cooking, Super U prices, pantry, recipe ratings). Use when the user answers
  Saturday constraints, asks for the meal plan, shopping list, inventory,
  recipes, or mentions RU, courses, placard, or data/recipes.json.
---

# Weekly meal plan

Read these files before inventing anything:

- `data/user-profile.yaml` — régime, 50 €, 120 g protéines, Super U, four
- `data/prices.json` — **only** real prices; never overwrite with LLM guesses
- `data/pantry.json` — stock to deduct from the next shop
- `data/ratings.json` — 1 = ban, 5 = prefer
- `data/recipes.json` — catalogue + user TikTok recipes (`tryNextWeek`)
- `data/week.json` — current published week

Write back only after validation (budget ≤ 50 € purchase cost).

## Saturday flow

1. Ask exactly: `Avez-vous des contraintes particulières cette semaine ?`
2. Parse the reply to JSON constraints (no form). RU lunches stay out of home meals. RU savings do **not** raise the grocery cap.
3. Build **preparations** (chili ×4), not 21 independent meals. 2–3 breakfasts max. Oven ≤ 2–3 unless banned this week.
4. Subtract `pantry.json` from ingredient needs, then round remaining to Super U pack sizes in `prices.json`. If a pantry item exists (3 eggs, 1 broccoli), use it in a recipe this week.
5. Score candidates: protein/€, cook time, pack reuse, few oven trips, variety. Strict fail if vegetarian/budget/equipment broken.
6. Publish `data/week.json`. Rewrite estimated `pantry.json` (leftovers after this plan, `source: estimate-after-plan`). Keep user-only items they added by hand if still plausible.
7. Do not regenerate `app/index.html` unless the UI itself must change — the app loads JSON.

## Ratings and new recipes

- Stars live in `data/ratings.json` (`stars.<id>` 1–5).
- **1 star:** never schedule again. Substitute another recipe so protein, veg, and variety still hold. Do not leave a hole in the week.
- **5 stars:** prefer when constraints allow; still rotate (not 7× the same plate).
- In `data/recipes.json`, if `tryNextWeek: true` (and not `archived`), include it **once** next week, then set `tryNextWeek: false`. After that, frequency follows stars + nutrition.
- Ignore the object `id: TIKTOK-MODELE`.
- Never schedule fish/meat. `poivrons-tomates-oeufs` is the chickpea swap of a tuna TikTok.
- If `sourceUrl` exists, that TikTok is the method — do not invent long steps.

## Prices

If the UI / `data/prices.json` was edited (Super U), those numbers win. Add a missing product only with a stated Super U price from the user, never a fabricated one.

## Health floor

Every home day still needs a protein source, a starch, and a vegetable/fruit. Do not drop eggs/legumes entirely for 5-star pasta.

Whey (~20–30 g) and creatine (3–5 g/day, water, anytime) are **outside** the grocery budget. Plate protein can sit under 120 g/day; whey fills the gap. Never invent a recipe just to chase 120 g on the plate.
