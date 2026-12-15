# Option-cue audit

Read-only audit of `tools/bank.json`, 2026-12-15. Re-run with `python3 tools/audit-options.py`.

- MCQs: **49,155** (fill/matching excluded).
- Correct answer first: **27,757 / 49,155 (56.5%)**.
- Correct answer is a longest option, including ties: **27,152 (55.2%)**.
- Correct answer is uniquely longest: **19,648 (40.0%)**.
- Length is measured in stored text characters, not rendered line count.
- Invalid MCQ option/key structures: **0**.

| Subject | MCQs | Correct first | Correct longest (ties included) | Uniquely longest |
|---|---:|---:|---:|---:|
| medv1 | 3,958 | 37.6% | 58.3% | 34.9% |
| medv2 | 3,429 | 28.6% | 60.6% | 51.0% |
| medv3 | 5,373 | 27.2% | 54.8% | 24.9% |
| peds | 6,445 | 26.4% | 50.9% | 35.7% |
| obg | 2,710 | 76.2% | 66.2% | 51.9% |
| gyne | 4,947 | 25.3% | 46.9% | 31.4% |
| pharm | 5,371 | 98.7% | 47.6% | 37.9% |
| surg | 9,661 | 96.0% | 57.0% | 47.6% |
| derma | 2,542 | 71.1% | 42.7% | 32.3% |
| ortho | 3,061 | 54.6% | 74.3% | 64.6% |
| oph | 971 | 41.5% | 55.5% | 28.0% |
| aneesh | 687 | 50.8% | 67.8% | 32.9% |

## Implemented mitigations

- Default Fisher–Yates display-order shuffle, with original indices used for scoring, snapshots and review. Saved question layouts stay stable across redraws, reloads and preference changes.
- Conservative source-order protection for positional answer wording (for example, “all of the above”). This heuristic is not a semantic guarantee.
- Optional **Recall before options** in Settings: recall an answer before showing the alternatives. This reduces exposure to length cues during initial recall; it does not rewrite distractors or make their lengths equal. Mock tests keep options visible.
- Matching answer-bank chips also shuffle; rich-question keys are unchanged.

## Content boundary

An initial **33-question editorial pass** is recorded in `tools/option-revisions.json`: 32 correct choices were shortened by removing examples, exhaustive lists or teaching detail, and one contradictory EXCEPT stem was repaired using its own source explanation. Two stems changed in total. Source references, original and revised records are retained. All distractors, answer indices and full explanations remain unchanged. No new questions or medical alternatives were invented.
Shuffling fixes the source-position cue for eligible questions, **not** the length cue. These limited editorial reductions do not fix the bank-wide length bias. This structural audit does not establish medical correctness or distractor quality; a bank-wide clinical/source-checked review remains outstanding. Existing personal question edits remain available and are included in backups.
