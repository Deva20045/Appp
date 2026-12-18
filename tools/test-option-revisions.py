#!/usr/bin/env python3
"""Validate the recorded editorial overlays and reconstruct the unchanged baseline bank.

Chain: pristine baseline -> option-revisions.json -> gyne-question-revisions.json
       -> obg-question-revisions.json -> current tools/bank.json
"""
import copy
import hashlib
import json
from pathlib import Path

root = Path(__file__).resolve().parent
manifest = json.loads((root / 'option-revisions.json').read_text())
raw = (root / 'bank.json').read_bytes()
bank = json.loads(raw)
original = copy.deepcopy(bank)

# --- top of the chain: the obg overlay must be exactly what produced this bank ---
obg_manifest = json.loads((root / 'obg-question-revisions.json').read_text())
assert hashlib.sha256(raw).hexdigest() == obg_manifest['revised_bank_sha256'], \
    'bank.json does not match the recorded obg revision (re-run tools/reframe_obg_questions.py)'
assert obg_manifest['counts']['obg_questions_before'] \
    == obg_manifest['counts']['obg_questions_after'] \
    == len(bank['obg']['q']) == 2710
obg_rotation = obg_text = 0
for record in obg_manifest['changes']:
    i = record['index']
    before = list(bank['obg']['q'][i])
    if 'rotate_by' in record and 'options_before' not in record:
        k = record['rotate_by']
        n = len(before[1])
        # current options are the recorded baseline rotated left by k; undo right
        before[1] = before[1][-k:] + before[1][:-k]
        before[2] = (before[2] + k) % n
        obg_rotation += 1
    else:
        if 'stem_before' in record:
            before[0] = record['stem_before']
        if 'options_before' in record:
            before[1] = record['options_before']
        if 'ans_before' in record:
            before[2] = record['ans_before']
        assert before[0] != bank['obg']['q'][i][0] or before[1] != bank['obg']['q'][i][1], \
            f'obg record #{i} changes nothing'
        obg_text += 1
    original['obg']['q'][i] = before
assert hashlib.sha256(
    json.dumps(original, ensure_ascii=False, separators=(',', ':')).encode()
).hexdigest() == obg_manifest['baseline_bank_sha256'], 'Obg changes not fully recorded'

# --- next link: the obg baseline must be the revised gyne bank ---
gyne_manifest = json.loads((root / 'gyne-question-revisions.json').read_text())
assert obg_manifest['baseline_bank_sha256'] == gyne_manifest['revised_bank_sha256']
assert gyne_manifest['counts']['gyne_questions_before'] == gyne_manifest['counts']['gyne_questions_after'] == len(bank['gyne']['q']) == 4947
for record in gyne_manifest['changes']:
    i = record['index']
    assert bank['gyne']['q'][i][0] == record['after']
    original['gyne']['q'][i][0] = record['before']

# --- narrow option-revision patch on top of the pristine baseline ---
seen = set()
shortened = stem_changes = before_longest = after_longest = 0
before_chars = after_chars = 0
for record in manifest['changes']:
    key = record['key']
    assert key not in seen
    seen.add(key)
    sid, qi = key.split('#')
    qi = int(qi)
    before, after = record['before'], record['after']
    assert bank[sid]['q'][qi] == after, key
    assert record['source'] == sid and sid in manifest['sources']
    assert record['source_question_id'] is not None
    assert before[2:] == after[2:], 'Key, explanation and metadata must stay unchanged: ' + key
    ans = before[2]
    assert len(before[1]) == len(after[1])
    for i in range(len(before[1])):
        if i != ans:
            assert before[1][i] == after[1][i], 'Distractor changed: ' + key
    assert len(set(o.casefold().strip() for o in after[1])) == len(after[1]), key
    assert all(isinstance(o, str) and o.strip() for o in after[1])
    if before[1] != after[1]:
        assert len(after[1][ans]) < len(before[1][ans]), key
        shortened += 1
    stem_changes += before[0] != after[0]
    before_longest += len(before[1][ans]) == max(map(len, before[1]))
    after_longest += len(after[1][ans]) == max(map(len, after[1]))
    before_chars += len(before[1][ans])
    after_chars += len(after[1][ans])
    original[sid]['q'][qi] = before
assert len(seen) == 33
assert shortened == 32
assert stem_changes == 2
assert 'EXCEPT' not in bank['ortho']['q'][2950][0]
# Reversing all three recorded overlays must yield the original whole-bank hash.
reconstructed = json.dumps(original, ensure_ascii=False, separators=(',', ':')).encode()
assert hashlib.sha256(reconstructed).hexdigest() == manifest['baseline_bank_sha256'], 'Unrecorded bank changes'
assert sum(len(s['q']) for s in bank.values()) == 49709
assert sum(len(s['u']) for s in bank.values()) == 4800
html = (root.parent / 'index.html').read_text()
embedded = html.split('<script id="bankData" type="application/json">', 1)[1].split('</script>', 1)[0]
assert json.loads(embedded) == bank, 'Reassemble index.html after bank edits'
print(f'PASS obg overlay: {len(obg_manifest["changes"])} recorded changes '
      f'({obg_text} text, {obg_rotation} rotation), exact obg baseline reconstruction')
print(f'PASS 33 source-recorded revisions, {shortened} shorter choices, {stem_changes} stem repairs')
print(f'PASS answer text characters: {before_chars} -> {after_chars}; longest-correct in revised set: {before_longest} -> {after_longest}')
print('PASS unchanged distractors/keys/explanations, exact baseline reconstruction, counts and assembled bank')
