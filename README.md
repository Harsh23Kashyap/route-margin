# Route Margin

An obstacle-course replay study and an interactive route-review desk.

[Open the viewer](https://harsh23kashyap.github.io/route-margin/) · [Protocol](PROTOCOL.md) · [Findings](FINDINGS.md)

The separately screened selector reached the goal in 89/896 held-out executions, versus 68/896 for the shortest nominal route: ** +2.34 percentage points** across 56 released queries. The paired 15-family bootstrap 95% interval is **−0.21 to +6.37 points** and includes zero. This does not establish a general improvement.

Only 10/56 queries produced valid candidates in the fixed policy budget. Empty pools stay in the primary denominator. Screening helped on 3 queries, hurt on 1 and tied on 52. The viewer includes a selected gain example, a loss example and every query's attempts.

## Research scope

The source is [Providing Rapid Design Feedback for 3D Obstacle Course Games Using Constrained Solvability Queries](https://zandermajercik.github.io/interactive-obstacle-course-feedback/), Majercik and colleagues, including Kayvon Fatahalian, SIGGRAPH Asia 2026, DOI 10.1145/3829340.3842354. The main paper and supplement, figures, tables and algorithms were read before this study was frozen.

The original simulator/code is [obby-solvability](https://github.com/ZanderMajercik/obby-solvability), pinned at f89480635c7c32ed2f2d858a65abfbe0a161f3bb, with Madrona 8e12bed4691094f41a5ecacbaa6860fe61277658. Our CPU build uses the exact portability and observation-only patches under[patches](patches/). The released policy checksum matches the source. Neither the policy nor simulator binaries are republished.

Eight stochastic pretrained-policy attempts per query produced 26 valid candidates. Each was replayed once without loss, eight times for screening and sixteen times for held-out evaluation: 650 lanes. Perturbed executions independently replace the full action with zeros with probability 2% per step. The screened selector uses only screening outcomes, with shortest-length/ID tie-breaking. Shortest, fixed-ID and fixed-hash controls share the same pool. No model training or Go-Explore search was run. This is a companion selection experiment, not a reproduction of GPU search timing, a new search algorithm, a network model or a human difficulty score.

The source already includes policy comparisons, perturbations and designer feedback. The additional work here is the fixed-pool held-out comparison, complete evidence and a usable review/export workflow. All 26 zero-loss checks passed. A single prospective pass was frozen at 384185c305403fb84db63d8da5092b493ea74916 in the research checkout before outcomes; this public repository is a later curated release, not that private Git history.

## Use the application

Browse all 56 queries and all eight initial attempts. Compare selection rules, inspect individual screening/held-out executions, replay recorded positions and height, inspect action-loss steps, and export a source-bound review note. Notes stay in the browser; the site uploads nothing.

The map uses recorded player positions over approximate initial axis-aligned object footprints. It does not rotate or animate obstacles or simulate collisions. Terminal steps may already expose a reset position; that point is excluded from the route line and labelled as an event. Full original geometry is available separately. A failed attempt or empty pool does not prove unsolvability.

## Verify saved evidence

Python 3.11/3.12 and NumPy 1.26.4 were used for the saved-evidence checks. Node checks JavaScript syntax. No GPU or model download is needed for these checks:

```sh
python3 -m pip install -r requirements.txt
python3 scripts/check_saved_study.py
python3 validate_release.py
node --check site/app.js
node --check site/presentation.js
python3 scripts/build_site.py
python3 -m http.server 4725 --directory site
```

The frozen analyzer and independent checker are run against a temporary copy, so original outputs are never overwritten. Checks regenerate all masks, compare selector decisions and exact primary arithmetic, and compare the reanalysis with the retained first analysis. The release checker matches all 56 query geometries, 650 trial projections and 320,566 position rows to sealed evidence. These checks do not independently implement physics.

`first-results/` retains all original query records, start checkpoints, actions, full saved traces, masks, outcomes, analysis and first validation. `source-inputs/query_data/` is a licensed 56-query input snapshot, not the complete simulator. `SCIENTIFIC_SEAL.json` binds 119 first-evidence files. `STUDY_FREEZE.json` additionally records the original platform-specific module and upstream/source hashes; it is not a claim that every build will produce identical binaries. The raw runner under `study/` requires the full pinned source at `upstream/`, compatible Python/Torch and the documented patches; it is not rerun by Pages. A new environment requires its own validation and explicitly separate prospective study, not overwriting this first pass.

## Limits and local checks

This fixed query collection is not a random sample of games. Folder-level uncertainty is approximate; candidate coverage, pool diversity and sixteen held-out trials are limited. CPU source adaptations and open-loop action loss constrain interpretation. Screening incurs extra simulation: 422,304 candidate batch world-steps and 359,050 replay batch world-steps, including inactive lanes, zero-loss checks and held-out measurement. No speedup, safety certification or human performance claim follows.

Native local checks cover selectors, individual failures, gain/loss/empty examples, search/pages, note persistence and Undo, actual JSON/Markdown/geometry/static-HTML exports, finite playback, keyboard skip, editor Apply/Save/Cancel, missing-file/checksum recovery, phone/tablet and 200% text repair. Spoken screenreader, real devices/full browser zoom, OS reduced-motion, denied storage, exhaustive SVG/editor contrast and complete formatting-tool coverage remain explicit gaps. No accessibility or performance score is invented. Publication checks are recorded separately.

Own software is MIT. Original query source and font notices remain in[THIRD_PARTY_NOTICES](site/THIRD_PARTY_NOTICES.md). No outreach was sent.
