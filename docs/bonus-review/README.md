# Seattle outside review kit

Send [review.html](review.html) alone to someone outside the team. Download the raw file, then double-click it: no server, internet, account or installation is needed. It embeds all images. It opens with empty answers. [One-page instructions](instructions.html) can also be printed separately. [Blank results table](results-template.csv) is the alternative to the HTML's “Download results CSV” button

**Current evidence: one AI review, zero returned human reviews.** The [AI review](../../bonus_model/README.md#returned-review-ai-reviewer-codex-not-a-human-i42) covers 69 boxes (65 agree, 4 uncertain); it is not outside-human validation. No reviewer or human verdict has been created for this kit. Only after a real outside reviewer returns answers may a human review be reported; “outside reviewer 1” is acceptable instead of a name

## What the reviewer sees

The [challenge brief](../challenge-brief.md#scoring) awards up to ten bonus points by checking ten finds against imagery and hazard layers. Organiser clarification says a random ten from the whole reported list, one point per correct find. This kit is a rehearsal and evidence record; judges draw their own sample

The kit freezes the 65 reported IDs in `bonus_model/results/seattle/finds.json`. Python `random.Random(20261206).sample(sorted(find_ids), 10)` draws without replacement; seed is the hand-in date, chosen before viewing this draw. The [manifest](manifest.json) records population, draw, input hashes, source imagery/date, chip hashes and actual zone geometries

Draw, in review order: seattle-010, seattle-059, seattle-069, seattle-085, seattle-031, seattle-097, seattle-081, seattle-093, seattle-040, seattle-046. These ten plus the remaining 55 cards are the full 65-find appendix; the sample is not redrawn after inspecting individual cases. The four publication-pool exclusions are recorded below

Each card has the original Sentinel-2 input/prediction chip, a sharper aerial of the same yellow box with surrounding context, model class, per-hazard coloured outlines with hide/show controls, a plain question, pass/fail/unsure choices and a note. The supplied hazard-cell outlines use the same `>0.5` mask and nearest-neighbour 20 m → 10 m alignment as `finds.py` / `seattle.py`; they are not a newly inferred zone. Flood outlines show the supplied hazard band, including water where present; the shortlist separately excludes model water. Outlines are clipped to the find's source export tile and aerial bounds. A straight clipping edge may lie inside the surrounding photo; ground beyond that tile has no overlay from this export. Review only the yellow box and use unsure for an unclear edge

This is **prediction-visible**, not the blind experiment frozen in `ad61f180`: class is shown as it will be to the judges. AI verdicts are not in the HTML or its source. Do not show the AI review or coach the reviewer before they lock their own answers. Visual overlap with supplied zones is checked, not the scientific truth of a hazard forecast

## Imagery and dates

- Satellite: Copernicus Sentinel-2, 8 June 2025, 10 m RGB; original chips under `bonus_model/results/seattle/finds/`, scene receipt `c11dd9ed08710aef` and per-card hazard receipt. [Manifest of the model inputs](../../bonus_model/data/manifest_seattle.json)
- Aerial: USDA National Agriculture Imagery Program, 2023, native 0.6 m; the exact date and tile ID are recorded per find and linked on the card. Public domain with attribution: [USDA/NAIP collection](https://catalog.data.gov/dataset/national-agriculture-imagery-program-naip-imagery), [USGS archive and usage](https://www.usgs.gov/centers/eros/science/usgs-eros-archive-aerial-photography-national-agriculture-imagery-program-naip). Microsoft Planetary Computer hosts the [catalogue](https://planetarycomputer.microsoft.com/api/stac/v1/collections/naip). Its collection-level `license` field says `proprietary`; the linked USDA dataset licence is public domain. Retain USDA credit
- Aerial images are **verification only**, never model inputs. The 2023/2025 mismatch can hide later change: choose unsure when it matters. This pack uses NAIP rather than the King County/EagleView 2025 mosaic of the AI review

A [6 December catalogue query](naip-availability.json) found zero Seattle NAIP items for 2024–2025. All 65 selected 2023 clips have acquisition date 7 October 2023 in the tile metadata. This establishes availability in this catalogue query, not absence from every imagery provider

## Record an actual return

The reviewer exports a CSV with `pack_id,reviewer,date,outside_team,find_id,verdict,note`. Initials or `outside reviewer 1`, ISO date, and `outside_team=yes` are required for answered rows. Keep all rows and IDs; unseen verdicts remain blank. Fail/unsure need a note. Ten answers are the intended 20-minute review; additional appendix answers are optional

From the repo root:

```sh
uv run python bonus_model/score_human_review.py /path/to/returned.csv
uv run python bonus_model/score_human_review.py /path/to/returned.csv --write
```

The first command previews. The second archives the original bytes and a separate `human-review-<date>-<hash>.csv/json` beside the AI review in `bonus_model/results/seattle/`. It refuses a blank table, mixed reviewer identities, wrong pack, unknown/duplicate/missing IDs, invalid dates/verdicts and overwrite. It reports pass, fail, unsure and missing separately for the random ten and full list; partial reviews stay partial. Unexamined/unsure never become passes. Identity and outside-team status are self-attested; the script cannot authenticate a person

After a genuine return: inspect the source CSV and JSON, commit them with the exact manifest used, and update README, bonus README and model card to state the actual reviewer count, counts and limits. Keep the AI review intact. Never label the result a judge score, blind review or independently validated hazard map

## Rebuild

```sh
uv run --project bonus_model python bonus_model/build_review_pack.py
uv run python -m unittest tools.test_bonus_human_review
node bonus_model/check_review_pack.mjs
```

`naip-items.json` is the public STAC query snapshot for Seattle / 2023; `aerial/` caches the small public-domain clips. Missing clips need public internet (no credentials); cached rebuilds are offline. `manifest.json` binds evidence to the pack; changed population or evidence gives a different pack ID. Rebuilding resets HTML answers and the template to blank, and never touches returned review files. Preserve an earlier pack/manifest if it already has human returns. Do not reuse a 69-find return for a 65-find pack

Felix’s 6 December instruction “commit and merge all changes” adopts the prepared four-find publication exclusion without replacements. The reported set is 65 finds. The frozen AI review and blind blank remain a historical 69-case experiment; use `bonus_model/replay_original_blind_review.py` to replay it against the pinned original population. No human review exists
