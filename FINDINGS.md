# Screening solutions for action-loss survival

The screened selector achieved 89/896 held-out successes across the 56 released queries, versus68/896 for shortest nominal selection: **+2.34375percentage points**. The paired15-family bootstrap95% interval is **−0.20833 to+6.37025percentage points**. It includes zero; this finite experiment does not establish a reliable general improvement.

## What actually ran

Prospective freeze384185c305403fb84db63d8da5092b493ea74916 preceded the original single pass. All56query jobs completed;8stochastic pretrained-policy candidates per query,448candidate slots. Only26candidates succeeded, covering10/56queries (17.86%);46queries had no valid candidate. No candidate retries, retraining or Go-Explore search. All26accepted candidates passed zero-loss replay. Their650replay lanes comprise26nominal,208screening and416held-out executions. Perturbation is an independently seeded2% chance of replacing a full action with zeros each step, not a human or network model.

Candidate batch cost422,304world-steps; all replay lanes359,050world-steps, including checks, screening and held-out measurement. These are actual allocated batch-lane counts, including inactive lanes; no speedup or GPU throughput comparison follows. The local single-pass process took about32seconds, an environment-specific execution observation, not the paper's search-time benchmark.

The simulator is pinned upstream source with explicit portability changes and a binding for its existing success getter. Source geometry, policy weights and transition algorithm were retained. The original compiler failures, PythonABI mismatch, authored horizon mistake and corrections remain under qa/platform. Authored development fixtures are not study queries.

## Comparison and cases

All56query macro rates: screened9.9330%, shortest7.5893%, fixed-ID7.4777%, fixed-hash7.4777%. Among the ten queries with candidates, screened55.625% versus shortest42.5%, a conditional+13.125points; this conditional number must not replace the primary. Across queries, screened was higher on3, lower on1 and tied on52, including empty pools.

- MultiPlatRide/Query3: shortest candidate2 (543actions) succeeded2/16; screened candidate6 (551actions) succeeded12/16 held-out replays.
- PlatSlideCheck/Query3: shortest candidate5 (674actions)3/16; screened candidate6 (679actions)14/16.
- PlatSlideCheck/Query1: shortest candidate7 (513actions)13/16; screened candidate1 (516actions)14/16.
- Designer1/Query1 is a loss: shortest candidate5 (200actions)15/16; screened candidate2 (205actions)14/16. Screening is not a guarantee.

## Interpretation and practical use

A trajectory can demonstrate a possible solution without being the most tolerant choice under this specific action-loss distribution. Separate screening can be inspected as a useful course-review aid, with costs, coverage and uncertainty visible. It does not supply a robust controller, prove a course safe or unsolvable, measure human difficulty, or reproduce the paper's complete GPU search comparison. The authors already study policy variants, perturbations and difficulty feedback; the added contribution here is this finite, held-out selection experiment and its inspectable evidence.

The source's56queries are a fixed collection, not a random population sample; folder clusters are an imperfect dependence model. Eight policy candidates create limited pool coverage and diversity. CPU dynamics, adapted build, open-loop action loss and16held-out trials per candidate constrain interpretation. Success uses the original simulator's ordered-waypoint/goal flag and jump/step convention. On terminal steps the simulator may already expose a reset position, which the application must not draw as continued movement.

## Verification and retention

The frozen independent saved-evidence checker passes56files,650replay lanes and35,690mask entries, checking constraints, choices and exact rational primary arithmetic. A separate grouped-integer bootstrap implementation matches the interval and checks fixed-ID/hash selections. These are evidence checks, not an independent physics implementation or a second scientific run. All first outputs, start checkpoints, full saved position traces, actions, masks and failures are retained; SCIENTIFIC_SEAL.json binds119files. No scientific rerun or tuning occurred. No outreach was sent.
