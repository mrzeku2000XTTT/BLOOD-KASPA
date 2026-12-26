#!/usr/bin/env python3
"""Decode repository-safe compressed evidence. Never consumed by native role."""
from pathlib import Path
import argparse,base64,gzip,hashlib,json
D=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
def compressed(raw):return base64.b64encode(gzip.compress(raw,compresslevel=9,mtime=0))+b'\n'
def load(name):
 assert name in ('FIXTURES','ACTUAL-RECONNECT')
 b=(D/(name+'.json.gz.b64')).read_bytes();raw=gzip.decompress(base64.b64decode(b.strip(),validate=True));assert compressed(raw)==b
 if (D/'CAPTURE-PINS.json').exists():
  row=json.loads((D/'CAPTURE-PINS.json').read_text())[name];assert sha(raw)==row['raw_sha256']and len(raw)==row['raw_bytes']and sha(b)==row['compressed_sha256']
 return raw
def main():
 a=argparse.ArgumentParser();a.add_argument('--emit',type=Path,required=True);o=a.parse_args();o.emit.mkdir(parents=True,exist_ok=True)
 for name in ('FIXTURES','ACTUAL-RECONNECT'):(o.emit/(name+'.json')).write_bytes(load(name))
if __name__=='__main__':main()
