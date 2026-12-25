#!/usr/bin/env python3
"""Reuse exact earlier actual official-reference/native lifecycle harness,
assert the new real ordinary session no-op completion receipt and scope."""
from pathlib import Path
import hashlib,json
H=Path(__file__).resolve().parent;P=H.parent;U=P/'tn10-unified-live-genesis-proof';F=U/'verify_live.py'
for row in (U/'SOURCE-SHA256.txt').read_text().splitlines():
 d,n=row.split('  ')
 if n=='verify_live.py':assert hashlib.sha256(F.read_bytes()).hexdigest()==d
s=F.read_text()
needle="  assert proof['actualNormalFrames']==258"
assert s.count(needle)==1
s=s.replace(needle,'''  local=json.load(open(P/'tn10-current-checkpoint-import-gate/oracle.json'))['local']
  expected=sha(b'KBIIBD01'+b''.join(bytes.fromhex(v)for v in [o['configured_genesis'],o['empty_utxo_root'],o['capture_pin'],o['local_proof_seal'],local['local_image_pin']]))
  assert expected=='61997578adf92d833e8fb8447d46b6fc12f7cd3e543e1dc78a447ac70529d5d1'
  assert proof['ordinaryCompletionPin']==expected and proof['ordinaryGenesisEvidenceComplete'] and proof['ordinaryCompletionScope']=='known configured reference genesis only' and proof['ordinaryTransitionCount']==4
  assert proof['ordinaryHeaderRows']==proof['ordinaryHeaderChunks']==proof['ordinaryBodyBatches']==proof['ordinaryBodyResponses']==proof['ordinaryMissingBodyCount']==0 and proof['ordinaryLocalBodyKnown']
  assert not proof['currentSynchronized'] and not proof['currentImportAllowed']
'''+needle)
# Preserve actual prior harness source identity, module resolution/isolation.
exec(compile(s,str(F),'exec'),{'__file__':str(F),'__name__':'__main__'})
