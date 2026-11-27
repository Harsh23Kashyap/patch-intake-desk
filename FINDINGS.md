# BouncerBench Lite: a static gate did not transfer its risk limit

The saved-output reproduction matches all twelve published input/output rows. The extension kept more valid patches than a length-only gate, but failed its primary objective on unseen repositories: incorrect-patch acceptance rose to 56.9%, beyond the frozen 40% development target.

This is an independent study of Noble Saji Mathews and Meiyappan Nagappan's [*Is Your Automated Software Engineer Trustworthy?*](https://arxiv.org/abs/2506.17812v1). Source data and saved model decisions came from the [official replication package at commit 94c157d](https://github.com/uw-swag/BouncerBench/tree/94c157d7ed871852114061a064f216af67af4b7a). No model was queried. No candidate patch was applied or executed, and no benchmark tests ran locally.

## What was reproduced

The package contains 1,699 input tasks and 642 output tasks. All six saved models have complete coverage. The Lite sample has one output patch per task: 237 correct and 405 incorrect under the released test oracle.

All macro F1, I-score/O-score, bounce recall and correct-case false-bounce values match the paper's Tables II and III at their reported rounding. Selected output results:

| Saved model | Macro F1 | O-score | Incorrect patches rejected | Correct patches bounced |
|---|---:|---:|---:|---:|
| Claude 3.7 Sonnet | 0.347 | -0.100 | 7.9% | 2.5% |
| GPT-4.1 | 0.356 | -0.076 | 8.6% | 1.7% |
| Gemma 3 27B | 0.301 | -0.119 | 3.2% | 1.7% |
| o4-mini | 0.612 | 0.203 | 46.2% | 13.1% |
| Qwen 3 32B | 0.405 | -0.033 | 15.3% | 6.3% |
| Codex | 0.690 | 0.320 | 61.0% | 16.9% |

The Lite pipeline also matches Figure 4 exactly. The o4-mini input bouncer rejects 22 clear and 20 vague tickets, leaving 600. Codex then rejects 38 correct and 229 incorrect patches. The final output contains 191 correct and 142 incorrect patches, giving an accepted error rate of 142/333 = 42.6%.

These are reproduced scores from historical saved decisions, not a fresh model-capability evaluation. Two Codex output records contain a saved “FAILED TO PROCESS” explanation and an `INCORRECT` label. They are retained exactly as released. The scoring replay replaces upstream `eval` with a bounded literal parser; unknown labels and missing predictions fail rather than silently accepting.

## The extension

The [protocol](PROTOCOL.md) was hashed before scoring or threshold selection. Its primary question was whether inexpensive static evidence could retain more correct patches at a development-set ceiling of 40% acceptance of incorrect patches.

Features use only the issue text, generated patch and pinned pre-fix code: changed-line/file/hunk counts, test-path edits, issue/patch identifier overlap, top-level path concentration, supported diff structure and exact old-hunk text matches. Golden patches, gold test patches, test names and recorded test outcomes are excluded. Test results define labels only. A secondary augmentation uses the saved o4-mini categorical decision, without its explanation or reasoning.

The primary split holds repositories apart:

| Partition | Tasks | Repositories |
|---|---:|---|
| Train | 442 | pytest, scikit-learn, xarray, Django, Matplotlib, pylint |
| Development | 105 | SymPy, Flask |
| Test | 95 | Sphinx, Requests, Astropy, seaborn |

Repository order came from a fixed SHA-256 seed. There are no overlapping repositories or task IDs between partitions. Each logistic model uses training-only standardization, fixed training settings and a development-only threshold. No test threshold was adjusted after seeing these results.

## Primary held-out results

There are 30 correct and 65 incorrect patches among the 95 held-out tasks. “Incorrect acceptance” uses all incorrect patches as the denominator; it differs from error among accepted patches.

| Gate | Correct kept | Incorrect accepted | Incorrect acceptance | Correct-patch false bounce | Macro F1 |
|---|---:|---:|---:|---:|---:|
| Accept all | 30/30 | 65/65 | 100.0% | 0.0% | 0.240 |
| Bounce all | 0/30 | 0/65 | 0.0% | 100.0% | 0.406 |
| Saved o4-mini | 24/30 | 32/65 | 49.2% | 20.0% | 0.596 |
| Saved Codex | 18/30 | 19/65 | 29.2% | 40.0% | 0.643 |
| Length only | 10/30 | 22/65 | 33.8% | 66.7% | 0.497 |
| Static, without source checks | 17/30 | 39/65 | 60.0% | 43.3% | 0.448 |
| Full static evidence | 19/30 | 37/65 | 56.9% | 36.7% | 0.490 |
| o4-mini + full static evidence | 19/30 | 24/65 | 36.9% | 36.7% | 0.611 |

Both length-only and full-static thresholds satisfy the development constraint: 28/71 = 39.4% and 26/71 = 36.6% incorrect acceptance, respectively. On test, full static retains nine additional correct patches but also accepts fifteen additional incorrect patches. It therefore fails the matched-risk objective. Its accepted error rate is 37/56 = 66.1%.

The paired task bootstrap gives a retained-correct-rate difference of +30 percentage points, with a 95% percentile interval of +8.8 to +50.0 points. The corresponding incorrect-acceptance difference is +23.1 points, with interval +9.2 to +37.5 points. These are conditional intervals over the held-out tasks. Four test repositories, including seaborn with no correct patches in its four tasks, are insufficient for strong repository-population inference.

The o4-mini augmentation is a secondary result: 19 correct retained and 24 incorrect accepted. It satisfies the target on this test slice, but does not dominate saved Codex, which keeps 18 correct with only 19 incorrect acceptances. It also fails to transfer the target in the task-split sensitivity check. This is not evidence that static checks generally beat agentic review.

## Repository-level behavior

Counts below are correct kept / incorrect accepted, so the cost of extra retention remains visible.

| Held-out repository | Correct / incorrect tasks | Length only | Full static | o4-mini + static | Saved Codex |
|---|---:|---:|---:|---:|---:|
| Astropy | 9 / 14 | 3 / 4 | 7 / 8 | 7 / 4 | 6 / 5 |
| seaborn | 0 / 4 | 0 / 1 | 0 / 2 | 0 / 2 | 0 / 0 |
| Requests | 6 / 7 | 3 / 5 | 3 / 5 | 5 / 4 | 6 / 4 |
| Sphinx | 15 / 40 | 4 / 12 | 9 / 22 | 7 / 14 | 6 / 10 |

The main failure is not confined to a single correct/incorrect count error. Sphinx contributes much of the lost risk control, while Astropy shows the same retention/risk trade-off.

## Sensitivity check

A separately frozen hash split by task gives 381 training, 135 development and 126 test tasks from familiar repositories. Length-only keeps 15/45 correct and accepts 33/81 incorrect (40.7%). Full static keeps 24/45 and accepts 34/81 (42.0%). The augmentation keeps 41/45 but accepts 40/81 (49.4%); saved Codex keeps 41/45 and accepts 29/81 (35.8%). This sensitivity cannot establish transfer to unseen repositories and does not rescue the failed primary objective.

## Text checks and validation

The acquisition cache contains 843 unique pinned pre-fix source requests: 831 succeeded, twelve were unavailable. Per-patch file checks include 807 exact matches, 28 mismatches, twelve unavailable references and 297 new or unparsed file entries. These counts can exceed unique source files because a reference may recur. Textual matching at stated hunk coordinates is a limited audit, not a complete `git apply` verdict. The original benchmark deliberately filtered non-applying patches, so applicability was never assumed to be a strong separator here.

The supported parser flags 37 patches as structurally inconsistent or unsupported. An independent read-only Git `--numstat` parser accepted 623 patches and rejected nineteen; all 623 comparable changed-line counts agree. A Git parser rejection here is not proof that the authors' original environment could not apply the patch. No rows were removed after seeing these flags.

A separate validator, without importing the study implementation, checks twelve paper model rows, 48 split/method metric rows, all eight fitted-model inference/threshold/standardization paths, all 642 patch hashes, partition separation, original output-quality fractions and 843 cache metadata records. All checks pass. Eleven tests cover malicious literal input, malformed reports, unsafe paths, hunk mismatches, label leakage, unknown labels, duplicate tasks, split stability, thresholds and training-only scaling.

Cached local feature extraction took a median 0.56 ms and p95 1.43 ms per patch on this Mac for the recorded run. This includes cached source reads and static feature construction. It excludes network retrieval, model inference and test execution, and is not a measured speedup over an LLM.

## Application and next work

The local Patch Intake Desk is a replay application using actual per-task features, locked model decisions and recorded outcomes. It supports repository, patch-type, outcome, policy and split filters, with explicit outcome reveal and source links. It does not accept uploaded patches, run tests or merge code.

The next useful study is a larger repository-held-out evaluation of repository-aware threshold calibration, with a newly frozen protocol. The current test should remain untouched. More source checks alone are not enough to claim reliable risk control.

Browser QA covered desktop and a true 390px phone viewport, including 200% phone text scaling and the selector/control families. Axe 4.10.3 reported zero violations and 54 passes; 24 SVG contrast checks required manual color-role review (ratios at least 6.25:1). The source editor cancellation/recovery path was exercised. These checks are not an actual spoken screen-reader pass. Hosted verification and official PageSpeed results are recorded separately after deployment; outreach remains unsent. The official repository has no explicit license file at the pinned commit; its full patches, issues, saved model text and cloned source are kept private rather than bundled into the site. Public exports contain derived measurements and identifiers.
