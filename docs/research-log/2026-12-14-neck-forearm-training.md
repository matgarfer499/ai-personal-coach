# Research log: neck and forearm training

Date: 2026-12-14

## Topic

Direct neck training (loaded neck flexion, extension and lateral flexion with harness, plate,
band, machine or isometrics) and forearm and grip training (wrist curls, reverse curls, carries,
dead hangs, grip trainers) for healthy adult recreational lifters who want hypertrophy and
strength: whether direct work is needed, weekly dose, progression and safety.

## What was searched

The saved research workflow could not be run because the Workflow tool was not available in this
session. Instead, two search agents (one per group: neck, forearm and grip) searched PubMed
E-utilities, PMC and Crossref and returned candidate rules with verbatim passages. There was no
separate high-effort verifier agent: the researcher re-opened every source (efetch abstracts for
all 22 new PMIDs; PMC full text for Ivanic 2024, Sepehri Rahnama 2025 and Jacobs 2026; Europe PMC
full text for Cagnie 2023; the author accepted manuscript of Fownes-Walpole 2025) and grepped each
number used before writing it. Numbers that could not be re-found were dropped (D283).

## New rules

All in strength-hypertrophy.md, new section "Neck and forearm training":

- "Neck: safety and red flags" (emerging; S905, S910, S911, S912, S913). Listed first: it adds a
  new stop-and-refer instruction for neck training, so it needs a code and safety review before
  any code or docs/safety.md change. No code and no existing threshold was changed in this run.
- "Neck: compound lifts do not train it" (emerging; S903, S904, S905).
- "Neck: weekly dose for strength" (moderate; S906, S907, S908, S905, S909).
- "Neck: start unloaded and progress gradually" (emerging; S905, S903).
- "Neck training is not concussion protection" (emerging; S906, S914, S915).
- "Forearms and grip: compounds give small gains" (emerging; S916, S917, S419).
- "Forearm and grip training dose" (emerging; S916, S918, S919, S920).
- "Lifting straps" (emerging; S921, S922, S923).
- "Elbow overuse with forearm work" (emerging; S924).

Three lines added to "Key rules at a glance". S419 (existing) now also lists strength-hypertrophy
in its Files. No muscle-map entries were added: the map lives in coach/, which a research run may
not change.

## Changed rules

None. No safety threshold changed. The new rule "Neck: safety and red flags" needs a code and
safety review if it is to become a flag in code or in docs/safety.md.

## Retired rules

None.

## Dropped claims

- D279: shrugs or compounds grow the neck or forearms (not tested; Zaroni 2019 unclear).
- D280: arm pain, numbness, dizziness, whiplash as neck-training red flags (sources not opened).
- D281: a tested dose for dead hangs, hangboards or grippers (climber trials only, not opened).
- D282: expected neck or forearm size gains in lifters (no numbers in opened sources).
- D283: Delphi agreement percentages and Pollock 1993 magnitudes (not readable or truncated).
- D284: training grip lowers mortality (observational evidence only).
- D285: resistance training reduces forearm pain in lifters (wrong population).

## Check output

`scripts/research.py check --ids S903..S924`: ok; 920 sources, 483 rules (82 strong, 263
moderate, 138 emerging); 0 errors, 23 warnings. All warnings are decimals in S906 (Ivanic 2024
subgroup SMDs, median durations, meta-regression slope) and S916 (Sepehri Rahnama 2025 grip
values and p-values) that are not in the abstracts; each was confirmed in the PMC full text that
the Opened line names. `check_knowledge.py --claims`: no warning for the new rules (none is
strong). ruff check and ruff format --check clean; pytest 1354 passed, 1 skipped (with
`uv sync --all-extras`, as in CI).
