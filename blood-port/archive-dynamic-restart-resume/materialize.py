#!/usr/bin/env python3
"""Materialize exact stored verifier receipt; never native input."""
from pathlib import Path
import argparse,base64,gzip,hashlib,json
D=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
def load():
 j=json.loads((D/'CAPTURE-PINS.json').read_text());b=(D/'ACTUAL-RESTART.json.gz.b64').read_bytes();assert sha(b)==j['compressed_sha256']and len(b)==j['compressed_bytes']
 raw=gzip.decompress(base64.b64decode(b.strip(),validate=True));assert sha(raw)==j['raw_sha256']and len(raw)==j['raw_bytes'];return raw
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--emit',type=Path,required=True);o=a.parse_args();o.emit.mkdir(parents=True,exist_ok=True);(o.emit/'ACTUAL-RESTART.json').write_bytes(load())
