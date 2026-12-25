#!/usr/bin/env python3
"""Actual isolated known-genesis writer, fresh reopen, unchanged existing
native finalized24 files. Partial pair injected as exact interrupted setup
shape (simulation only), plus corrupt pair, neither adopted nor overwritten.
"""
import hashlib,json,stat,subprocess,shutil,sys
from pathlib import Path
H=Path(__file__).resolve().parent;P=H.parent;sha=lambda b:hashlib.sha256(b).hexdigest()
exe=Path(sys.argv[1]).resolve();src=Path(sys.argv[2]).resolve();d=Path(sys.argv[3]).resolve();d.mkdir(exist_ok=False);base=d/'source';base.mkdir();prefix=base/'node'
prior=json.loads((P/'tn10-unified-capture24-runtime/VERIFICATION.json').read_text());oracle=json.loads((H/'oracle.json').read_text())
files={}
for p in sorted(src.parent.glob(src.name+'-*')):
 assert stat.S_ISREG(p.lstat().st_mode);n='node'+p.name[len(src.name):];shutil.copyfile(p,base/n);files[n]=sha(p.read_bytes())
assert len(files)==70 and files==prior['files']
def check_source():
 assert {f.name:sha(f.read_bytes())for f in base.iterdir()}==files
 assert {p.name:sha(p.read_bytes())for p in src.parent.glob(src.name+'-*')if p.is_file()}==files

def pair(p):return Path(str(p)+'-genesis-lab-state'),Path(str(p)+'-genesis-lab-wal')
def read_pair(p):return {f.name:sha(f.read_bytes())for f in pair(p)if f.exists()}
def run(mode,p,want):
 r=subprocess.run([str(exe),mode,str(prefix),str(p)],capture_output=True,text=True,timeout=420)
 assert r.returncode==0 and r.stdout.strip()==want,(mode,r.returncode,r.stdout,r.stderr)
 check_source();print('PASS',mode,want,flush=True)
check_source();lab=d/'verified';want='GENESIS_LAB_STATE_EXACT_CURRENT_IMPORT_REFUSED'
run('init',lab,want);cp,wal=pair(lab);assert cp.read_bytes().hex()==oracle['image_hex']and wal.read_bytes().hex()==oracle['wal_hex']
original=read_pair(lab)
# Fresh process only read, exact idempotent init resolves existing pair.
run('reopen',lab,want);assert read_pair(lab)==original
run('init',lab,want);assert read_pair(lab)==original
partial=d/'partial';pc,pw=pair(partial);shutil.copyfile(cp,pc);before=read_pair(partial);assert len(before)==1
run('partial',partial,'GENESIS_LAB_PARTIAL_REFUSED');assert read_pair(partial)==before and not pw.exists()
corrupt=d/'corrupt';cc,cw=pair(corrupt);shutil.copyfile(cp,cc);v=bytearray(wal.read_bytes());v[-1]^=1;cw.write_bytes(v);before=read_pair(corrupt)
run('corrupt',corrupt,'GENESIS_LAB_CORRUPT_REFUSED');assert read_pair(corrupt)==before
run('reopen',lab,want);assert read_pair(lab)==original
check_source()
r=dict(scope='Actual native exact known-genesis isolated journal pair only, no current state writes or live authority.',source_files_unchanged=len(files),source_file_aggregate=sha(b''.join(k.encode()+b'\0'+bytes.fromhex(v)for k,v in sorted(files.items()))),checkpoint_sha256=oracle['image_pin'],wal_sha256=oracle['wal_pin'],receipt_sha256=oracle['receipt_pin'],binary_sha256=sha(exe.read_bytes()),native_processes=6,partial_setup_simulated=True,corrupt_pair_refused=True,exact_reopen=True,current_import_refused=True)
(d/'verification.json').write_text(json.dumps(r,indent=2,sort_keys=True)+'\n');print('PASS existing configured genesis lab pair, exact native durable reopen, current import refused, 70 original current files untouched',r,flush=True)
