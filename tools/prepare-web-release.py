#!/usr/bin/env python3
"""Package the offline web update; never include a stale APK or signing material."""
import hashlib
import json
from pathlib import Path
import zipfile

root = Path(__file__).resolve().parent.parent
files = {
    'index.html': root / 'index.html',
    'RELEASE-STATUS.md': root / 'tools/RELEASE-STATUS.md',
    'OPTION-AUDIT.md': root / 'tools/OPTION-AUDIT.md',
    'option-revisions.json': root / 'tools/option-revisions.json',
}
html = files['index.html'].read_text()
embedded = html.split('<script id="bankData" type="application/json">', 1)[1].split('</script>', 1)[0]
assert json.loads(embedded) == json.loads((root / 'tools/bank.json').read_text()), 'Reassemble first'
checksums = ''.join(f'{hashlib.sha256(path.read_bytes()).hexdigest()}  {name}\n' for name, path in files.items())
output = root / 'PULSE-MBBS-web-update.zip'
with zipfile.ZipFile(output, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
    for name, path in files.items():
        archive.write(path, name)
    archive.writestr('SHA256SUMS.txt', checksums)
with zipfile.ZipFile(output) as archive:
    assert archive.testzip() is None
    assert not any(name.endswith(('.apk', '.p12')) for name in archive.namelist())
print(f'{output.name}: {output.stat().st_size:,} bytes; offline HTML + audit + release status; NO APK')
print(checksums, end='')
