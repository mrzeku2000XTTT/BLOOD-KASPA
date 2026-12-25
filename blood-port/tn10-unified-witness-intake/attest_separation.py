#!/usr/bin/env python3
"""Independent post-run byte inspection; no response data is transferred
through this inspector to the consumer or node process."""
import sys,json,hashlib
from pathlib import Path
binary,producer_dir,receipt=map(Path,sys.argv[1:]);b=binary.read_bytes();sha=lambda a:hashlib.sha256(a).hexdigest();r=json.loads(receipt.read_text())
assert sha(b)==r['consumer_binary_sha256'];proof=[]
for f in sorted(producer_dir.glob('reply*.wire')):
 w=f.read_bytes();absent=w not in b and w.hex().encode() not in b
 assert absent,(f.name,'unexpected complete response payload in consumer binary')
 proof.append(dict(original_reply_file=f.name,bytes=len(w),sha256=sha(w),raw_and_hex_whole_reply_absent=True))
assert len(proof)==5
r['consumer_executable_separation']=proof
receipt.write_text(json.dumps(r,indent=2)+'\n')
print('PASS all five complete raw/hex reply payloads absent from actual consumer executable')
