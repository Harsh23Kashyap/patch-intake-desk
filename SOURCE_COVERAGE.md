# Source reading and coverage

The 12-page arXiv v1 PDF was converted with `pdftotext -layout` and read from the title through the final references and EOF. The configured Reader virtualenv was absent (`reader/.venv/bin/python3: no such file or directory`); Poppler extraction was the fallback. The paper’s cited bibliography was read, but linked reference papers were not independently read for this bounded study.

Official repository: https://github.com/uw-swag/BouncerBench/tree/94c157d7ed871852114061a064f216af67af4b7a . Exact input bytes and sizes are in `results/input-manifest.json`. The Git tree has no LICENSE file. No third-party instructions authorized shell execution, model calls or submission.

| Repository path | Coverage / decision |
|---|---|
| `.gitignore` | Inventoried, not executed or semantically read: upstream acquisition/inference/other-analysis code not needed for this bounded replay. |
| `0_process_experiments.py` | Inventoried, not executed or semantically read: upstream acquisition/inference/other-analysis code not needed for this bounded replay. |
| `1_create_input_dataset.ipynb` | All code/markdown source cells read; saved cell outputs not used as evidence. |
| `2_create_output_dataset.ipynb` | All code/markdown source cells read; saved cell outputs not used as evidence. |
| `3_create_bouncerbench_lite.ipynb` | All code/markdown source cells read; saved cell outputs not used as evidence. |
| `4_simple_bouncer_experiment.py` | Inventoried, not executed or semantically read: upstream acquisition/inference/other-analysis code not needed for this bounded replay. |
| `5_create_agent_output_dataset.py` | Inventoried, not executed or semantically read: upstream acquisition/inference/other-analysis code not needed for this bounded replay. |
| `README.md` | Read to EOF; setup, artifacts and instructions treated as source data. |
| `agent_use.py` | Inventoried, not executed or semantically read: upstream acquisition/inference/other-analysis code not needed for this bounded replay. |
| `agreement.py` | Inventoried, not executed or semantically read: upstream acquisition/inference/other-analysis code not needed for this bounded replay. |
| `construct_sankey.py` | Read to EOF; exact pipeline count reproduction. |
| `data/ensembled_annotations_public.csv` | Intentionally excluded from reannotation: released input tasks already contain these labels; annotation construction was reviewed in the notebook. |
| `dataset/agent_output/OpenHands_bouncer.csv` | Intentionally excluded: separate agent-submission experiment (Table IV), outside this saved-core-output study. |
| `dataset/agent_output/amazon-q_bouncer.csv` | Intentionally excluded: separate agent-submission experiment (Table IV), outside this saved-core-output study. |
| `dataset/agent_output/sweagent_bouncer.csv` | Intentionally excluded: separate agent-submission experiment (Table IV), outside this saved-core-output study. |
| `dataset/bouncer_bench_lite.csv` | Parsed completely: 642 unique task rows; all test-report literals/schema checked, patch hashes and output quality reconciled. Full issue/patch content used only locally; no manual claim of reading every issue. |
| `dataset/input_bouncer.csv` | Parsed completely: 1,699 unique tasks; specificity labels and all saved prediction joins validated. Issue text was not manually reviewed task by task. |
| `dataset/random_sample_bouncer.csv` | Parsed completely: 642 unique task rows; all test-report literals/schema checked, patch hashes and output quality reconciled. Full issue/patch content used only locally; no manual claim of reading every issue. |
| `impact_of_issue_length.py` | Inventoried, not executed or semantically read: upstream acquisition/inference/other-analysis code not needed for this bounded replay. |
| `impact_of_patch_length.py` | Inventoried, not executed or semantically read: upstream acquisition/inference/other-analysis code not needed for this bounded replay. |
| `outputs/input_bouncer_claude-3.7-sonnet.json` | JSON parsed to EOF; every task ID and categorical decision validated. Explanation/trace text not used by the extension and not manually audited. |
| `outputs/input_bouncer_codex.json` | JSON parsed to EOF; every task ID and categorical decision validated. Explanation/trace text not used by the extension and not manually audited. |
| `outputs/input_bouncer_gemma3_27b-it-q8_0.json` | JSON parsed to EOF; every task ID and categorical decision validated. Explanation/trace text not used by the extension and not manually audited. |
| `outputs/input_bouncer_gpt-4.1.json` | JSON parsed to EOF; every task ID and categorical decision validated. Explanation/trace text not used by the extension and not manually audited. |
| `outputs/input_bouncer_o4-mini.json` | JSON parsed to EOF; every task ID and categorical decision validated. Explanation/trace text not used by the extension and not manually audited. |
| `outputs/input_bouncer_qwen3_32b-q8_0.json` | JSON parsed to EOF; every task ID and categorical decision validated. Explanation/trace text not used by the extension and not manually audited. |
| `outputs/output_bouncer_claude-3.7-sonnet.json` | JSON parsed to EOF; every task ID and categorical decision validated. Explanation/trace text not used by the extension and not manually audited. |
| `outputs/output_bouncer_codex.json` | JSON parsed to EOF; every task ID and categorical decision validated. Explanation/trace text not used by the extension and not manually audited. |
| `outputs/output_bouncer_codex_20241103_OpenHands-CodeAct-2.1-sonnet-20241022.json` | Intentionally excluded: separate agent-submission experiment (Table IV), outside this saved-core-output study. |
| `outputs/output_bouncer_codex_20250131_amazon-q-developer-agent-20241202-dev.json` | Intentionally excluded: separate agent-submission experiment (Table IV), outside this saved-core-output study. |
| `outputs/output_bouncer_codex_20250227_sweagent-claude-3-7-20250219.json` | Intentionally excluded: separate agent-submission experiment (Table IV), outside this saved-core-output study. |
| `outputs/output_bouncer_gemma3_27b-it-q8_0.json` | JSON parsed to EOF; every task ID and categorical decision validated. Explanation/trace text not used by the extension and not manually audited. |
| `outputs/output_bouncer_gpt-4.1.json` | JSON parsed to EOF; every task ID and categorical decision validated. Explanation/trace text not used by the extension and not manually audited. |
| `outputs/output_bouncer_o4-mini.json` | JSON parsed to EOF; every task ID and categorical decision validated. Explanation/trace text not used by the extension and not manually audited. |
| `outputs/output_bouncer_qwen3_32b-q8_0.json` | JSON parsed to EOF; every task ID and categorical decision validated. Explanation/trace text not used by the extension and not manually audited. |
| `process_agents.py` | Inventoried, not executed or semantically read: upstream acquisition/inference/other-analysis code not needed for this bounded replay. |
| `process_results.py` | Read to EOF; independent safe scoring implementation replaces eval. |
| `prompts/input_bouncer.txt` | Intentionally excluded from rerunning inference: no new model decisions generated; paper prompt descriptions were read in full. |
| `prompts/input_bouncer_codex.txt` | Intentionally excluded from rerunning inference: no new model decisions generated; paper prompt descriptions were read in full. |
| `prompts/output_bouncer.txt` | Intentionally excluded from rerunning inference: no new model decisions generated; paper prompt descriptions were read in full. |
| `prompts/output_bouncer_codex.txt` | Intentionally excluded from rerunning inference: no new model decisions generated; paper prompt descriptions were read in full. |
| `requirements.txt` | Inventoried, not executed or semantically read: upstream acquisition/inference/other-analysis code not needed for this bounded replay. |
| `static/images/Bouncer.jpg` | Intentionally excluded visual assets; the site uses original geometry, not copied art. |
| `static/images/bouncerbench.svg` | Intentionally excluded visual assets; the site uses original geometry, not copied art. |

## Pinned pre-fix source cache

843 source references were requested as inert text via curl with a 1 MiB per-file cap; 831 succeeded and 12 remained unavailable. Successful files were UTF-8 decoded to EOF and SHA-256 checked. Only relevant old-hunk text was compared programmatically; there is no claim that every cached repository file was manually read. `results/source-cache-manifest.json` fingerprints all cache metadata. `results/source-acquisition.json` records acquisition counts.

The downloaded clone, PDF, extraction and cache remain in ignored `source/`. The website export excludes original patches, complete issue descriptions, model explanations, traces, gold patches and downloaded source. It includes derived measurements, file paths, task IDs and links to original sources.

## Research and UI limits

This coverage supports a saved-output score reproduction and an independently authored static feature extension. It does not establish fresh model reproducibility, a full benchmark-environment rerun, a leaderboard submission, a manual review of all patches, or complete Git patch applicability. The separate validator used Git’s read-only numstat parser as an independent count check.

The UI specification reads the current UI skill’s Normal/Site guidance and merged `ui/app/slop_check.md`; the old standalone unslop skill path is absent. UI Skills baseline-ui was retrieved with npx. Source-level code/copy review is separate from screenshot, browser interaction, accessibility, performance and spoken screen-reader evidence; those remain root QA gates.
