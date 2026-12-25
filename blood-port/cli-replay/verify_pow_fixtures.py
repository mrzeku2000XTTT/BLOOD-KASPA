"""Validate fixed public archived headers; never search for a nonce."""
import json,subprocess,sys
from pathlib import Path
root=Path(__file__).resolve().parents[2];exe=Path(sys.argv[1]).resolve()
v=json.loads((root/'blood-port/live-header-fixtures/fixtures/expected-vectors.json').read_text())
for d in v:
    p=subprocess.run([str(exe),'verify-pow',d['preimage_hex'],d['hash']],capture_output=True)
    assert p.returncode==(2 if d.get('rejected_incomplete_projection') else 0),(p.returncode,p.stderr)
print('PASS: five complete public headers + five rejected incomplete projected headers: native proof verification CLI.')
