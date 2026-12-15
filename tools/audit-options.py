#!/usr/bin/env python3
"""Reproducible structural/cue audit. Read-only; not a medical correctness review.
Usage: python3 tools/audit-options.py > tools/OPTION-AUDIT.md
"""
import json
from collections import Counter
from pathlib import Path

bank = json.loads((Path(__file__).parent / 'bank.json').read_text())
rows = []
errors = []
for sid, subject in bank.items():
    dist, n, longest, unique = Counter(), 0, 0, 0
    for qi, q in enumerate(subject['q']):
        if len(q) > 7 and isinstance(q[7], dict) and q[7].get('t') in ('fill', 'match'):
            continue
        opts, ans = q[1:3]
        if not isinstance(opts, list) or not opts or type(ans) is not int or not 0 <= ans < len(opts):
            errors.append(f'{sid}#{qi}: invalid MCQ options/key')
            continue
        n += 1
        dist[ans] += 1
        lengths = [len(str(o)) for o in opts]
        if lengths[ans] == max(lengths):
            longest += 1
            unique += lengths.count(lengths[ans]) == 1
    rows.append((sid, n, dist, longest, unique))

def pct(k, n):
    return f'{100*k/n:.1f}%' if n else '—'

total = sum(r[1] for r in rows)
first = sum(r[2][0] for r in rows)
longest = sum(r[3] for r in rows)
unique = sum(r[4] for r in rows)
print('# Option-cue audit\n')
print('Read-only audit of `tools/bank.json`, 2026-12-15. Re-run with `python3 tools/audit-options.py`.\n')
print(f'- MCQs: **{total:,}** (fill/matching excluded).')
print(f'- Correct answer first: **{first:,} / {total:,} ({pct(first,total)})**.')
print(f'- Correct answer is a longest option, including ties: **{longest:,} ({pct(longest,total)})**.')
print(f'- Correct answer is uniquely longest: **{unique:,} ({pct(unique,total)})**.')
print('- Length is measured in stored text characters, not rendered line count.')
print(f'- Invalid MCQ option/key structures: **{len(errors)}**.\n')
print('| Subject | MCQs | Correct first | Correct longest (ties included) | Uniquely longest |')
print('|---|---:|---:|---:|---:|')
for sid, n, dist, longest, unique in rows:
    print(f'| {sid} | {n:,} | {pct(dist[0], n)} | {pct(longest,n)} | {pct(unique,n)} |')
print('\n## Implemented mitigations\n')
print('- Default Fisher–Yates display-order shuffle, with original indices used for scoring, snapshots and review. Saved question layouts stay stable across redraws, reloads and preference changes.')
print('- Conservative source-order protection for positional answer wording (for example, “all of the above”). This heuristic is not a semantic guarantee.')
print('- Optional **Recall before options** in Settings: recall an answer before showing the alternatives. This reduces exposure to length cues during initial recall; it does not rewrite distractors or make their lengths equal. Mock tests keep options visible.')
print('- Matching answer-bank chips also shuffle; rich-question keys are unchanged.\n')
print('## Content boundary\n')
print('An initial **33-question editorial pass** is recorded in `tools/option-revisions.json`: 32 correct choices were shortened by removing examples, exhaustive lists or teaching detail, and one contradictory EXCEPT stem was repaired using its own source explanation. Two stems changed in total. Source references, original and revised records are retained. All distractors, answer indices and full explanations remain unchanged. No new questions or medical alternatives were invented.')
print('Shuffling fixes the source-position cue for eligible questions, **not** the length cue. These limited editorial reductions do not fix the bank-wide length bias. This structural audit does not establish medical correctness or distractor quality; a bank-wide clinical/source-checked review remains outstanding. Existing personal question edits remain available and are included in backups.')
if errors:
    print('\n## Invalid records\n')
    print('\n'.join('- ' + e for e in errors))
    raise SystemExit(1)
