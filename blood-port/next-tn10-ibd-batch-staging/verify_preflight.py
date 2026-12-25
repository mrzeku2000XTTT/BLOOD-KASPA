#!/usr/bin/env python3
"""Independent previous executable per-member check, not a new batch run."""
import argparse,json,hashlib,shutil,tempfile,subprocess,zlib
from pathlib import Path
h=lambda b:hashlib.sha256(b).hexdigest()
le=lambda n,w=8:int(n).to_bytes(w,'little')
def run(exe,source,cap):
 b=source/'blood-port';assert h(exe.read_bytes())=='dc9b1deb0eaf8ef1997bcae5582aeb752bc1dccad6e11c46db456216033ad68d'
 m=json.loads((b/'tn10-public-capture24-adapter/fixture-manifest.json').read_text());r=json.loads((cap/'receipt.json').read_text());assert r['source_manifest_sha256']==h((b/'tn10-public-capture24-adapter/fixture-manifest.json').read_bytes())=='124ab3892e7152b8487da46ff45248264e6f9f65980ececbf05f5c84c5b9ef47'
 prior=r['files'];g=m['generations'][-1];life=r['final']['native']['lifecycleDigest'];roster=cap/'split/consumer/expanded24.roster';rp=m['files']['expanded24.roster']['sha256'];assert h(roster.read_bytes())==rp
 state=lambda w:{x.name:h(x.read_bytes())for x in w.glob('node-*')if x.is_file()};assert state(cap)==prior and len(prior)==70
 genesis=bytes.fromhex(r['final']['native']['genesis']);zero=bytes(8);rows={b'\x14'+zero:genesis,b'\x15'+genesis:zero,b'\x16':zero,b'\x1c\x01':b'KB10COMMITREVIEW'+genesis}
 cp=b'KBP10DB!\x01'+le(0)+le(len(rows),4)+b''.join(le(len(k),2)+le(len(v),4)+k+v for k,v in sorted(rows.items()));cs=le(zlib.crc32(cp),4);cp+=cs;wal=b'KBPWAL01'+le(0)+cs;wal+=le(zlib.crc32(wal),4)
 assert h(cp)=='3b2169a0b13e81d7cfcce9b4cc27a8dc8c3f5c92dbcdd062f751de11fbd44192' and h(wal)=='08c894aa96b011aa5893bca5e0a221c2a08d1daca1ffdade9a11c7f23cdab9f1'
 with tempfile.TemporaryDirectory(prefix='tn10-ibd-batch-prior-gate-')as tmp:
  w=Path(tmp)
  for x in cap.glob('node-*'):
   if x.is_file():shutil.copyfile(x,w/x.name)
  cpfile=w/'cp';walfile=w/'wal';cpfile.write_bytes(cp);walfile.write_bytes(wal);frozen=state(w);out=[]
  for e in sorted(m['pairs'],key=lambda x:x['row']):
   z=subprocess.run([str(exe),'--offline-acquire',str(w/'node'),str(roster),rp,'commit-prepare',e['id'],g['generation'],g['catalog'],life,str(cpfile),str(walfile)],capture_output=True,text=True,timeout=420)
   assert z.returncode==0,(e,z.stderr,z.stdout);x=json.loads(z.stdout);assert x['bodyIsolated'] and x['candidate']==e['id'] and x['bodyRoot']==e['body_root'] and not x['planIssued'] and not x['stateWritten'] and state(w)==frozen and state(cap)==prior and cpfile.read_bytes()==cp and walfile.read_bytes()==wal
   out.append(dict(ordinal=e['row'],id=e['id'],selected=x['selected'],declaredRoot=x['declaredRoot'],bodyRoot=x['bodyRoot'],bodyDigest=x['bodyDigest'],blocker=x['blocker'],localKnown=False));print(out[-1],flush=True)
 return dict(scope='Five actual prior individual candidate gate receipts, NOT new batch executable result',prior_binary_sha256=h(exe.read_bytes()),no_write_files=70,entries=out,plan_issued=False,state_written=False)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('binary',type=Path);p.add_argument('source',type=Path);p.add_argument('capture',type=Path);p.add_argument('--receipt',type=Path,required=True);a=p.parse_args();a.receipt.write_text(json.dumps(run(a.binary,a.source,a.capture),indent=2)+'\n')
