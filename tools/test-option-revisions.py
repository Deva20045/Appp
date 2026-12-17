#!/usr/bin/env python3
"""Validate the narrow editorial patch and reconstruct the unchanged baseline bank."""
import copy
import hashlib
import json
from pathlib import Path

root = Path(__file__).resolve().parent
manifest = json.loads((root / 'option-revisions.json').read_text())
raw = (root / 'bank.json').read_bytes()
bank = json.loads(raw)
original = copy.deepcopy(bank)
gyne_manifest = json.loads((root / 'gyne-question-revisions.json').read_text())
assert hashlib.sha256(raw).hexdigest() == gyne_manifest['revised_bank_sha256']
assert gyne_manifest['counts']['gyne_questions_before'] == gyne_manifest['counts']['gyne_questions_after'] == len(bank['gyne']['q']) == 4947
for record in gyne_manifest['changes']:
    i = record['index']
    assert bank['gyne']['q'][i][0] == record['after']
    original['gyne']['q'][i][0] = record['before']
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
# Reversing these exact 33 patches must yield the original whole-bank hash.
reconstructed = json.dumps(original, ensure_ascii=False, separators=(',', ':')).encode()
assert hashlib.sha256(reconstructed).hexdigest() == manifest['baseline_bank_sha256'], 'Unrecorded bank changes'
assert sum(len(s['q']) for s in bank.values()) == 49709
assert sum(len(s['u']) for s in bank.values()) == 4800
html = (root.parent / 'index.html').read_text()
embedded = html.split('<script id="bankData" type="application/json">', 1)[1].split('</script>', 1)[0]
assert json.loads(embedded) == bank, 'Reassemble index.html after bank edits'
print(f'PASS 33 source-recorded revisions, {shortened} shorter choices, {stem_changes} stem repairs')
print(f'PASS answer text characters: {before_chars} -> {after_chars}; longest-correct in revised set: {before_longest} -> {after_longest}')
print('PASS unchanged distractors/keys/explanations, exact baseline reconstruction, counts and assembled bank')
