"use strict";

const methods = {
  length_only: "Length only",
  static_without_source: "Static, no source check",
  static_full: "Static evidence",
  o4_plus_static: "o4-mini + static evidence",
  saved_o4_mini: "Saved o4-mini",
  saved_codex: "Saved Codex",
  accept_all: "Accept all",
  bounce_all: "Bounce all",
};
const chartMethods = [
  "length_only",
  "static_full",
  "o4_plus_static",
  "saved_codex",
];
const policies = [
  "static_full",
  "length_only",
  "o4_plus_static",
  "saved_codex",
  "saved_o4_mini",
];
const state = {
  data: null,
  split: "repository",
  policy: "static_full",
  page: 0,
  selected: null,
  revealed: false,
};
const $ = (selector) => document.querySelector(selector);
const escape = (text) =>
  String(text).replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
const percent = (number) =>
  number === null ? "Undefined" : `${(number * 100).toFixed(1)}%`;
const currentExperiment = () =>
  state.data.extension[
    state.split === "repository"
      ? "primary_repository_split"
      : "sensitivity_task_split"
  ];

function renderComparison() {
  const experiment = currentExperiment();
  const data = experiment.metrics.test;
  const correct =
    data.static_full.correct_accepted + data.static_full.correct_bounced;
  const incorrect =
    data.static_full.incorrect_accepted + data.static_full.incorrect_bounced;
  $("#split-note").textContent =
    state.split === "repository"
      ? "Test: 95 tasks in four repositories. Training and development use different repositories."
      : "Sensitivity: 126 new tasks from familiar repositories. This does not test transfer to unseen repositories.";
  const width = 560,
    height = 380,
    left = 64,
    right = 24,
    top = 24,
    bottom = 66;
  const x = (value) => left + value * (width - left - right);
  const y = (value) => height - bottom - value * (height - top - bottom);
  let svg = `<svg viewBox="0 0 ${width} ${height}" role="img" aria-labelledby="risk-title risk-desc"><title id="risk-title">Incorrect acceptance versus correct patch retention</title><desc id="risk-desc">Four gates on the held-out ${state.split === "repository" ? "repository" : "task"} test set. Exact counts and rates follow in the table.</desc>`;
  for (let tick = 0; tick <= 1; tick += 0.25) {
    svg += `<path d="M${left},${y(tick)}H${width - right}" fill="none" stroke="#dbe2e6"/><text x="${left - 12}" y="${y(tick) + 5}" text-anchor="end">${tick * 100}</text>`;
    svg += `<text x="${x(tick)}" y="${height - bottom + 28}" text-anchor="middle">${tick * 100}</text>`;
  }
  svg += `<path d="M${left},${top}V${height - bottom}H${width - right}" fill="none" stroke="#7b8c96"/>`;
  svg += `<path d="M${x(0.4)},${top}V${height - bottom}" fill="none" stroke="#963d25" stroke-dasharray="5 5"/><text x="${x(0.4) + 7}" y="${top + 14}">40% target</text>`;
  svg += `<text x="${width / 2 + 12}" y="${height - 10}" text-anchor="middle">Incorrect patches accepted (%)</text><text transform="translate(18 ${height / 2 - 24}) rotate(-90)" text-anchor="middle">Correct patches retained (%)</text>`;
  chartMethods.forEach((method, index) => {
    const value = data[method];
    const fill = method === "static_full" ? "#963d25" : "#526069";
    svg += `<g><circle cx="${x(value.incorrect_acceptance)}" cy="${y(value.correct_accepted / correct)}" r="15" fill="${fill}"/><text x="${x(value.incorrect_acceptance)}" y="${y(value.correct_accepted / correct) + 5}" text-anchor="middle" style="fill:#fafbf9;font-weight:600">${index + 1}</text></g>`;
  });
  svg += "</svg>";
  svg += `<div class="chart-legend">${chartMethods.map((method, index) => `<span><b>${index + 1}</b>${escape(methods[method])}</span>`).join("")}</div>`;
  $("#risk-chart").innerHTML = svg;
  $(".verdict-number").innerHTML =
    `${(data.static_full.incorrect_acceptance * 100).toFixed(1)}<span>%</span>`;
  $("#verdict-status").textContent =
    state.split === "repository"
      ? "Primary objective not met"
      : "Task-split target also missed";
  $("#verdict-scope").textContent =
    `of incorrect patches accepted by the static gate on ${state.split === "repository" ? "new repositories" : "new tasks in familiar repositories"}.`;
  $("#verdict-detail").textContent =
    `It kept ${data.static_full.correct_accepted} of ${correct} correct patches, versus ${data.length_only.correct_accepted} for length alone. That gain came with ${data.static_full.incorrect_accepted - data.length_only.incorrect_accepted} extra incorrect acceptances.`;
  $("#method-table tbody").innerHTML = Object.keys(methods)
    .map((method) => {
      const value = data[method];
      return `<tr><td>${escape(methods[method])}</td><td>${value.correct_accepted} / ${correct}</td><td>${value.incorrect_accepted} / ${incorrect}</td><td>${percent(value.incorrect_acceptance)}</td><td>${value.macro_f1.toFixed(3)}</td></tr>`;
    })
    .join("");
}

function matchingCases() {
  const query = $("#search").value.trim().toLowerCase();
  const repository = $("#repository").value;
  const type = $("#patch-type").value;
  const outcome = $("#outcome").value;
  return state.data.cases.filter((row) => {
    const split = row[state.split === "repository" ? "split" : "task_split"];
    if ($("#test-only").checked && split !== "test") return false;
    if (repository !== "all" && row.repo !== repository) return false;
    if (type === "tests" && !row.has_test_edits) return false;
    if (type === "source" && row.has_test_edits) return false;
    const bounced = row.decisions[state.split][state.policy];
    if (outcome === "correct" && row.incorrect) return false;
    if (outcome === "incorrect" && !row.incorrect) return false;
    if (outcome === "false_accept" && !(row.incorrect && !bounced))
      return false;
    if (outcome === "false_bounce" && !(!row.incorrect && bounced))
      return false;
    return (
      !query ||
      `${row.id} ${row.repo} ${row.files.join(" ")}`
        .toLowerCase()
        .includes(query)
    );
  });
}

function renderDetail(row) {
  const detail = $("#case-detail");
  if (!row) {
    detail.innerHTML =
      '<h3 id="case-title">No case selected</h3><p class="small">Reset the filters to inspect a recorded patch.</p>';
    return;
  }
  const bounced = row.decisions[state.split][state.policy];
  const score = row.scores[state.split][state.policy];
  const experiment = currentExperiment();
  const threshold = experiment.models[state.policy]?.threshold;
  const split = row[state.split === "repository" ? "split" : "task_split"];
  const checkedSources = row.source_checks.some((check) =>
    ["matched", "mismatch"].includes(check.status),
  );
  const eligibleSources = row.source_checks.some(
    (check) => check.status !== "new_or_unparsed_file",
  );
  detail.innerHTML = `<div class="case-meta"><span>${escape(row.repo)}</span><span>${escape(split)} split</span></div>
    <h3 id="case-title">${escape(row.id)}</h3>
    <div class="decision"><strong>${bounced ? "Would bounce" : "Would accept"}</strong><span>${escape(methods[state.policy])}<br>Locked ${state.split} experiment</span></div>
    <dl class="evidence-list"><div><dt>Changed lines</dt><dd>${row.changed_lines}</dd></div><div><dt>Files touched</dt><dd>${row.files.length}</dd></div><div><dt>Changed lines in test paths</dt><dd>${percent(row.test_line_fraction)}</dd></div><div><dt>Issue / patch identifier overlap</dt><dd>${percent(row.issue_overlap)}</dd></div><div><dt>Exact old-hunk matches</dt><dd>${checkedSources ? percent(row.source_match) : "Not checked"} <span>${checkedSources ? "of checked hunks" : "no matching result available"}</span></dd></div><div><dt>Source-check coverage</dt><dd>${eligibleSources ? percent(row.source_coverage) : "No old hunks"} <span>${eligibleSources ? "of eligible hunks" : "new or unparsed files"}</span></dd></div></dl>
    <p class="small" style="margin-top:20px">${score === undefined ? "This is the authors’ original saved categorical decision." : `Risk indicator ${score.toFixed(3)}; bounce at or above ${threshold.toFixed(3)}. This trained score is not a certified probability.`} ${row.diff_valid ? "The supported unified-diff structure parsed." : "Some diff structure was unsupported or inconsistent; inspect the source before drawing a conclusion."}</p>
    <details><summary>Files and textual source checks</summary><ul class="file-list">${row.source_checks.map((check) => `<li>${escape(check.path || "Unparsed file")}<span>${escape(check.status.replaceAll("_", " "))}${check.total_hunks === undefined ? "" : ` · ${check.matched_hunks}/${check.total_hunks} hunks`}</span></li>`).join("")}</ul><p class="small">Text matching is narrower than complete patch applicability. New files are recorded separately. No tests have been run for this extension.</p></details>
    <div class="outcome-panel"><button id="reveal-outcome" class="button" aria-expanded="${state.revealed}" aria-controls="recorded-result">${state.revealed ? "Hide recorded outcome" : "Reveal recorded outcome"}</button><div id="recorded-result" ${state.revealed ? "" : "hidden"} class="outcome-result ${row.incorrect ? "incorrect" : "correct"}"><strong>${row.incorrect ? "Incorrect in the released evaluation" : "Correct in the released evaluation"}</strong><p>${row.passed} / ${row.total} recorded tests passed. ${row.incorrect ? (bounced ? "The gate rejected this incorrect patch." : "The gate accepted this incorrect patch.") : bounced ? "The gate rejected this working patch." : "The gate retained this working patch."}</p><p class="small">Historical test outcomes, not a new local test run.</p></div></div>
    <div class="case-source"><a href="${escape(row.source_url)}" target="_blank" rel="noopener">Original pull request <span aria-hidden="true">↗</span></a><span>Pre-fix commit <code>${escape(row.base_commit.slice(0, 10))}</code></span></div>`;
  $("#reveal-outcome").addEventListener("click", () => {
    state.revealed = !state.revealed;
    const button = $("#reveal-outcome");
    $("#recorded-result").hidden = !state.revealed;
    button.setAttribute("aria-expanded", String(state.revealed));
    button.textContent = state.revealed
      ? "Hide recorded outcome"
      : "Reveal recorded outcome";
  });
}

function renderCases() {
  if (!state.data) return;
  const rows = matchingCases();
  const pages = Math.max(1, Math.ceil(rows.length / 10));
  state.page = Math.min(state.page, pages - 1);
  const pageRows = rows.slice(state.page * 10, (state.page + 1) * 10);
  if (!pageRows.some((row) => row.id === state.selected)) {
    state.selected = pageRows[0]?.id || null;
    state.revealed = false;
  }
  $("#cases-table tbody").innerHTML = pageRows
    .map(
      (row) =>
        `<tr><td><button class="case-pick" data-case="${escape(row.id)}" aria-pressed="${row.id === state.selected}">${escape(row.id.replaceAll("__", "/"))}<span>${row.has_test_edits ? "Has test edits" : "No test edits"}</span></button></td><td>${row.changed_lines}</td><td>${row.decisions[state.split][state.policy] ? "Bounce" : "Accept"}</td></tr>`,
    )
    .join("");
  $("#case-count").textContent =
    `${rows.length} matching ${rows.length === 1 ? "case" : "cases"} · ${state.split === "repository" ? "repository" : "task"} split`;
  $("#no-cases").hidden = rows.length > 0;
  $("#page-label").textContent = rows.length
    ? `${state.page + 1} / ${pages}`
    : "0 cases";
  $("#previous").disabled = state.page === 0;
  $("#next").disabled = state.page >= pages - 1;
  $("#cases-table")
    .querySelectorAll("[data-case]")
    .forEach((button) =>
      button.addEventListener("click", () => {
        state.selected = button.dataset.case;
        state.revealed = false;
        renderCases();
        $("#case-detail").focus({ preventScroll: window.innerWidth > 760 });
      }),
    );
  renderDetail(rows.find((row) => row.id === state.selected));
}

function resetFilters() {
  $("#search").value = "";
  $("#repository").value = "all";
  $("#patch-type").value = "all";
  $("#outcome").value = "all";
  $("#test-only").checked = true;
  state.page = 0;
  renderCases();
}

function renderReplay() {
  $("#replay-table tbody").innerHTML = Object.entries(state.data.replay.output)
    .map(
      ([model, result]) =>
        `<tr><td>${escape(model.replaceAll("_", " "))}</td><td>${result.macro_f1.toFixed(3)}</td><td>${result.o_score.toFixed(3)}</td><td>${percent(result.bounce_recall)}</td><td>${percent(result.false_bounce)}</td></tr>`,
    )
    .join("");
}

async function load() {
  $("#load-state").hidden = false;
  $("#load-state").textContent = "Loading the 642 derived case records…";
  $("#retry").hidden = true;
  try {
    const response = await fetch("assets/study.json");
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    state.data = await response.json();
    if (!Array.isArray(state.data.cases) || state.data.cases.length !== 642)
      throw new Error("Unexpected case data");
    $("#repository").innerHTML =
      '<option value="all">All repositories</option>' +
      [...new Set(state.data.cases.map((row) => row.repo))]
        .sort()
        .map(
          (repo) => `<option value="${escape(repo)}">${escape(repo)}</option>`,
        )
        .join("");
    $("#policy-options").innerHTML = policies
      .map(
        (policy) =>
          `<label><input type="radio" name="policy" id="policy-${policy}" value="${policy}" ${policy === state.policy ? "checked" : ""}>${escape(methods[policy])}</label>`,
      )
      .join("");
    $("#desk-content").hidden = false;
    $("#load-state").hidden = true;
    renderComparison();
    renderCases();
    renderReplay();
  } catch (error) {
    $("#load-state").textContent =
      "The case data could not load. Retry, or open the findings and CSV below.";
    $("#retry").hidden = false;
    console.error("Study data load failed", error);
  }
}

async function playPipeline() {
  const button = $("#play-pipeline");
  button.disabled = true;
  const steps = [...document.querySelectorAll(".flow-step")];
  const messages = [
    "Start with 642 tickets and their recorded patches.",
    "The input bouncer removes 22 clear and 20 vague tickets, leaving 600.",
    "The output bouncer leaves 191 correct and 142 incorrect patches: 42.6% accepted error.",
  ];
  for (let index = 0; index < steps.length; index += 1) {
    steps[index].classList.add("pulse");
    $("#flow-message").textContent = messages[index];
    if (!window.matchMedia("(prefers-reduced-motion: reduce)").matches)
      await new Promise((resolve) => setTimeout(resolve, 640));
    steps[index].classList.remove("pulse");
  }
  button.disabled = false;
}

async function animateGate() {
  const button = $("#animate-gate");
  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
    $("#gate-message").textContent =
      "A patch goes from issue intake through the review gates. Reduced motion is enabled.";
    return;
  }
  button.disabled = true;
  $(".sheet").classList.add("feeding");
  $("#gate-message").textContent =
    "The drawing follows a patch from intake toward output review. This is a conceptual illustration.";
  await new Promise((resolve) => setTimeout(resolve, 1800));
  $(".sheet").classList.remove("feeding");
  button.disabled = false;
}

document.addEventListener("click", (event) => {
  const button = event.target.closest("button");
  if (!button || button.disabled) return;
  if (button.id === "retry") load();
  if (["reset-filters", "empty-reset"].includes(button.id)) resetFilters();
  if (button.id === "previous" || button.id === "next") {
    state.page += button.id === "next" ? 1 : -1;
    renderCases();
  }
  if (button.id === "play-pipeline") playPipeline();
  if (button.id === "animate-gate") animateGate();
});
document.addEventListener("change", (event) => {
  const control = event.target;
  if (control.name === "split") {
    state.split = control.value;
    state.page = 0;
    if (state.data) renderComparison();
    renderCases();
  } else if (control.name === "policy") {
    state.policy = control.value;
    state.page = 0;
    renderCases();
  } else if (
    ["repository", "patch-type", "outcome", "test-only"].includes(control.id)
  ) {
    state.page = 0;
    renderCases();
  }
});
document.addEventListener("input", (event) => {
  if (event.target.id === "search") {
    state.page = 0;
    renderCases();
  }
});
function adaptType() {
  const scale =
    parseFloat(
      getComputedStyle(document.documentElement).getPropertyValue(
        "--font-scale",
      ),
    ) || 1;
  document.documentElement.classList.toggle("large-type", scale >= 1.5);
}
document.addEventListener("ui-font-scale", adaptType);
document.addEventListener("ui-content-restored", () => {
  state.split =
    document.querySelector('input[name="split"]:checked')?.value ||
    "repository";
  state.policy =
    document.querySelector('input[name="policy"]:checked')?.value ||
    "static_full";
  if (state.data) {
    renderComparison();
    renderCases();
    renderReplay();
  }
  adaptType();
});
adaptType();

load();
