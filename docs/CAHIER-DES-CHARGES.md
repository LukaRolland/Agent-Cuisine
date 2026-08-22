# Cahier des charges — agent repas hebdomadaire

Agent Cursor d’optimisation alimentaire : végétarien, musculation, budget étudiant. Il ne génère pas 21 repas indépendants. Il construit des **préparations** réutilisées, épuise les formats d’achat, et publie un plan lisible sur téléphone.

## Décision de livrable : page web du repo (pas Notion)

**Git = cerveau. `app/index.html` = magasin et cuisine.**

L’app Cursor téléphone pilote des agents : elle n’ouvre pas de canvas, ni de fichier, ni une liste à cocher. Notion ajouterait une API, un partage d’intégration, et des pages à reconstruire chaque samedi — trop fragile pour cocher du seitan au Super U.

v1 : **`app/index.html`** + fichiers `data/` (la mémoire). Le HTML ne se régénère que si l’UI change.

- Sur PC : l’ouvrir dans Cursor (Simple Browser) ou Chrome.
- Sur téléphone : `http://<ip-pc>:8765` (serveur `python app/server.py`). Les cases, prix, stock et notes sont envoyés dans `data/`.
- Hors ligne : brouillon `localStorage` jusqu’à la prochaine sync Wi‑Fi.
- Chaque samedi, l’agent **régénère ce fichier** avec la nouvelle semaine. Aucun compte Notion.

Hors v1 : PWA « Ajouter à l’écran d’accueil », hébergement public, sync cloud des cases.

## Objectif produit

Chaque samedi, après ta réponse en langage naturel :

1. Parser tes contraintes (RU, soirs rapides, budget, interdits) **sans formulaire**.
2. Construire la semaine en **lots de préparation** (chili ×4, seitan ×3…).
3. Calculer une liste de courses à partir des **prix et formats réels**, en déduisant le **stock**.
4. Valider : courses ≤ 50 €, protéines, portions, pas de gaspillage de format d’achat.
5. Publier : `data/week.json` + `data/pantry.json` (reste estimé).

### Phrase exacte du rappel

> Avez-vous des contraintes particulières cette semaine ?

## Profil par défaut (modifiable dans `data/user-profile.yaml`)

| Champ | Valeur |
| --- | --- |
| Régime | Végétarien |
| Objectif | Musculation, protéines élevées |
| Budget courses | 50 € / semaine — **strict** |
| Cible protéines | **120 g / jour** |
| Magasin | **Super U** (prix dans `data/prices.json`, modifiables au crayon dans l’app) |
| Équipement | Plaques, micro-ondes, blender, congélateur |
| Four | Cuisine commune de la résidence : autorisé, **pas tous les jours** (contrainte souple, défaut ≤ 2–3 utilisations / semaine). Si le message samedi dit « flemme du four », le four est **interdit** cette semaine. |
| Style | Recettes faciles, peu de vaisselle, batch cooking |
| Petit-déjeuner | 2–3 recettes max sur 7 jours, pas 7 variantes |

Les économies RU **ne sont pas** réallouées au budget courses, sauf consigne explicite inverse.

## Contraintes

### Strictes (échec si violées)

- Végétarien.
- Coût d’**achat** (caisse) ≤ 50 €, sauf autorisation explicite dans le message.
- Aucun repas maison sur un créneau marqué externe (RU, resto, invité).
- Ne pas racheter ce que le stock couvre déjà.
- Recettes réalisables avec l’équipement déclaré (four = optionnel, jamais un prérequis quotidien).
- Maximum 3 tours optimiseur ↔ validateur ; si ça échoue encore, expliquer pourquoi au lieu de publier un plan hors budget.

### Souples (score, à maximiser dans cet ordre)

1. Protéines / euro
2. Temps de cuisine (batch, reprises)
3. Réutilisation des formats d’achat (le sachet de 600 g d’épinards doit partir)
4. Peu d’allers-retours au four commun (défaut ≤ 2–3/semaine)
5. Variété (pas le même plat 7 fois)
6. Peu de vaisselle

À plans strictement valides, on choisit le moins de temps, puis le plus bas coût d’achat, puis le plus de protéines.

## Logique RU (exemple canonique)

Message :

> Cette semaine je mange tous les midi au RU pour 1 €/repas, tu n'auras donc pas à faire les repas du midi sauf pour le samedi midi et le dimanche soir. Bien que je ferais des économies, pas la peine d'augmenter le budget course de la semaine.

Interprétation obligatoire :

| Créneau | Statut |
| --- | --- |
| Lun–Ven midi | Externe (RU) — 0 repas maison |
| Samedi midi | Maison |
| Dimanche midi | Maison (non exclu) |
| Dimanche soir | Maison (explicitement demandé) |
| Tous les autres soirs + petits-déj | Maison |

Budget courses : **toujours 50 €**. Les 5 × 1 € RU sont hors scope courses. Pas de « j’ai économisé 5 € donc j’achète du tempeh premium ».

Si le RU retire des protéines du midi, le dîner et/ou la collation doivent **rattraper** vers 120 g/j.

## Pipeline

```
Samedi (question)
    → Parser NL (LLM → JSON contraintes)
    → Chargement contexte (profil, pantry, prix, recettes, nutrition)
    → Optimiseur (2–3 plans candidats, raisonnement en préparations)
    → Validateur (scripts : budget, protéines, portions, gaspillage)
         ↺ max 3 fois si échec
    → Production : app/index.html + JSON + proposition de MAJ pantry
```

- **LLM** : langage naturel, composition des lots, rédaction des recettes.
- **Scripts** : tout ce qui est chiffrable (coût, protéines, arrondi aux formats d’achat, plafond 50 €).

Ne pas mettre toute la logique dans le prompt du skill.

## Deux coûts

Toujours afficher les deux :

- **Coût d’achat** : ce que tu paies à la caisse (paquets entiers). C’est lui qui est plafonné à 50 €.
- **Coût consommé** : prorata des grammes réellement utilisés cette semaine.

Exemple : riz 1 kg à 1,89 €, 400 g utilisés → achat 1,89 €, consommé 0,76 €. Le reste va dans `pantry.yaml` pour la semaine suivante.

## Nutrition (défaut 120 g/j)

| Créneau | Cible |
| --- | --- |
| Petit-déjeuner | ≈ 25 g |
| Déjeuner | ≈ 30–40 g (ignoré si RU, rattrapage ailleurs) |
| Collation | ≈ 15–25 g (optionnelle mais utile) |
| Dîner | ≈ 30–40 g |

Leviers autorisés : œufs, skyr / fromage blanc, lait, tofu, tempeh, seitan, légumineuses, soja texturé, fromage, lentilles, pois chiches, haricots.

Un plat « végétarien » sans estimation protéines n’est pas acceptable.

## Petits-déjeuners

2 ou 3 recettes sur la semaine, pas 7. Exemple : porridge protéiné (Lun/Mer/Ven), œufs + pain + fruit (Mar/Jeu/Sam), pancakes protéinés (Dim).

## Modèle de données (git) — pas de .env

`.env` sert aux secrets. La mémoire repas est dans `data/` :

```
data/user-profile.yaml
data/prices.json      # Super U — le crayon dans l’app écrit ici
data/pantry.json      # stock ; estimé après planning, corrigeable
data/ratings.json     # 1–5 étoiles par recette
data/recipes.json     # catalogue + tes recettes TikTok
data/week.json        # semaine affichée
```

### Prix

Source unique : `data/prices.json`. L’app (crayon) et l’agent les lisent. Jamais de prix inventé si le produit est déjà dans le fichier.

### Stock (`data/pantry.json`)

Après chaque planning, l’agent réécrit les restes estimés (`source: estimate-after-plan`). Avant les courses suivantes, tu corriges (brocoli acheté hors liste, 3 œufs restants, etc.). Ces quantités sont **consommées en priorité** la semaine d’après, pour baisser la caisse.

### Notes

`data/ratings.json` : 1 = ne plus jamais ; 5 = prioriser. Ça ne autorise pas un plan carencé : protéines, féculent, légume/fruit restent obligatoires.

### Recettes (`data/recipes.json`)

Fichier source à éditer. Duplique `TIKTOK-MODELE`, donne un nouvel `id`, mets `"tryNextWeek": true`. L’agent la place une fois la semaine suivante, puis suit la note. Ignore `TIKTOK-MODELE` lui-même (`archived`).

## Interface (`app/index.html`)

1. **Courses** — rayon, cases, crayon pour les prix
2. **Semaine** — 7 jours + lots samedi
3. **Recettes** — étapes + étoiles
4. **Stock** — placard éditable
5. **Budget** — plafond / caisse / consommé

Serveur : `python app/server.py` → enregistre `prices` / `pantry` / `ratings` via `/api/…`.

## Architecture Cursor

```
app/index.html
app/server.py
.cursor/skills/weekly-meal-plan/SKILL.md
data/…
docs/CAHIER-DES-CHARGES.md
```

Le skill lit/écrit `data/`. L’HTML charge ces JSON.

## Hors scope v1

- Scraping de prix
- Notion
- App Cursor téléphone comme écran de courses
- Tracking calories complet (protéines d’abord)
- Formulaire de contraintes
- Cron qui génère un plan **sans** ta réponse du samedi

## Phases restantes

1. Validateur budget / protéines (scripts)
2. Rappel samedi
3. Recalcul automatique du placard plus fin (grammes par recette)

L’UI, les fichiers `data/` et le skill sont en place.
