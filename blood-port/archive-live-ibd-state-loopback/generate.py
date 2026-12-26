#!/usr/bin/env python3
"""Independent producer input and separately authenticated local archival complement."""
from pathlib import Path
import argparse,subprocess,sys,hashlib,shutil,json
D=Path(__file__).resolve().parent;P=D.parent;sys.dont_write_bytecode=True
a=argparse.ArgumentParser();a.add_argument('--emit',type=Path,required=True);o=a.parse_args();o.emit.mkdir(parents=True,exist_ok=True)
subprocess.run([sys.executable,str(P/'archive-complete-ibd-loopback/generate.py'),'--emit',str(o.emit)],check=True,timeout=780)
c=o.emit/'local-oracle';subprocess.run([sys.executable,str(P/'archive-ibd-proof-backed-replay/generate.py'),'--check','--emit',str(c)],check=True,timeout=780)
f=c/'local-complement.bin';assert hashlib.sha256(f.read_bytes()).hexdigest()=='2b5816b78cf59d318aefc18ecdc9e1e9e7ac23b0dc3570afd5a351d164f0b9c4'
shutil.move(f,o.emit/'local-complement.bin');shutil.rmtree(c)
print('Independent exact local original complement plus producer-only response source; no combined wire receipt input to native client',flush=True)
