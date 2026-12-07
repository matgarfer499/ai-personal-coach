# Conventions

A convention is a number or choice the coach needs where the evidence gives a range or no figure.
Every one is labelled where it lives: `# convention:` in code, "convention", "heuristic" or
"product policy" in a knowledge rule. This file lists them all so a reviewer can check each one.

## In the code (`coach/`, `scripts/`)

`tests/test_docs.py` fails if a constant behind a `# convention:` comment is missing here.

### Coaching numbers

| Constant | Value | Rule it builds on | Why this value |
|---|---|---|---|
| `energy.DESK_PAL` | desk band midpoint | nutrition.md "Activity multipliers (PAL)" | convention: the value the `active` no_training note gives for `pal_override`; exercise has stopped, so the desk band applies |
| `energy.pal` | band midpoint | nutrition.md "Activity multipliers (PAL)" | midpoint as the point estimate; with `no_training`, `desk_training` uses the `desk` band and `active` keeps its band with a note (text: `energy.calorie_target`, rule "Activity multipliers (PAL)") |
| `macros.PROTEIN_DEFICIT`, `PROTEIN_OLDER`, `PROTEIN_GLP1` | midpoints 2.0, 1.4, 1.4 g/kg | "Protein during fat loss" (its own labelled 1.8-2.2 default inside 1.6-2.2), "Older adults: protein targets", "GLP-1 users: protein, training and red flags" | midpoint of the band; `protein_min_g`/`protein_max_g` give the rule's full range, and a menu passes from its low end |
| `macros.REFERENCE_BMI` | 25 in a deficit, 30 (`energy.OBESITY_BMI`) otherwise | "Protein during fat loss" (fat-free mass or goal weight for clients with more body fat), "Daily protein target for people who lift" (the same for obesity) | the coach knows neither, so protein is based on the lower of body weight and the weight at that BMI for the client's height: a cap, never a switch, so no jump at any BMI; an overweight beginner in a deficit lands near the rule's 1.6-2.0 g/kg of body weight |
| `macros.FAT_FRACTION` | 25% of energy | "Minimum dietary fat" (default 20-35%) | lower half of the default range, leaving room for carbohydrate |
| `trend.MIN_POINTS`, `MIN_DAYS` | 7 weigh-ins over 14 days | "Read the scale with weekly averages", "Recalibrate TDEE from the weight trend" | the plan's threshold before any trend is shown |
| `trend.MAX_LOSS_KG_WEEK` | the trend window | nutrition.md "Upper limit on rate of loss: about 1.5 kg per week" (no window for acting given) | the fast-loss note fires on the trend's own window, 14 to 56 days |
| `trend.WINDOW_DAYS`, `MAX_WINDOW_DAYS` | 28, at most 56 days | "Read the scale with weekly averages" (2-4 weeks) | 4 weeks, stretched for clients who weigh weekly, never older than 8 weeks |
| `trend.ENERGY_DENSITY_KCAL_PER_KG` | 7700 | "Expected weight change: the 3500 kcal rule is wrong" (asks for less early on, no figure) | judgment call: the higher density is the cautious error both ways |
| `energy.RECALIBRATE_STEP_KCAL` | 200, cuts only | "Recalibrate TDEE from the weight trend" (steps of about 100-200 kcal) | judgment call: eating more is never stepped |
| `strength.EPLEY_DIVISOR` | Epley e1RM, RIR added to reps | none names a formula | a common, simple estimate; only compares a lift with itself |
| `strength` hard-set default | a set with no RIR or RPE counts as hard | "Target reps in reserve" | logs often omit effort |
| `strength.INCREMENT_UPPER`, `INCREMENT_LOWER`, `LOAD_STEP_KG` | 2.5% / 5%, 0.5 kg | "Double progression" (2-10%, smaller for upper body) | smallest practical jumps |
| `strength.BREAK_DAYS`, `SHORT_BREAK_DAYS`, `RESTART_LONG` | over 7 days off; after 14 days restart at 85% | "Short breaks cost little" (about 90% under 2 weeks, 10-20% below after) | 85% is the midpoint of 10-20% below |
| `profile.EXPERIENCE` | novice: under 12 months of consistent training (about 2+ sessions a week); intermediate: 12 months or more, still progressing; advanced: 12 months or more, progress plateaued | "Novice strength gains and plateau" (fast gains in year one, slowing after 6-12 months), "Trained lifters: 12-20 weekly sets" (at least 1 year of training, plateaued) | no rule defines the levels; 12 months is the threshold both rules' populations share. Only novice and advanced load a rule of their own in /plan |
| `zones.TALK_TEST["very_light"]`, `["light"]`, `["near_maximal"]` | "can talk and sing with ease", "can talk and sing", "cannot speak" | "0-10 effort scale and talk-test anchors" (moderate and vigorous only) | completes the scale for the five "ACSM intensity bands" |
| `zones.ACSM_BANDS` open ends | very light from 0% HRR (resting HR) or 0% HRmax and Borg 6; near-maximal to 100% and Borg 20 | "ACSM intensity bands" (gives very light as below and near-maximal as at or above a cut-off) | the scales' own ends; near-maximal starts at 85% HRR because of the rule's labelled 84% vigorous cap |
| `runs.week` time per zone | each run's minutes count in the zone of its RPE when logged, else of its average HR; runs where the two disagree are listed (`hr_rpe_disagree`) | "ACSM intensity bands" (RPE bands) | an average HR misfiles easy runs for people whose resting HR is low; RPE is what the run felt like. Intervals inside a run are not split out |
| `runs.TAPER_REFERENCE_WEEKS` | the taper cuts from the mean weekly km of the 4 weeks before it (only weeks since the first logged run; a partial oldest week counts from 4 of its 7 days) | "Taper before a goal race" gives the cut, not the reference (D269) | one week alone moves with the race date and can be a spike week |
| `zones` printed bpm edges | each zone runs up to one bpm below the next zone's floor | "ACSM intensity bands" (floors 30, 40, 60, 85% HRR; 57, 64, 77, 96% HRmax) | whole-bpm bands with no gap: rounding each percentage alone left 1-2 bpm in no zone |
| `zones.PREGNANCY_RPE` light and vigorous | 9-12, 15-17 | "Gauge intensity by talk test and RPE" (moderate 13-14 from its source) | fills the bands around the source's moderate |
| `cli.PROGRESS_LOOKBACK_DAYS` | 28 | none | `strength progress` covers lifts trained in the last 4 weeks |
| `cli.MENU_KCAL_MARGIN` | a /menu day passes from the target up to 5% over, never under | none | close enough to plan meals without arithmetic by the model |
| `mealplan.NO_REPEAT_DAYS` | 7 | none | decided with the user (2026-10-25): a dish does not come back within 7 consecutive days, so a plan of any length stays varied without needing 100+ distinct dishes |
| `mealplan.BASE_REPEAT_DAYS` | 3 | none | a dish's `base` (main protein, then carb base, e.g. `[pollo, arroz]`) is not served again by another dish soon after: flagged when the two dishes' dates differ by 3 days or fewer (day 26 and day 29 are flagged, 26 and 30 pass); one plain word each, compared as a set of words, singular or plural alike; a batch counts once, and dishes without `base` (breakfasts, snacks) are not checked. Enough variety for the client, and batch cooking still fits |
| `servings: N` on a dish (draft) | a dish marked `servings: N` may appear up to N times without the 7-day rule; items are for one serving; the shopping list buys it once at N servings; the N+1th appearance, or an unmarked repeat, is a repeat again; a second batch of the same dish starts at least 7 days after the last serving of the first | "Meal planning" (batch-cook and freeze) | cooking once for several days and repeating a simple breakfast are on purpose, not accidents; grouping by N keeps accidental repeats rejected and never lets a batch hide a day's targets (each appearance is still checked) |
| `tastes.matches` | a taste or pantry phrase matches a food when every word of the phrase is a whole word of its name (either language), plural or singular, case and accents ignored | none | "tomate" flags "tomate, crudo" and "salsa de tomate", "tomate crudo" only the first; no synonyms or categories ("lactosa" does not match "leche"), so a miss is never proof of safety |
| `tastes.RAW_WORDS`, `FILLER_WORDS` | crudo, fresco, raw, fresh say a food is raw or fresh; de, la, con and similar words are ignored | none | the table's plain names ("tomate") are the raw food, so a dislike of "tomate crudo" still reaches them but never "salsa de tomate" (a name with other content words is a different food) |
| `mealplan.BLOCKING_KINDS` | an allergy or intolerance named in tastes blocks `mealplan save` when a dish, item or seasoning matches; a dislike, an untried food or a never_again dish only warns | none | the client named the first two as foods to avoid; a dislike is a preference the client may overrule. Name matching knows no synonyms, so a miss never proves a dish is safe (the skill still says to check labels) |
| `mealplan.FREE_MEALS_PER_DAY`, `Day.share` | one free meal a day; with it, the planned meals must each reach an equal share (planned meals / all meals) of the kcal, protein, fat-minimum and fibre targets, and kcal may not pass the full target | "Refeeds and cheat meals" (a planned higher-calorie meal for psychological relief is fitted into the energy budget; never prescribed for metabolic reasons) | a free meal's food is unknown, so the plan must stand without it: the day cannot be mostly free and an under-target day is never hidden behind a budget. `coach mealplan` reports what the free meal has left to reach the targets (`free_meal.budget`) and refuses a free meal after a positive eating-disorder screen |
| `profile.research_reminder_months` | 6 | none (chosen when the coach was designed) | how often `/plan` and `/review` suggest `/research stale` |
| `tastes.COOKING_SKILLS`, `BUDGETS` | three levels each | none | enough for /menu to pick recipe difficulty and ingredients |
| `safety` injury pause (`_injuries`) | an active injury's listed lifts never progress; unassessed they get no load, assessed at most the last load (or the lower restart load after a break) | recovery-habits.md "Some pain during exercise is acceptable in chronic, assessed pain" (assessed pain is managed by load; acute or worsening pain is referred) | no rule says how fast to load an injured lift; whoever manages the injury decides, so `strength progress` says `paused` instead of progressing or calling it a stall |
| `strength.progression(stall_after=...)` | sessions on or before an injury's `cleared_on` never count towards a stall (also those before its `since`: the cautious direction) | "When progress stalls" | loads held on purpose are not a plateau |
| `safety.NO_TRAINING_NO_DEFICIT` | no deficit or surplus while `no_training` holds for cardiac symptoms or a very high BP (not the ACSM clearance cell, docs/safety.md says why); calories at maintenance | recovery-habits.md "Cardiac warning symptoms: stop and refer", "Resting BP thresholds to defer or refer" (training only) | no rule covers dieting while symptoms or a very high BP await a clinician; maintenance is the cautious direction until a clinician clears training |
| `safety.PRIORITY` | `reasons` sorted: training stops (cardiac, BP 180+, the ACSM clearance cell), out-of-scope and eating-disorder blocks, medical hand-offs, referrals, intensity caps; `instruction` is the first | none | one thing to do above all else; a stop outranks everything because training on cardiac symptoms or a very high BP is the immediate risk, and with the ACSM clearance cell nothing else in the plan applies until a clinician clears exercise |
| `safety.SYMPTOM_WORDS` | Spanish and English words for each cardiac symptom token, accents ignored, whole words | recovery-habits.md "Cardiac warning symptoms: stop and refer" (the symptom list) | a hit in check-in notes is only reported (`possible_red_flags`) so the skill asks; it never sets a flag, so a miss or a false hit cannot change the plan by itself |
| `safety.NEGATIONS`, `NEGATION_FILLERS`, `NEGATION_WINDOW`, `EMERGENCY_HINTS` | a symptom phrase in notes is skipped when sin, no, ni, nada, nunca, not, without, never or nor is among the 3 words before it in the same clause with only filler words between (me, he, ha, has, tenido, notado, sentido, any, had, felt) (a clause ends at , ; . ! ? pero but); a possible chest-pain hit prints the emergency line at once | recovery-habits.md "Cardiac warning symptoms: stop and refer" (symptom list and first-aid sentence) | "sin mareos hoy" is not a symptom, while "no sé si es mareo" and "no aguanto el dolor de pecho" are still asked about; the first-aid sentence is shown before the client confirms because showing it costs nothing |
| `text.SAY_DECIMALS` | numbers in the CLI's own sentences: up to 2 decimals, trailing zeros dropped, a decimal comma for language es (JSON fields and plan.md header lines keep the point) | none | the same precision as `cli.OUTPUT_DECIMALS`, written the way a Spanish reader writes numbers |
| `plancheck.NUTRITION_TOLERANCE`, `ROUNDING_G` | `plan check`: the Nutrition section's kcal and carbohydrate within about 20% of `coach macros`; protein inside `protein_min_g`-`protein_max_g`, fat and fibre at or above their minimums, each with 0.5 g for whole-gram rounding | nutrition.md "EU label rules and tolerances" (the 20% figure, borrowed) and the macros rules | a plan that rounds or states a range passes; 300 g of protein or 5 g of fibre does not |
| `plancheck.LOAD_PLAUSIBLE_KG` | `plan check` questions a planned load above 300 kg when the lift has no logged history; with history, a load above the logged e1RM is a problem | none (a typo check, like `checkins.RANGES`) | catches "500 kg" typos without a strength norm the knowledge base does not have |
| `plancheck.SPRINT_WORDS`, `VIGOROUS_WORDS`, `PROHIBITIONS` | `plan check` flags SIT, REHIT, sprints, all-out, Wingate (with `no_all_out_sprints`) and also HIIT, Tabata, 1RM tests, max attempts (with `review_before_vigorous` or `cap_moderate`) in the Training week and Cardio sections, unless a negation (no, sin, ni, avoid, evitar...) comes earlier in the sentence ("no more than 4 sprints" is a limit, not a negation) | recovery-habits.md "PAR-Q+ specific thresholds"; plan/SKILL.md Safety | a plan cannot prescribe what `coach safety` rules out; "no HIIT, sprints or 1RM tests" is a prohibition |
| `plancheck.RUN_WORDS` | a training-week part whose name has run, running, correr, carrera, trotar, rodaje, tirada, trote or jog is a run: never a lift to find in plan-week.yaml or to check for load | none | runs are checked against `runs plan`, lifts against plan-week.yaml |
| `plancheck._PARTS`, `_BEFORE` | `plan check` reads a Nutrition line in parts split at `;` or a comma that is not decimal or thousands; a nutrient's number is the one just before its leftmost word (only g and de/of between; not when the word is a label `calories:` or a per-kg unit `g de proteína por kg`), else the first after it in the same part, else the first with its unit (g, kcal) in the next part when that names no nutrient | none (a parsing rule) | "1648 kcal, proteína 131,22 g", "141 g protein" and "protein: 1.6 g/kg, about 120 g" are read; "3 meals with protein", "week 2 calories: 1850" (the 2) and "1.6 g/kg, 4 meals" (the 4) give no protein or kcal figure |
| `plancheck.prescribes_training` | after a training stop, `plan check` and `plan export` call plan.md stale only when it lists sessions of lifts or its Training week or Cardio sections have a bullet with any number but a date (sets, load, km, minutes, hours); a plan written after the stop with none passes, and the old plan-week.yaml is not compared while the stop lasts | none | the /plan loop can finish for a client on a stop; an older plan with training is still flagged, and an unread format errs on stale |
| `cli._run_problems` | `plan check` compares each planned run's km (one figure per bullet) with `long_run_cap_km` and the week's total with `weekly_km_max` from `runs plan`, 0.05 km slack, only when runs are logged | cardio-health.md "Running load progression: cap single-run spikes, not just weekly totals" | the plan's runs obey the same caps the CLI prints |
| `cli.DRY_FOR_COOKED_RATIO`, `COOKED_WORDS` | `products add --replaces` refuses a cooked or boiled food when the product has 1.5 times or more its kcal per 100 g (a dry form), pointing to the dry food when `mealplan.COOKED_YIELDS` has one; a really cooked product (a jar, a pouch) can replace the cooked food and is bought as is | nutrition.md "Dry or raw to cooked weight for grains, pasta, legumes and vegetables: Bognar yield factors" (grains, pasta and legumes are 2.10-3.19 times their dry weight once cooked) | a dry product never stands in for a cooked food gram for gram, while a fattier cooked product (ham) is not mistaken for a dry one |
| `runs.longest_within_cap` | under a hold (safety or a running injury managed by a professional) the next long run is capped at the longest run of the last 30 days, a spike run counting at its own cap (the longest run before it times 1.10) | cardio-health.md "Running load progression: cap single-run spikes, not just weekly totals" | the cap after an injury never returns to the spike run that preceded it; restart volume has no rule (D278) |
| `safety.SYMPTOM_SYNONYMS` | other words for a symptom token (`chest_tightness`, `short_of_breath`, ...; plain "fatigue" is not one: only unusual fatigue is the rule's symptom) accepted by `checkin add --symptoms`, case and accents ignored | recovery-habits.md "Cardiac warning symptoms: stop and refer" (the symptom list) | the client's words reach the right token instead of an error; every synonym maps to a token from the rule's list, so it never adds a symptom |
| `safety.INJURY_WORDS` | swollen-joint words (swollen, hinchada, inflamada, ...) in check-in notes, outside the cardiac ankle-swelling phrases | recovery-habits.md "Knee injury: signs of ligament or meniscus damage" (swelling after a knee injury: stop loading, get it assessed) | reported as `possible_injury` so the skill asks about an injury; never a flag and never a cardiac token |
| `safety.RUN_NAMES` | running, run, correr, carrera, trotar under an injury's `exercises` pause running (`runs add` and `runs week` report `paused`, unassessed: no next-run cap and `runs taper` refuses; managed: the cap holds at the longest run) | recovery-habits.md "Some pain during exercise is acceptable in chronic, assessed pain" (as for lifts) | an injury can stop running the same way it pauses a lift |
| `cli.BP_DRUG_ENDINGS` | generic names ending -pril, -sartan or -dipine suggest the `bp_medication` token (`suggested_tokens` in `profile set`) | cardio-health.md "Blood pressure medicines and exercise" (ACE inhibitors, ARBs, calcium channel blockers) | the three classes the rule names share these stems; a hit only suggests the token, the client confirms |
| `strength.EQUIPMENT_WORDS` | barbell, dumbbell, cable, machine, smith, kettlebell, band, goblet, one-arm (and the Spanish barra, mancuernas, polea, máquina, multipower, en copa, a una mano..., with any "con" or "en" before them) are ignored when matching an exercise name, on both the logged name and the map | strength-hypertrophy.md "Default counting rule: direct 1, indirect 0.5" (credits follow the movement) | a lift's credits do not depend on the tool, so "Dumbbell bench press" counts as bench press; an entry that names the tool itself still wins. The client's own names live in `data/muscle_aliases.yaml` (`coach strength alias add`) |
| `cli.LABEL_REFUSE_GAP` | a typed label kcal more than 50% (and more than 20 kcal) away from its 4/4/9 value is refused unless `--confirm-kcal`; 10-50% is a warning | nutrition.md "EU label rules and tolerances" (about 20% tolerance) | a gap that size is a typo, a per-serving column or kJ, not a label tolerance; the client confirms after reading the label again |
| `safety.VIGOROUS_REVIEW_AGE` | 45, read as aged 45 or more | recovery-habits.md "PAR-Q+ specific thresholds" ("over 45") | the cautious reading of the cut-off |
| `safety` unanswered `regular_exercise` (`_acsm`) | with a known disease, treated like not exercising regularly | recovery-habits.md "ACSM 2015 screening algorithm" | no exercise on an unknown activity level until a clinician clears it, the cautious cell |
| `safety` unanswered PAR-Q+ | treated like a YES for vigorous work and sprints | "PAR-Q+ specific thresholds" (sprints need every answer NO), cardio-health.md "Choosing HIIT vs MICT vs SIT" (unscreened: moderate first) | no vigorous work on an unknown screen |
| `foods.PER_UNITS` | a product is per 100 g or per 100 ml; its menu items are in that unit only | none | grams and millilitres are never mixed, and only a per 100 g liquid with a `g_per_ml` is converted (see `build_food_table.UNIT_ML`); `coach products add` refuses `--per` that disagrees with the pack unit Open Food Facts reports unless `--confirm-per` says the label was read |
| `foods.STARCHY_ROOTS` | potato, cassava, yam, taro (whole words of the English name) are not counted in the day's vegetables and fruit | nutrition.md "Dietary fibre" (at least 400 g/day of vegetables and fruit) | the source record for the 400 g figure does not say which foods count; the table counts the SR Legacy categories "Vegetables and Vegetable Products" and "Fruits and Fruit Juices" and leaves out starchy roots, which are eaten as the meal's carbohydrate base. Products have no category and count 0, so the total covers the food tables only |
| `mealplan.shopping` amounts | each line's g or ml rounded to 1 decimal | none | display precision only: converting grams and ml with a density leaves float noise (549.9999 ml); units and packs are counted from the unrounded total |
| `importers.base.IMPERIAL_DECIMALS` | 2 | none | pounds and miles converted to kg and km keep 2 decimals (0.01 kg, 10 m), finer than any plate or GPS reading; exports in pounds still match within `SAME_LOAD_KG` |
| `mealplan.shopping` packs (`_packs`) | the amount over the product's `pack_size`, rounded up to whole packs (after 2 decimals, as for units) | none | one buys whole packs; the g or ml stay on the line, so the client sees what is left over |
| `mealplan.shopping` units (`_units`) | grams over the source's `unit_g`, rounded up to whole units (after 2 decimals, so 600 g of 50 g eggs is 12) | none | one buys whole eggs or apples; the count is labelled approximate and the grams stay the amount to buy |
| draft `minutes:` | a dish's hands-on minutes; `mealplan check` warns (never blocks) when it passes tastes `cooking_minutes` | none | the client's typical time per meal is a preference: a longer dish is allowed with a word to the client |
| `build_food_table.UNIT_ML` | cup 236.588 ml, fl oz 29.5735 ml, tbsp 14.7868 ml | none | the exact US customary volume definitions; `g_per_ml` is SR Legacy's portion gram weight divided by one of them, so no density is typed by hand |
| `build_food_table.FIBRE_ZERO_NOTE` | a row marked `fibre_zero: animal` with no source fibre value gets 0 g | none | dietary fibre is plant carbohydrate, so unprocessed meat, fish, shellfish and eggs carry none; a judgement call (prawns), drop it by removing the marks in the ids files |
| `export.QR_CM`, `export.PRIMARY`, `export.INK`, `export.MUTED`, `export.RULE`, `export.PAPER`, `export.MEAL_COLOURS` | A4, 1.8 cm QR codes, a deep green for titles, dark text, grey notes and rules, an off-white paper fill, one colour per meal | none | the PDF printout: each recipe's source link as a QR that scans from paper or a phone screen, and colours that tell the meals apart; `coach mealplan export` needs the optional `pdf` extra |
| `export.VIDEO_SEARCH` | a YouTube search for the exercise name plus "técnica" (en: "technique") | none | `coach plan export` prints a video search link and QR code per exercise instead of pictures or a chosen video: nothing is copied (licensing) and a search survives a deleted video. The PDF aims at one page (three exercises a row); a long plan runs over |
| `export._WORD`, `export.BARE_LIFT`, `export.LIFT_PART` | a lift in plan.md's training week is up to 6 words ("(Barbell)" counts as one), then its load, sets or reps | none | `coach plan export` finds the exercises for their video links; `plan check` lists any session part it cannot read, so a longer name is flagged instead of dropped |
| `recipes.SLUG_MAX` | 80 characters | none | recipe file names stay readable and far below any file system limit |
| `tastes.RATINGS` | loved, liked, disliked, never_again | none | /menu favours loved and liked dishes, offers disliked ones rarely, never_again ones never |

### Tooling and input checks (not coaching)

| Constant | Value | Purpose |
|---|---|---|
| `cli.OUTPUT_DECIMALS` | 2 | numbers a skill quotes verbatim |
| `doctor.PYTHON_MIN` | 3.12 | `coach doctor` flags an older Python; the same floor as `requires-python` in `pyproject.toml` |
| `tastes.POSTAL_CODE` | 3 to 10 letters, digits, spaces or hyphens | rejects typos; fits any country's format |
| `checkins.JUMP_KG_PER_DAY`, `JUMP_MAX_DAYS` | 1 kg per day from the nearest other weigh-in, at most 7 kg however long the gap | `checkin add` stores the weight but warns so the client can fix a typo (99 for 72); normal within-week swings are near 0.35% of body weight (nutrition.md "Read the scale with weekly averages") |
| `store.SAME_LOAD_KG` | 0.1 kg | a re-imported set whose load differs by more is a `conflict` (an edit or another unit); pounds converted back to kilograms land within it |
| `cli.NONE_WORDS` | none, no, nothing, ninguno, ninguna, nada | a medications or conditions answer of exactly one of these words is stored as an empty list, not as a medication called "none" |
| `check_knowledge.TRACED_FROM` | 10 | `--claims` traces decimals and numbers of 10 or more; small counts such as "2 sessions" are too common to trace |
| `cli.LABEL_KEY_HASH_CHARS` | 8 hex digits | suffix of a `--label` product's key when the name's slug is lossy; 32 bits are plenty for one client's few products |
| `cli.KCAL_THOUSANDS` | `--kcal` shaped 1 or 2 digits, one separator, 3 digits (1.674, 12.500) | below 900 kcal per 100 g, so that shape is kJ or a thousands grouping; a leading 0 (0,125) stays a decimal |
| `off.BARCODE` | 8 to 14 digits (EAN-8 to GTIN-14) | rejects typos before asking Open Food Facts |
| `off.OFF_TIMEOUT_S` | 20 s | how long `coach products` waits for Open Food Facts |
| `off.SEARCH_LIMIT` | 10 hits | enough to spot a product without paging (OFF allows 10 searches a minute) |
| `checkins.RANGES` | weight 25-400 kg, waist 40-250 cm, intake 0-15,000 kcal, sleep 0-24 h | rejects typos and impossible values |
| `profile.HR_REST_RANGE`, `HR_MAX_RANGE` (also `zones.`) | 30-120, 100-230 bpm | rejects typos in `coach zones` flags and the profile's `hr_rest`, `hr_max` |
| `runs.RANGES`, `RUN_HR_RANGE`, `RPE_RANGE` | 0.1-250 km, 1-2400 min; average and peak HR 30-230 bpm, average not above peak; RPE on the Borg 6-20 scale of `coach zones` | rejects typos in `coach runs add` and run imports |
| `runs.KEY_DECIMALS` | the same date, km to 2 decimals and minutes to 1 decimal is the same run | a re-import, or a run added by hand and imported later, counts once |
| `foods.ENERGY_TOLERANCE` | 10% of the 4/4/9 (+2 fibre) energy | flags a food row whose stated kcal disagrees, unless it carries a `kcal_exception` |
| `knowledge.HEADER_LINES` | 5 | where the "Evidence checked on" date may sit |
| `check_knowledge.LONG_TITLE_RUN`, `MIN_TITLE_RUN` | 80, 20 characters | how much of a PubMed title a citation must reproduce |
| `check_knowledge.MAX_SUPPORTS_CHARS` | 500 characters | longest `Supports:` line in `sources.md`, matching the research skill's step 4 (only the sentences that carry the claim's numbers) |
| `research.SLUG_MAX` | 40 | research branch names stay readable |
| `profile.EMERGENCY_NUMBER` | 2 to 6 digits | rejects typos in a client's emergency number (112, 911, 000) |
| `supermarkets.web.TIMEOUT_S`, `MAX_BYTES` | 20 s; 20,000,000 bytes before or after gunzip | how long the catalogue sync waits for one answer; a bigger answer is refused, never truncated (the largest seen on 2026-12-07 was Mercadona's sitemap, about 1 MB) |
| `supermarkets.web.RETRY_WAITS_S` | 30 s, then 60 s | waits before retrying a busy (HTTP 503) answer; then the sync stops and the previous cache stays |
| `supermarkets.offstore.PAGE_SIZE`, `SEARCH_INTERVAL_S`, `READ_INTERVAL_S` | 100 products a page; 7 s between searches, 4.5 s between product reads | Open Food Facts' page limit and its 10 searches and 15 reads a minute per IP, with a margin |
| `supermarkets.offstore.MAX_HITS` | 10,000 hits | Search-a-licious pages through at most this many hits (Elasticsearch's window); a store tag with more is cut there |
| `supermarkets.lidl.PRODUCT` | in-store product pages have 8-digit ids | the 9-digit ids starting 100 are the online shop's non-food range (3 of 3 sampled on 2026-12-07), which a receipt never holds |
| `supermarkets.lidl.PAGE_MAX_BYTES`, `MAX_PAGES` | 2,000,000 bytes a page; 5000 pages a sync | a product page was about 0.4 MB and the in-store range 916 pages on 2026-12-07; a hostile or broken site cannot stall the sync |
| `supermarkets.MAX_TEXT` | 500 characters | the longest text field kept from a source or saved; longer text is cut so a hostile entry cannot make the cache unreadable |
| `supermarkets.lidl.PAGE_INTERVAL_S` | 1.5 s | one product page at a time, like a person browsing |
| `supermarkets.lidl.FOOD_CATEGORIES` | `Food` | the data layer's `categoryPrimary` for food and drink; other values seen were non-food |
| `supermarkets.match.MATCH_MIN`, `AMBIGUOUS_MARGIN` | 0.6; 0.05 | a product is a candidate from a score of 0.6 (of 1); two different products closer than 0.05 make a receipt line ambiguous, so /menu asks |
| `supermarkets.match.EXACT`, `PREFIX`, `SHORT_PREFIX`, `ABBREVIATION`, `FULL_WORD_LETTERS` | 1, 0.85, 0.6, 0.7; words of 3+ letters count in full, 2 letters two thirds, 1 a third | a receipt word equal to a product word (singular or plural), its prefix ("DESN"), a 1-2 letter prefix ("Q"), or an abbreviation keeping the first letter and the order ("PCHG"); a single letter is weak evidence |
| `supermarkets.match.EXTRA_PENALTY`, `EXTRA_MAX`, `BONUS` | 0.06 per unmatched product word, at most 5; 0.05 | the plainest product wins ("ARROZ REDONDO" is the plain rice, not the parboiled one): one extra word costs more than `AMBIGUOUS_MARGIN`; a number on both sides, or the line's first word matching the product's first, adds 0.05 |
| `supermarkets.match.STOPWORDS`, `PACK_WORDS` | articles and prepositions; pack, format and unit words (pack, brick, botella, bandeja, pieza, racimo, g, kg, mg, ml, l...) | ignored when matching or when deciding that two rows are one product (a sitemap row and its Open Food Facts row) |
| `supermarkets.NON_FOOD_WORDS` | detergente, suavizante, champú, gel, papel, pañales, toallitas and other cleaning, hygiene and household nouns | a row the chain gives no category for (Mercadona's own list) is marked non-food when its name starts with one; the receipt matcher then skips such lines instead of asking |
| `supermarkets.match.RECEIPT_WORDS` | total, iva, tarjeta, efectivo, cambio, bolsa and similar | a receipt line starting with one is `non_food`, never asked about, unless a product's name (food or unknown) holds that word and the line has more words ("BASE PIZZA"; not "BASE 21%" or "DESCUENTO LECHE") |
| `supermarkets.match.CANDIDATES`, `SEARCH_LIMIT` | 3 per receipt line; 10 search hits | enough to pick from without paging |

### In the skills (`.claude/skills/`)

- /plan: "near-maximal lifts" under `cap_moderate` or `review_before_vigorous` are 1RM tests
  (recovery-habits.md "PAR-Q+ specific thresholds") plus, as the cautious side of a missing
  cut-off (research dropped it, D272), any max attempt and any heavy single, double or triple. A 4-6
  range at the rules' RIR is not near-maximal; a 3-6 range is written as 4-6 under these flags.
- /setup: `desk_training` means about 1 h of training on 4 or more days ("most days" read as 4+);
  conventions: a self-reported range such as "3-4" takes the lower number, and 4 days in most
  weeks is `desk_training` (3-4 days is `desk`). If unsure which, `desk`, per nutrition.md
  "Self-reported activity is noisy".
- /checkin: one row per day; weight is that morning's, intake the previous day's, sleep the
  night before; the weekly cycle and BP questions are asked when no note of the last 7 days
  records them.
- /plan: plyometric jumps count as vigorous work for `review_before_vigorous` (the rule
  "PAR-Q+ specific thresholds" names HIIT, 1RM tests and all-out sprints; jumps are maximal-effort
  work by the same caution). Jump rope is vigorous by its own rule.
- /plan, /review: after missed sessions the rotation (A, B, A, B) continues where the client left
  off; sessions are never doubled up or added to catch up. "How long habits take" says one missed
  session does not undo progress and to get back on track at the next opportunity, but no rule
  gives the order of sessions, so the order is a convention. Loads after a break come from
  `coach strength progress` ("Short breaks cost little").
- /plan: with no workout log, 2-3 working sets per exercise; with a log, each muscle stays near
  its last logged week; when two rules give different RIR, the more conservative wins.
- /menu: dried herbs, spices, salt, pepper, vinegar and lemon juice count as free seasoning; any
  other seasoning with energy (oil, butter, sauces, honey, cheese) is an item with grams. The
  horizon is asked in days because `data/plan.md` records no block end.
- /plan and /menu: `data/plan.md` may carry a line `training_schedule: mon 18:30; wed 18:30; sat`
  (English day tokens, optional 24 h start times); /menu reads it to place the meals around
  sessions per "Protein timing and the \"anabolic window\"" and "Carbohydrate around long or
  fasted sessions". The line format is a convention; the rules give no clock times, so the
  skill only places a protein meal within a few hours of a session and a carbohydrate snack
  before fasted or long (over about 45 min) sessions. `fri|sat 10:00` means one session on
  either day: /menu treats both as possible training days and asks which one only when the
  meals would differ.
- /menu: a meal marked `tupper: true` is eaten away from home (cold or reheatable, no
  last-minute cooking); the CLI only records it.
- /review: a calorie change is proposed only when the weight-change rate is outside the goal's
  range (undefined for maintenance and recomposition, which have no rate rule).

## In the knowledge files

These rules label part of their content as a convention, heuristic or product policy (the label
is in the rule text). Grades describe the evidence, not the labelled part.

- **cardio-health.md:** ACSM intensity bands (vigorous HRR capped at 84%); Running load
  progression: cap single-run spikes, not just weekly totals (the 10% weekly rule); Exercise for bone:
  resistance plus impact; Energy compensation: burned calories under-deliver; Wearable calorie
  estimates are unreliable.
- **nutrition.md:** Activity multipliers (PAL); Recalibrate TDEE from the weight trend (100-200
  kcal steps); Deficit size for weight loss (overweight and obesity); Daily protein target for
  people who lift (goal-weight protein with obesity); Eyeballing portions versus weighing;
  Under-18s; GLP-1 users: protein, training and red flags.
- **recovery-habits.md:** Possible sleep apnoea: suggest a doctor; Deloads are optional and
  reactive; Short breaks do not erase progress; Simple readiness monitoring; Brief warm-up before
  every session; Pain-monitoring traffic light for tendon problems; How long habits take; Fever
  and systemic illness: do not train; Train it: aerobic and resistance work both lower BP;
  Breathing and load: avoid Valsalva in at-risk clients; Coach scope vs medical nutrition
  therapy; Screening: brief questions as a prompt, not a diagnosis; Warning signs that warrant
  referral; Adolescents: no deficits; Missed periods and low energy availability; How to raise a
  concern; Diastasis is not a marker of pelvic-floor dysfunction.
- **strength-hypertrophy.md:** Effort limits for older adults and cardiovascular risk (RIR to
  Borg mapping, age cut-off, 8-week step); Exercise variation; Double progression; When progress
  stalls; Deloads (30-50% volume cut); Short breaks cost little; Returning lifters and "muscle
  memory"; Starting load and ramp-up (ICFSR); Do not keep older clients on light weights forever;
  How to prescribe power training; Frail older adults.

The 2026-10-24 dropped-claims research run (`docs/research-log/2026-10-24-dropped-claims.md`)
added one, in
recovery-habits.md: "Foam rolling before training: optional" (keep it brief).

To regenerate the knowledge list, search the rule files for "convention", "heuristic", "product
policy" and "not trial-derived" under each `###` heading.
