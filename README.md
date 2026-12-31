# Patch Intake Desk

[Interactive review](https://harsh23kashyap.github.io/patch-intake-desk/upgraded/)

[Hosted application](https://harsh23kashyap.github.io/patch-intake-desk/) · [Repository](https://github.com/Harsh23Kashyap/patch-intake-desk)

A reproduction and independent extension of [BouncerBench](https://github.com/uw-swag/BouncerBench), associated with Professor Meiyappan Nagappan, University of Waterloo.

All twelve published input/output score rows reproduce from the authors' saved model decisions. The primary extension is negative: a static gate kept 19/30 working patches, versus 10/30 for a length-only gate, but accepted 37/65 incorrect patches and failed its frozen 40% risk target on unseen repositories. See [FINDINGS.md](FINDINGS.md), [PROTOCOL.md](PROTOCOL.md) and [SOURCE_COVERAGE.md](SOURCE_COVERAGE.md).

## Run locally

Python 3.14 and NumPy 2.4.4 were used for the recorded study. Matplotlib 3.11.1 is optional for standalone figures. No paid API, local model or upstream requirements installation is needed.


For the commands below, first use the isolated research checkout described in the [reproduction guide](presentation/REPRODUCING.md). This branch also contains maintained website and publishing changes.

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
mkdir -p source
git clone https://github.com/uw-swag/BouncerBench.git source/BouncerBench
git -C source/BouncerBench checkout 94c157d7ed871852114061a064f216af67af4b7a
curl -fL https://arxiv.org/pdf/2506.17812v1 -o source/bouncerbench-paper.pdf
.venv/bin/python src/acquire_sources.py
.venv/bin/python src/run_study.py
.venv/bin/python src/validate_results.py
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python src/build_site.py
python3 -m http.server 4176 --bind 127.0.0.1 --directory website
```

Open `http://127.0.0.1:4176`. The acquisition script downloads pinned text files only; it never applies or runs a candidate patch. The validator invokes Git's read-only `apply --numstat` parser, with no patch application. A missing pre-fix source remains explicitly unavailable.

The original `input-manifest.json` and protocol hash lock the source bytes and split. A future run using different data or a modified protocol needs a separate result directory. Repeated run timing can vary; the per-task decisions should not.

## Files and publication boundary

- `src/` contains the study implementation, independent validator and derived-data exporter.
- `results/` contains the frozen inputs, per-example outputs, fitted models and audit evidence.
- `website/` is a dependency-free static application with self-hosted OFL fonts.
- `source/` contains private downloaded material and cached pre-fix source. It is ignored by Git and excluded from publishing.
- `design/` records the site concept and audit requirements. Pixel/interaction, accessibility, performance and spoken screen-reader checks are separate evidence states.

The upstream repository has no explicit license file at the pinned commit. The site includes derived facts, IDs and source links, not full upstream issue text, patches, saved reasoning or code. Font notices remain in `website/assets/`. MIT licensing for this project's authored code does not grant rights to upstream inputs or fonts.

No email has been sent by this study. Public delivery status and hosted checks are recorded separately in the QA artifacts.

Research claims are linked to released inputs, frozen evaluation records and independent checks.

Official PageSpeed Insights measured 99/100 mobile performance and 100/100 desktop performance; accessibility, best practices and SEO scored 100 on both. The [official report](https://pagespeed.web.dev/analysis/https-harsh23kashyap-github-io-patch-intake-desk/kw3noqewiasxa23g7bjcfu?form_factor=mobile) is a lab measurement, with no CrUX field data. Automated accessibility is separate from a spoken screen-reader pass, which has not been performed. See `results/pagespeed-mobile.json`, `results/pagespeed-desktop.json` and `results/delivery.json`.
