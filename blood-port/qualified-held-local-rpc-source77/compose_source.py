"""Exact source74 -> reconstructed source77 source-only overlay.
Pure map transformation; no target compiler, fixture, DB, network or runtime.
"""
from pathlib import Path,PurePosixPath
import hashlib,re,stat
H=Path(__file__).resolve().parent
BASE={'PURE':(494,'aac8de489b15564a9b784bb2d1454c09abccf6bf0a0095b5110598b7a0c3bfe0'),'NATIVE':(508,'7f2c047e42ef4460c634709033da800ef4ebebf6ab0e9a4736ef972c72a22ba3')}
REPLACE=["qualified-index/local_tip_stats_fixture.blood","rpc-parity/local_tip_stats_record.blood","archive-fixture-front/tip_stats_command.blood","native-node/unified_entry.blood"]
COMMON=REPLACE+["archive-fixture-front/tip_stats_held_mode_tests.blood"]
NATIVE=["qualified-index/local_held_rpc_native_tests.blood","archive-fixture-front/tip_stats_held_native_tests.blood"]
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
def compose(base,mode,expected_packet_manifest):
 require(mode in BASE and (len(base),sha(ledger(base)))==BASE[mode],'exact source74 parent mismatch')
 bundle=verify_manifest(expected_packet_manifest)
 extra={n:bundle['overlay/'+n]for n in COMMON}
 require(set(base)&set(extra)==set(REPLACE),'old source collision')
 if mode=='NATIVE':
  require(not(set(NATIVE)&set(base))and not(set(NATIVE)&set(extra)),'native source collision')
  for n in NATIVE:extra[n]=bundle['native-only/'+n]
 out=base|extra
 require(all(out[n]==b for n,b in base.items()if n not in REPLACE),'old source changed')
 require(ledger(out)==bundle[f'PROPOSED-{mode}-STAGE-SHA256.txt'],'final exact ledger mismatch')
 return out
