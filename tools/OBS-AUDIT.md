# Obs (Obstetrics) content audit

Read-only audit of `bank.json` subject `obg`, 2026-12-18. Re-run with `python3 tools/audit-obg.py > tools/OBS-AUDIT.md`.

This is a structural/editorial audit, not a medical-correctness review.

## 1. Inventory

- **24 chapters / 342 units / 2,710 questions** (question count must never change).
- Formats: plain 1746, fillup 331, truefalse 233, scenario 153, match 129, oddoneout 118.

## 2. Source fidelity

- OK: baseline reconstructed by reverting 2174 recorded changes matches source exactly (2,710 source questions; stems, options, answer indices, explanations).
- Every editorial change lives only in the recorded overlay `tools/obg-question-revisions.json`; the source page `tools/sources/obg.html` is untouched.

## 3. Structural validity

- Invalid option/answer/explanation records: **0**.
- Questions with duplicate option text: **0**.

## 4. Answer-cue metrics

- MCQs measured: **2,710**.
- Correct answer first: **678 (25.0%)** — the app shuffles display order by default, but stored order still biases anyone with shuffle off and dominates this audit.
- Correct answer is a longest option (ties included): **1,797 (66.3%)**.
- Correct answer uniquely longest: **1,410 (52.0%)**.

| Format | MCQs | Correct first | Correct longest | Uniquely longest |
|---|---:|---:|---:|---:|
| plain | 1,746 | 25.0% | 68.8% | 60.5% |
| fillup | 331 | 25.7% | 53.8% | 30.2% |
| truefalse | 233 | 25.3% | 65.2% | 56.7% |
| scenario | 153 | 26.1% | 64.1% | 55.6% |
| match | 129 | 25.6% | 100.0% | 1.6% |
| oddoneout | 118 | 20.3% | 33.1% | 28.8% |

## 5. Editorial defects

| Defect | Questions | Example |
|---|---:|---|
| "Fill up: " label prefix | 0 |  |
| scenario "Advise that … is the correct …" options | 0 |  |
| tf dash-fragment stem "Which statement about X — Y is TRUE?" | 0 |  |
| tf "regarding …" stem | 0 |  |
| option notes-boilerplate ("as per the notes"/"is the listed"/"counselling … as per notes"/"The source states that") | 0 |  |
| answer leaked verbatim in stem (correct option >20 chars) | 0 |  |
| fill-up stem with duplicated ". is ______." tail | 0 |  |
| fill-up stem truncated at the start (begins mid-sentence) | 0 |  |
| match stem with truncated/template left items | 0 |  |
| garbled scenario prefix ("with <sec> presents with <truncated fact>") | 0 |  |
| plain stems with no question cue (statement/fragment endings) | 0 |  |
| questions whose options repeat the section title ('<sec> — value') | 0 |  |

### Informational (not auto-fixed)

- Near-duplicate option pairs (single-token differences; normal MCQ design): **58**.
- Correct option text repeated verbatim inside the explanation (explanation restates the answer, no extra reasoning): **322**.
- Informal shorthand `m/c` in stem/options: **37** (source house style; left untouched).
- `orderSensitive` rows (positional wording such as “all of the above”; the app keeps these in source order): **0**.

## 6. Boundary

No question, option, answer key, explanation, chapter or unit may be removed by any fix; counts must stay 24 / 342 / 2,710. Medical correctness and distractor plausibility require a source-checked clinical pass and remain outstanding. All edits are recorded in `tools/obg-question-revisions.json`.

