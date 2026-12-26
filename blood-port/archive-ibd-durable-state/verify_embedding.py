#!/usr/bin/env python3
"""Check exact prior actual raw receipt; no complete received body in binary."""
from pathlib import Path
import hashlib,sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'archive-ibd-proof-backed-replay'))
from pack_transcript import pack,sha
exe,receipt,transcript=map(Path,sys.argv[1:]);packed,events,meta=pack(receipt)
assert packed==transcript.read_bytes()
assert meta['actual_transport_receipt_sha256']=='3e5280881371b4432bbdd643cdaaf43d94f470595d72fb7dc644120ae1749502'
assert meta['transcript_sha256']=='bd151aa50759b29af5e7bc612bcc86d8e58b7b0a775d2a133758edad5ba761fa'
wires=[raw for d,f,req,res,raw,payload in events if d=='recv'and f==57]
binary=exe.read_bytes()
assert len(wires)==115 and all(len(w)>64 for w in wires)
assert not any(w in binary or w.hex().encode() in binary for w in wires)
print('PASS exact actual packed139 events, 115 received complete body envelopes absent executable raw/hex.')
