"""Exact source77 -> source78 source-only overlay.
Pure map transformation; no target compiler, fixture, DB, network or runtime.
"""
from pathlib import Path,PurePosixPath
import hashlib,re,stat,runpy
H=Path(__file__).resolve().parent
BASE={'PURE':(495,'db504953241c06c00a37a6ce4b87b4b608971cf5a0ce5327796a71698e904285'),'NATIVE':(511,'19e53f0d28f20af3bdedae73ba52af2bb0640476084a1ab4a8bf5f1c7b3a6b56')}
COMMON=["qualified-index/lease_chain_v2_rpc.blood","qualified-index/lease_chain_v2_scope_tests.blood"]
NATIVE=["qualified-index/lease_chain_v2_expected.blood","qualified-index/lease_chain_v2_native_tests.blood"]
def sha(b):return hashlib.sha256(b).hexdigest()
def require(ok,msg):
 if not ok:raise ValueError(msg)
def read(root,name):
 q=PurePosixPath(name)
 require(q.parts and not q.is_absolute()and '..'not in q.parts and str(q)==name and '\\'not in name,'bad path')
 p=Path(root);require(stat.S_ISDIR(p.lstat().st_mode),'bad root')
 for x in q.parts:
  p=p/x;require(not stat.S_ISLNK(p.lstat().st_mode),'symlink source')
 require(stat.S_ISREG(p.lstat().st_mode),'nonregular source')
 return p.read_bytes()
def ledger(d):return ''.join(f'{sha(b)}  {n}\n'for n,b in sorted(d.items())).encode()
def verify_manifest(pin):
 raw=read(H,'PACKAGE-SHA256.txt');require(sha(raw)==pin,'packet manifest mismatch')
 files={}
 for ln in raw.decode().splitlines():
  h,n=ln.split('  ',1);require(re.fullmatch('[a-f0-9]{64}',h)and n not in files and n!='PACKAGE-SHA256.txt','bad ledger')
  b=read(H,n);require(sha(b)==h,'source mismatch '+n);files[n]=b
 require(ledger(files)==raw,'noncanonical manifest')
 actual=set()
 for p in H.rglob('*'):
  st=p.lstat().st_mode;require(stat.S_ISREG(st)or stat.S_ISDIR(st),'unsafe entry')
  if stat.S_ISREG(st):actual.add(p.relative_to(H).as_posix())
 require(actual==set(files)|{'PACKAGE-SHA256.txt'},'packet roster')
 return files
def compose(base,mode,expected_packet_manifest,prior_public_receipt):
 require(mode in BASE and (len(base),sha(ledger(base)))==BASE[mode],'exact source77 parent mismatch')
 bundle=verify_manifest(expected_packet_manifest)
 expected=runpy.run_path(str(H/'derive_expected.py'))['derive'](prior_public_receipt)
 require(all(bundle[k]==v for k,v in expected.items()),'prior public expected table mismatch')
 extra={p:bundle['overlay/'+p]for p in COMMON}
 if mode=='NATIVE':
  extra.update({p:bundle['native-only/'+p]for p in NATIVE})
 require(not(set(base)&set(extra)),'old source collision')
 out=base|extra
 require(all(out[n]==b for n,b in base.items()),'old source changed')
 require(ledger(out)==bundle[f'PROPOSED-{mode}-STAGE-SHA256.txt'],'final exact ledger mismatch')
 return out
