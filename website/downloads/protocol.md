# BouncerBench Lite: static evidence before patch acceptance

Frozen 2026-11-28, before scoring the downloaded rows or selecting thresholds.

## Question and scope

Can inexpensive static patch evidence retain more valid patches at a development-set ceiling of 40% acceptance of incorrect patches? This is an independent extension of *Is Your Automated Software Engineer Trustworthy?* (Mathews and Nagappan, arXiv:2506.17812v1), using its released BouncerBench Lite sample and saved model decisions. A negative result is useful. This study does not regenerate model decisions or execute candidate patches/tests.

Source: `uw-swag/BouncerBench`, commit `94c157d7ed871852114061a064f216af67af4b7a`. The full paper, construction notebooks, scoring script and Sankey script were read before this protocol. Source files and hashes will be recorded locally. The repository has no license file at this commit; downloaded data remains private pending redistribution review. Public exports contain derived measurements and source identifiers rather than full issue/patch contents.

## Baseline replay

Recompute the six published output-bouncer rows from all released output tasks and saved decisions. If available, also recompute the six input rows and the Lite two-stage flow. Labels and coverage are strict: unknown model labels or missing decisions are errors, never silent acceptance. Compare rounded macro F1, O-score/I-score, rejection recall and valid-patch false-bounce rates against the paper. Preserve every discrepancy.

Reimplement O-score as the mean of `(-1) ** (predicted_bounce + true_incorrect) * passed_fraction`. Parse test reports with bounded `ast.literal_eval`, validate their nested structure, and never run the upstream `eval` path. Zero-test rows are flagged; the replay follows the released zero-fraction convention but the extension excludes them if any occur. Test outcomes define evaluation labels only.

## Locked splits

Use one patch per released task. Reject duplicate instance IDs. For the primary experiment, sort distinct repository names by the SHA-256 of `BouncerBenchLite-v1-repo-split-2026-11-28:` plus the repository. Assign the first floor(50%) of repositories to training, the next max(1, floor(20%)) to development, and the remainder to held-out test. No repository or issue may cross these partitions. Save the exact memberships before computing extension results.

As a separately labeled sensitivity check, partition task IDs within repositories by a fixed SHA-256 seed into 60/20/20 train/development/test. This assesses task generalization within familiar repositories; it cannot establish cross-repository generalization. Both partitions are fixed before scoring. No resplitting for a better score.

## Features and controls

All features use only `problem_statement`, generated `patch`, repository name and `base_commit`. Exclude golden patches, gold test patches, fail-to-pass/pass-to-pass names, recorded test outcomes, `resolved`, input-quality labels and saved reasoning text. Saved o4-mini categorical decisions may be used only in an explicitly named augmentation model.

Static features: log changed-line/file/hunk counts; fraction of changed lines in test paths; normalized issue/patch identifier overlap; fraction of changed files in the largest top-level directory; unified-diff structural validity; and exact deleted/context-line matches against pinned pre-fix source files. The last check is a limited textual applicability audit, not a complete `git apply` verdict. New files/deletions/renames and missing or oversized source files remain explicit. Download at most 1 MiB per source file, cache by repository/commit/path, and do not apply patches to disk.

Controls: accept all; bounce all; saved o4-mini; saved Codex; a length-only logistic model; static features without source matching; full static evidence; and o4-mini plus full static evidence. Fit each logistic model using training labels only, train-standardize features, use L2 coefficient 1, 2,000 fixed gradient steps with learning rate 0.05, and do not search model hyperparameters.

Choose each fitted model's threshold on development data only, maximizing retained correct patches subject to incorrect-patch acceptance <= 0.40. Break ties by fewer accepted incorrect patches, then higher threshold. Include an all-bounce candidate. Lock the threshold and apply it unchanged to held-out test. Saved model decisions are reported at their original operating points; their risk is not assumed equal to the calibrated models.

## Evaluation

For every method and split report counts, macro F1, O-score, accepted coverage, accepted-patch error rate, incorrect-patch acceptance rate, valid-patch false-bounce rate and retained correct patches. Undefined ratios remain null. Report all primary held-out repositories individually. Main comparison: full static evidence vs length-only under the same development constraint; report whether the constraint transfers to test. Secondary comparisons are exploratory.

Use 2,000 deterministic paired task bootstrap samples (seed 864) for the test retained-correct-rate difference and incorrect-acceptance-rate difference, with percentile 95% intervals. These intervals are conditional on these held-out tasks, not a population guarantee across repositories. If fewer than five held-out repositories exist, call out the weak repository-level uncertainty. Record local static-feature timing separately from network acquisition; never compare it to unmeasured LLM latency.

## Validation and application

Write per-example feature/decision/label rows and split membership. Independently recompute confusion counts and paper scores with a separate validator, test malformed literal reports, unknown labels, zero tests, unsafe paths, hunk counts, source mismatches, unseen-only standardization and split disjointness. A second reviewer can audit these files without trusting model summaries.

The application is a Patch Intake Desk: replay a released task, inspect static evidence and saved decisions, and route it to review or accept under a locked gate. It is a recorded experiment, not live patch execution or an assurance that an accepted patch is safe. A future website will use concise charts and derived per-task data; root browser/a11y/performance checks remain separate gates.
