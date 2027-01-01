# Pairwell — architecture notes

A private PWA for Philipp & Eunice. Five tools: Skincare, Hair, Workout, Kitchen, Style.

**Live:** https://glowgiver.github.io/pairwell/ · repo `glowgiver/pairwell` (public)

Product language is **English** throughout — interface, data, commit messages.
Exercise vocabulary stays as it is ("RIR", "Hip Thrust"); that is the language
spoken in the gym. Ingredient names stay German; that is what is on the packet.

## Architecture — read before changing anything

**Two layers, decided deliberately** (not up for revisiting unless you raise it):

1. **`data/*.json`** — the truth. Routines, recipes, training plans, targets.
   No HTML, no styling, no UI logic.

2. **`hub/**/index.html`** — the display. Self-contained pages that work offline
   once the service worker has cached them. No runtime fetch of JSON.

**Why no runtime fetch:** offline reliability in a gym or a bathroom matters more
than loading one source live. Note the honest detail: the build scripts *inline*
the JSON as `const T = {…}` and render in the browser, so these are small
single-page apps with embedded data, not pre-rendered HTML. They are blank
without JavaScript.

**The bridge is `scripts/build_*.py`.** A manual step, no watcher.

```
data/*.json  --[scripts/build_*.py]-->  hub/**/index.html
```

## Layout

```
pairwell/
├── data/
│   ├── profiles.json      daily targets, mirror-meal logic
│   ├── training.json      9 sessions; still holds full exercise objects
│   ├── exercises.json     canonical library — 43 movements, one cue, one demo video
│   ├── routines.json      skincare (both people, two different shapes) + hair
│   ├── kitchen.json       standards + Asian Base Block + energyFactors
│   ├── foods.json         58 ingredients, per 100 g — so recipes hold no macros
│   ├── recipes.json       dishes as amounts only; macros derived, never typed
│   └── style.json         color type, wardrobe, brands, sizes — Philipp only so far
│
├── scripts/
│   ├── build_hub_page.py        all four day-based sources → the Today screen
│   ├── build_workout_page.py    training.json + exercises.json → workout page
│   ├── build_routines_page.py   routines.json → skincare + hair pages
│   ├── build_kitchen_page.py    kitchen.json → splitter + method
│   ├── build_style_page.py      style.json → style page (reference, no day logic)
│   ├── icon_set.py              reads scripts/icons/ for the pages that inline them
│   ├── build_sw.py              stamps hub/sw.js with the pages' own asset hashes
│   ├── recompute_macros.py      derives kitchen macros; holds no data itself
│   ├── read_inbox.py            inbox/*.md → recipes.json, blocking on unknowns
│   ├── adapt_recipe.py          fits a found recipe to the mirror-meal target
│   ├── check_targets.py         are the targets themselves arithmetically possible?
│   ├── check_routine_rules.py   checks both protocols against their own rules
│   ├── verify_videos.py         re-checks all 43 demo links for rot
│   ├── make_backup_doc.py       routines.json → backups/ standalone HTML
│   └── _archive/                one-time migration; refuses to run
│
├── sources/               GITIGNORED — the original documents the data came
│                          from. Two still contain the locating detail that was
│                          scrubbed in 9bf4883, so they must never be committed.
│                          Kept because three transcriptions lost content and
│                          only the originals revealed it.
│
├── inbox/                 GITIGNORED except TEMPLATE.md — recipes as found,
│                          one dish per file, before they become data
│
├── private/               GITIGNORED — body.json (weight, body fat, age,
│                          steps) and MacroFactor exports. Anything describing
│                          a body rather than a plan. check_targets.py is the
│                          only reader; no build script may inline it.
│
├── backups/               generated, self-contained, committed
│
└── hub/
    ├── index.html         dashboard
    ├── app.css            the one palette — pages must not redefine tokens
    ├── app.js             the one person model (PW.get / PW.set / mountSwitcher)
    ├── manifest.json · sw.js · icons/
    └── skincare/ · hair/ · workout/ · kitchen/ · style/   all generated
```

## Person handling

`hub/app.js` owns it. A two-pill switcher on every page writes
`localStorage["hub.person"]` as `"P"` or `"E"`, and pages re-render on the
`pw:person` event. There is no first-run prompt — it defaults to Philipp and one
tap changes it.

The application is **not** built twice. One page per module; the person is a
parameter of the display, like location is in the workout module. Hair and
Kitchen are shared and say so rather than duplicating.

Note on storage: Safari's 7-day eviction of script-written data hits
`localStorage` and IndexedDB equally, so switching API does not help. Installed
home-screen web apps are exempt, which is how Pairwell is used. If logging is
ever added, IndexedDB plus an export button is the plan — the export is the
real safeguard.

## Two routine shapes

`routines.json` carries a `_model` field per person because they differ:

- **philipp** `weekly-phased` — one 5-step AM routine, and a fixed 6-step PM
  base where only step 03 rotates. The weekday schedule itself changes across
  three phases (adapalene 2×/week in weeks 1–4, 3× from week 5), so the page
  resolves the phase before it resolves the day. Phase is per-person state in
  `localStorage`, not a fact about the protocol.
- **eunice** `seasonal-weekly` — four seasons, each with its own AM routine and a
  different PM protocol for all seven days. The page resolves today's season
  first and shows only that.

Safety rules are data, with an `appliesTo` field so they surface on the day they
govern. A scoped rule shows only on its days; an unscoped critical rule shows
daily; advisory ones live in the disclosure.

## Style

Tokens in `hub/app.css`, **two themes**. Accents: `--skin` teal, `--hair`
violet, `--train` blue, `--food` orange, `--style` rose; `--philipp` blue,
`--eunice` violet.

The themes invert rather than merely darken: dark mode uses pale accents
carrying dark ink, light mode uses deep accents carrying near-white ink.
Because filled chips take their ink from `var(--bg)`, that flip needs no
per-theme special-casing in any page. Three states — `auto` (stamps nothing,
follows the OS), `light` and `dark` stamp `data-theme` on `<html>`. The toggle
sits beside the person switcher and cycles them.

Two traps this exposed, both worth remembering:

- **Never hardcode ink on a filled accent.** `rgba(11,18,32,.75)` looked right
  in dark mode and became dark-on-dark in light mode. Inherit and vary weight.
- **Transparency on a filled pill fails somewhere.** At `.75` the light/teal
  combination hits 3.60 and the dark/blue one 4.00. Full opacity passes all
  eight combinations.
- **The same applies to the shell, and worse.** The bottom bar was a frosted
  92% panel; what scrolls under it decides the composite, so the inactive
  labels measured 4.91 over the page ground and 4.19 over dark ink. A ratio
  that depends on scroll position is not a ratio. The bar is opaque now and
  there is no `color-mix` left in `hub/`.

**One thing at a time** (since 2027-01-01). Home shows
one filled *Now* card; everything else is a quiet row, and its ticks are read
from what the Skincare and Workout pages store. Before 12:00 the morning
routine leads, from 18:00 the evening does, and a missed morning drops out.
Kitchen asks for lunch, then dinner, then snacks, three dishes at a time.
Reference material sits behind *More*.

**Weekly workouts** have no day. A session with `weekly: true` is ticked off a
list that resets on Monday; `PW.week()` in `app.js` is the one place that knows
what counts as this week. Home offers the next one but never counts it as
undone. Finishing every set ticks it automatically. A `circuit` has
no runner at all: the machines count, so it is a station list and one tick.
Both people have a weekly list. `weekly: 2` is the same session twice, each
with its own tick; sessions without `weekly` sit under *Other sessions*.

**Skincare shows names, not instructions.** A step's `how` opens on a tap; only
tonight's active and the waiting step show theirs outright. Inline rules use
`short`, the full `rule` stays under *All rules*. A weekly device that is a step
today is logged by that step's tick and leaves the *Weekly check*.

**Sharing a plan** puts two dish ids in a link's fragment, which never reaches
a server. iOS opens links in Safari, whose storage is not the installed app's,
so Kitchen also takes the link pasted. Ticks and the freezer count stay local.

**Colour icons** live in `scripts/icons/` and are inlined by `icon_set.py`:
`food/` is github.com/iconi-to/free-food (MIT, the notice ships in the page),
`skin/` is drawn for Pairwell. A dish's icon comes from its heaviest protein or
from `_ICON_BY_RECIPE`; a skincare step's from `STEP_ICONS`, first match wins.
Their grounds are the `--tile-*` tokens, which never sit behind text.

Rules learned the hard way:

- **Type floor.** 13px for secondary, 15px+ for anything actionable. All five
  pages hold this. The single exception is the bottom-bar labels at 12px, where
  the 22px icon carries the meaning and the target is 58px.
- **The bar holds what is opened daily:** Today, Workout, Kitchen. Skincare, Hair
  and Style sit behind More (`more: true` in `TABS`, `hub/app.js`); Home still
  links Skincare and Hair when they are due. Decided 2027-01-01.
- **Contrast.** Everything clears WCAG AA (4.5:1) against its *composited*
  background. Note the trap: white on `--skin` / `--hair` / `--train` / `--food`
  fails (1.78–3.24) — those accents are built to carry dark text. Filled chips
  and active pills use `var(--bg)` as ink.
- **Three type roles**, all device-resident because web fonts are banned here:
  `--f-ui` for what you scan, `--f-read` for what you read, `--f-data` for what
  you check. Numbers get `font-variant-numeric: tabular-nums`.
- **44px minimum touch targets** (`var(--tap)`).
- **Real `<button>`s** with `aria-pressed` / `aria-selected`, never click-handling
  `<div>`s.
- **Escape everything** interpolated into `innerHTML` via `esc()`.
- Every page: `← Hub` link top left, the person switcher top right.

## Recipes — the division of labour

They find dishes; the repo decides the grams. A recipe is stored as **amounts
only**. `scripts/adapt_recipe.py` derives every macro from `foods.json`, then
scales exactly two things — the ingredients tagged `role: "protein"` and those
tagged `role: "fiber"` — to hit the target. Aromatics, sauce and vegetables are
the dish's character and are never touched.

It solves both targets **simultaneously**, not one after the other: legumes carry
protein and meat carries no fibre, so sequential adjustment overshoots. Two
equations, two unknowns. Then it rounds to weighable amounts and re-derives from
the rounded grams, so the report describes the food that will actually be cooked.

When rescaling cannot reach the target — usually because the dish has no
fibre source at all — the adapter does not stop at saying so. It proposes what
to **add**, in grams, from a curated shortlist in `kitchen.json` (`topUps`),
then **re-fits the whole dish around the addition**. That second step is the
point: 125 g of lentils brings 12 g of protein with its fibre, so the chicken
has to come down, and reporting the addition without re-solving would repeat
the sequential mistake `solve()` exists to avoid.

Two rules keep the shortlist honest:

- **It is curated, not derived.** `foods.json` knows psyllium husk is 2.5 kcal
  per gram of fibre and would propose it every time. `topUps` lists what
  belongs in food; cost only ranks what is already acceptable.

  There is now a **second, separate list** for the same ingredient the first one
  bans: `kitchen.json` → `dayFineTuning`. It is read only by
  `build_kitchen_page.py`, never by `adapt_recipe.py`, and the separation is the
  point. The two objections to psyllium in `topUps` — it wins every proposal on
  cost, and nobody wants it stirred into a braise — are objections to putting it
  in a *dish*. Neither survives contact with a glass of water at the end of a
  day that landed 4 g short. What does survive is dose and physiology, and that
  is what `maxG: 10` encodes: psyllium is almost purely viscous soluble fibre,
  barely fermented, and carries none of the resistant starch or beta-glucan that
  legumes bring. The daily targets treat fibre as a *marker* for eating plants,
  so powder can hit the number without doing what the number stands for. Ten
  grams closes a rounding error; it can never replace a dish, and the Kitchen
  page says so in as many words when the gap is bigger.
- **Every candidate has a `maxG`.** Without it the ranking proposed 478 g of
  spinach per serving — the exact failure `inbox/WHAT-TO-LOOK-FOR.md` warns
  about. When nothing fits under its cap, the script proposes a **pair**,
  bulk plus density, which is the shape the brief asks for anyway.

Proposals are printed, never applied. Adding an ingredient changes the dish,
and that is a cooking decision. A recipe may declare `cuisine` to filter the
shortlist; without one nothing is filtered and chickpeas may turn up in a Thai
curry.

## The plate: dish + blocks

**A plate is a dish serving plus base blocks, and the blocks are a dial, not a
property of the recipe.** Philipp's day is 1900 kcal and Eunice's 1580, so the
same dish carries a different number of blocks for each of them. Kitchen shows
both bowls in grams and lets each of them step their own count.

Three numbers keep this coherent, and they must stay in step:

- `mirrorMeals.lunch` / `.dinner` — the whole **plate**: 520 kcal, 40 g protein,
  14 g fibre, ≤14 g fat.
- `mirrorMeals.dish` — the **dish alone**, which is what `adapt_recipe.py`
  actually fits. It is the plate minus one standard block, so dish + 1 block
  lands exactly on the plate target. Derived, not invented: 401 kcal, 35.7 g
  protein, 12.4 g fibre, ≤12.9 g fat.
- `asianMacroBase.computed.perBlock` — one block, 85 g: 119.4 kcal, 4.3 g
  protein, 1.6 g fibre, 1.1 g fat.

**Not every dish is eaten on a block.** A mirror recipe declares `carb`:

- `carb: "block"` — protein and veg. Fitted to `mirrorMeals.dish`, so dish plus
  one block lands on the plate target. The dial applies.
- `carb: "own"` — the dish arrives with its own carb base: phở with rice
  noodles, the quinoa version with quinoa. It IS the whole plate, fitted to
  `mirrorMeals.lunch`, and no block goes beside it. Kitchen says so and hides
  the dial rather than offering carb on carb.

This is **not** derivable from `role: "carb"` in `foods.json`. Cornflour on the
chicken and a flour dredge are both `role: carb` and are coatings, not a base;
testing for the role alone mis-sorted both Crispy Sweet Chili variants.

Mirror recipes therefore carry `blocks: 0`: the stored macros describe the dish
on its own, and the page adds the blocks. Taking fewer than the baseline leaves
protein and fibre slightly short; taking more only adds.

**The bug this replaced is worth remembering.** `blocks` was documented as
per serving, and the shopping list read it that way (`blocks × servings`), but
`adapt_recipe.py` added the block to the *batch* and then divided by the
servings — and treated a block as 100 g when the batch yields 85 g ones. A
four-serving dish marked `blocks: 1` gave each plate a quarter of a block, so
every mirror meal understated itself by 84–96 kcal. One field, two readings,
inside one repository.

**Mirror dishes are 6 servings** — three days of that meal for two people,
which is the rhythm they actually meal-prep in.

**`fixed: true` on a mirror dish keeps the household's own grams.** The dishes
taken over from their notes on 2027-01-01 carry it, and two of them are cooked
as 4 servings. The adapter measures them and never rescales: fitting the peanut
dubu jorim cut the tofu from 800 g to 325 g and tripled the edamame. The price
is that they miss the plate target, mostly on fibre.

**Whole blocks, whole batches.** A block is a frozen 85 g puck out of a
100–120 ml mould; there is no half of one, so the dial steps by one and rounds
anything fractional it finds in storage. The same applies one level up: you
cook whole batches, so "0.1 batches" is the same mistake as half a block. The
Kitchen rounds up and says what the surplus is — *cook 1 batch, 10 blocks, 9
spare for next time* — because the surplus is the point.

`blockRules` still carries `0.5` and `1.5`. Those say what a dish type wants in
carb terms and `check_targets.py` searches those levels to prove the target is
reachable; on a plate they round to a whole puck. If half blocks are ever
wanted for real, freeze a second tray in smaller moulds.

**There is no verdict any more — the plate is fixed and the day is topped up by
hand.** From 2026-10-18 the Kitchen page does not rank dishes, judge pairs or
close the day. Until then it did: `dayFit()` walked target minus breakfast
minus both plates minus the best snack, sorted every lunch and dinner into
three tiers (closes, closes with a spoon, cannot close) and ranked the snacks
against what was left. It worked, and it was too much to read at a counter —
the household wanted the same portions every time, and to eat a little protein
powder or psyllium when a day came up short, rather than to be told which
dinner would close it.

What replaced it: lunch and dinner are plain lists, the same for both people.
A single card, *If the day lands short*, names the two fixes — whey (per 10 g)
and Flohsamenschalen (capped at `dayFineTuning`'s 10 g, in a glass of water),
both derived from `foods.json`. The cap stays because the reasoning behind it
did not change: psyllium closes a rounding error and cannot replace a dish.

What was deliberately **kept**: the per-person block dial and snack counts
(that is how 1900 and 1580 kcal share one plate), the "different lengths"
warning when two dishes do not last the same days, one line with the kcal and
protein left for snacks (a number, not a verdict), and everything on the data
side — `check_targets.py` and `adapt_recipe.py` still prove the targets are
reachable and fit a dish to them. Only the page stopped judging.

**Blocks are cooked ahead and frozen, in their own session.** So the shopping
question is not "what does this plan need" but "what does it need that is not
already in the freezer". Kitchen keeps a block count you step by hand, with a
*Cooked a batch (+10)* button, and when the freezer already covers the plan it
prints nothing to buy at all.

**The block's own ingredients are on the shopping list**, scaled from the batch
that makes ten of them. They are carried as the lines `kitchen.json` already
writes, deliberately *not* matched against `foods.json`: raw jasmine rice, raw
quinoa and dry red lentils are not in the food table, because the block
computes its macros as a batch. An attempt to match by name silently paired raw
quinoa with "Quinoa, gekocht" and dry lentils with "Rote Linsen, gekocht" —
roughly three times the calories per gram — and lost the rice entirely.

**No macro is ever typed for a dish.** This is the same rule the Asian Base Block
learned the hard way, and it is the reason a recipe cannot be added by pasting a
nutrition panel — the ingredients go in, the numbers come out.

```
inbox/*.md --[read_inbox.py]--> data/recipes.json --[adapt_recipe.py]--> grams + a fit report
                                      + data/foods.json
```

**`inbox/` is where recipes land before they are data**, and it is gitignored for
the same reason `sources/` is: a saved recipe page is someone else's copyrighted
text and this repo is public. The link and the amounts are what we keep. Only
`inbox/TEMPLATE.md` is committed.

`read_inbox.py` reads the whole folder at once and answers the two questions
only this repo can answer — is every ingredient known, and is every amount a
weight. Spoon measures are converted and **flagged as approximate**; unknown
ingredients and vague amounts block that file. A blocked recipe is never
written: a half-resolved recipe in the library is worse than none, because its
macros would be quietly wrong rather than obviously missing.

`check_targets.py` is the other half: it asks whether a target can be hit at all
before anyone cooks against it. Today it says no — see Known gaps.

## Privacy

Zero external requests. No analytics, no CDN, no web fonts. Demo videos are
plain links with `rel="noopener"`, never iframes — an embed would contact
YouTube for every exercise on the page.

**The site is public.** Nothing identifying belongs in `data/`: no addresses,
postcodes, workplaces, or route descriptions. Personal routines and targets are
fine; anything that could locate a person is not. This was cleaned up once
already — see the "Generalise locating detail" commit.

`data/style.json` is transcribed from `Personal/12_Notizen/01_Style/*.md`, a
folder outside this repo. One file in that folder, `Appearance.md`, names real
people and must never be transcribed into `style.json` or anywhere else in
this project — it was checked once and deliberately excluded.

**A leading `_` keeps a key in the repo and out of the page.**
`build_style_page.py` strips every `_`-prefixed key, at any depth, before it
inlines the JSON. This matters because the build *inlines* rather than
renders: anything in the file ships to a public site whether or not a
renderer ever reads it, so `_source`, `_revised`, `_gaps`, `_undertone` and
`size._note` were all being published inside a page that displayed none of
them. That is a small waste on its own; the reason it is a rule is that this
repo deliberately keeps notes-to-self beside the data — `style.json`
`_excluded` exists precisely to record something that must not become public
— and a build that ships whatever it is handed turns the next such note into
a publishing decision nobody made.

**Only `build_style_page.py` does this today, and the other four have the same
leak.** All five inline with a bare `json.dumps(data)`, and every data file
carries `_` keys that are never rendered — `_gaps` and `_source` in most of
them, and `profiles.json` alone ships nineteen distinct ones including
`_bodyNote` and `_deleted`. All of them were read through on 2026-09-05 and
none carries anything sensitive — they are design rationale, which is fine to
publish and pointless to publish. The check is the point: it is the only
thing standing between a note-to-self and the public site, and it has to be
redone whenever one of those files gains a note.

The filter was not simply copied across, for a reason that is easy to miss:
`build_routines_page.py` **renders** `products[k]._note` on the hair page, so
a blanket strip would silently blank a visible field. The rule is therefore
per-script and needs the same check each time — which `_` keys does this
page actually read? — rather than a shared helper applied on faith.

**Illustrations, not photographs.** The Style page draws each look as flat
SVG until a real illustration exists at `hub/style/img/<occasion-slug>.png`,
at which point the next build swaps it in — the same bargain Teaching Hub's
`image_fit.find_local_image` makes, and for the same reason: the prompt lives
in the data, the placeholder is useful on its own, and nothing has to be
wired up per image. The prompt is assembled at render time from
`looks.imageStyle` plus the look's `imagePrompt`, so the shared style and the
figure description cannot drift between the five.

The style is Teaching Hub's graphic-novel ink, with one deliberate change
recorded in `imageStyle.deviation`: colour is allowed. On a wardrobe page the
colour *is* the content, and a black-and-white plate would remove the thing
the reader came for.

This is also the answer to why there are no photographs. Runtime image
fetching is out because the whole page must work offline, and photographs of
*him* are out because `hub/` is published wholesale to `gh-pages` — a photo
of a person is the most identifying thing there is, and the rule above says
nothing identifying may be published. An illustration of a generic figure
carries none of that. `hub/style/img/README.md` says so at the place someone
would be about to drop a photo in.

`build_sw.py` stamps whatever is in that folder into the offline shell,
hash and all. Without that step an illustration only exists once the phone
has been online, which defeats the point.

`scripts/adopt_look_image.py` is the "Übernehmen" button, as a command: it
takes the newest image from `~/Downloads`, installs it under the right name,
runs both builds and steps `CACHE`. Teaching Hub can offer this as a button
because `engine/hub.py` is a local HTTP server with an `/api/image/adopt`
endpoint; Pairwell is static with no backend, and a page on GitHub Pages
cannot write into the repository. Adding a server to close that gap would
cost the property the whole app is built on, so the script is the answer
rather than a smaller version of the same idea.

Three places have to agree on a look's filename, so `scripts/style_slug.py`
holds the definition and both Python callers import it. The third is the
page's own inline JavaScript, which cannot import Python and is a deliberate
mirror — the module says so, and says why it is ASCII-only: `str.isalnum()`
keeps "ü" and `/[^a-z0-9]/` does not, so a German occasion name would have
been written to disk under a name the page then could not find.

## Deploying

`main` holds the project. The site is served from the **`gh-pages` branch**,
which contains the contents of `hub/` at its root.

```bash
python3 scripts/build_hub_page.py       # Today screen
python3 scripts/build_routines_page.py  # skincare + hair
python3 scripts/build_workout_page.py
python3 scripts/build_kitchen_page.py
python3 scripts/build_style_page.py
python3 scripts/build_sw.py             # re-stamps sw.js's own app.css/app.js hashes
# bump `const CACHE = "hub-vX"` in hub/sw.js, add any new page to SHELL
git add -A && git commit -m "..."
git push
git subtree push --prefix hub origin gh-pages
```

Pages load network-first: online, every page opened is the newest one; offline
or after 2.5 s of bad signal the cached copy answers. Assets stay cache-first,
their URLs carry a content hash. Bump the cache version anyway: it is what
refreshes the pages a phone has not opened since.

## Known gaps

- ~~The mirror-meal target cannot be cooked.~~ Fixed. The old spec — 425 kcal /
  40 g protein / 17 g fibre / 12–15 g fat on 1.5 Base blocks — was unreachable
  by ~11 kcal at the Atwater floor and by ~108 kcal in real food. It is now
  **520 kcal / 40 g protein / 14 g fibre / ≤14 g fat on 1 block**, and
  `check_targets.py` proves it twice: the arithmetic floor leaves room, and a
  search over `foods.json` builds **18260 real plates** that satisfy it, aroma
  base included. Run against the old numbers the same search returns zero, at
  1, 1.5 and 2 blocks — so the check would have caught it.

  What bound after that was **fat, not fibre**, and it has since been loosened:
  the band `8-12` became the ceiling `0-14` on 2026-08-30. The floor was doing
  nothing — a leaner dish just hands the snack its calories back — while the
  12 g ceiling put salmon, eggs, tempeh and tofu out of reach of a 40 g protein
  meal. The day paid for it out of slack it already had. Plates on one block
  went 4962 → 11992, and tofu is back at every block level.

  The meal then grew again, **470 → 520 kcal**, for a reason that has nothing
  to do with cooking: Eunice's breakfast-plus-snack envelope was 640 kcal
  asking for 25 g of protein — 40% of her day, 16% of it accounted for. Lunch
  and dinner are identical for both people, so growing the meal shrinks both
  envelopes at once; hers went to 540 and his to 450. Her protein went
  105 → 125 g (1.97 g/kg) with fat 52 → 45 and net carbs 160 → 151 paying for
  it, which also cleared the 18 kcal her own four targets used to overshoot by.

  **Protein per meal deliberately stayed at 40.** Raising it would have
  relieved his snack and emptied hers, which is backwards. And the ceiling on
  how far the meal may grow is **his** snack, not hers: it is 32% protein at a
  520 kcal meal and 37% at 550, which is a shake and quark with no alternative.

  `fatG` stays a **range string** so every reader that splits on `-` keeps
  working; a leading `0` is the signal to render it as `≤14` rather than as a
  band to hunt inside. Two places clamp the derived need at zero, because with
  no floor the Base blocks can carry more fat than the meal demands and a
  negative need would understate the feasibility floor: `check_targets.py`
  and `mealRemainder()` in `build_kitchen_page.py`.
- **Phở carries 15.8 g of dry rice noodles per serving.** A phở bowl is 80–120 g
  dry. The solver never catches it because `reisbandnudeln` is `role: carb` and
  only protein and fibre sources are scaled, so the figure has stood since
  transcription. It is why the dish lands at 425 kcal against a 520 plate.
  Undecided because it is a recipe question, not an arithmetic one: raising the
  noodles is the obvious fix, and it changes what the bowl is.
- **`cookedWeightG` is estimated, not weighed.** Weigh a batch, type it into the
  splitter, re-run `recompute_macros.py`. The custom food in MacroFactor may
  still hold the old 105 kcal/100 g — it should be 140.
- **Kitchen has one recipe, not a library.** The Base Block, the splitter, the
  day ledger and the adapter all work; the library holds a single real dish
  (Philipp's breakfast). Dishes come from them, never invented here.
- **The daily targets are over-specified too** — barely, now. Philipp's four
  targets imply 1901 kcal against 1900, Eunice's 1579 against 1580.
  `check_targets.py` reports both. Hers was 18 kcal out until the 2026-08-30
  protein change absorbed it; his 1 kcal is rounding and is left alone, because
  silencing it would mean editing a target to please a printout.
- **Philipp's breakfast is written down twice** — typed in `profiles.json`
  (410 kcal) and derived from `recipes.json` (380). The typed figures drive the
  day ledger. Generic tables versus an unknown original; the packets would settle
  it. `check_targets.py` prints the disagreement rather than picking a winner.
- ~~No MacroFactor import.~~ Built. `scripts/import_macrofactor.py` reads an
  .xlsx with the standard library alone and discovers the schema: sheet names
  from the workbook, headers from row 1, and date columns from the number
  formats in `styles.xml` rather than from what a header is called. Output goes
  to `private/`.
- **The repo is public, not only the site.** Stripping a field out of the built
  pages hides nothing if the JSON it came from is committed. Body composition
  now lives in `private/body.json`; `data/profiles.json` and `data/training.json`
  carry none, and `check_targets.py` reads the private file directly.
  **The history still does.** Bodyweight was in `data/training.json` from the
  first commit and body fat from `44468a7`, both pushed. Removing it from `main`
  does not remove it from the 27 commits behind `main`, and on GitHub a rewrite
  does not fully help: unreachable commits stay reachable by SHA until GitHub
  garbage-collects, which needs a support request. The complete fix is a fresh
  repository; the partial one is a rewrite plus that request. Undecided.
- **Locating detail is back in `routines.json`.** `9bf4883` generalised it once,
  but the skincare protocol names the city and one district, because the water
  hardness rules are genuinely about that water. It is committed and served.
  Generalising it costs real meaning, so it is a judgement call, not a cleanup.
- **Sessions still duplicate exercise objects** instead of referencing
  `exercises.json` by id.
- **Demo videos are verified live, not verified good** — nobody has watched them.
  `verify_videos.py` confirms each link resolves and that the title and channel
  still match what was recorded; it cannot confirm the video shows good form.
