"""Exact source78 -> source79 source-only overlay.
Pure map transformation; no target compiler, fixture, DB, network or runtime.
"""
from pathlib import Path,PurePosixPath
import hashlib,re,stat
H=Path(__file__).resolve().parent
BASE={'PURE':(497,'507b7576d06071aebc844cc67fd2adc7603ba31771b2731316b645022b62e480'),'NATIVE':(515,'c48ef7ec7f639970a2f38044fabc5a59ad57117ca1e02e5264f6a534ed44f885')}
REPLACE="qualified-index/rpc_existing.blood"
COMMON=[REPLACE]+["qualified-index/rpc_legacy_zero_scope_tests.blood"]
NATIVE=["qualified-index/rpc_legacy_zero_expected.blood","qualified-index/rpc_legacy_zero_native_tests.blood"]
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
 require(mode in BASE and (len(base),sha(ledger(base)))==BASE[mode],'exact source78 parent mismatch')
 bundle=verify_manifest(expected_packet_manifest)
 extra={p:bundle['overlay/'+p]for p in COMMON}
 if mode=='NATIVE':extra.update({p:bundle['native-only/'+p]for p in NATIVE})
 require(set(base)&set(extra)=={REPLACE},'old source collision')
 old=base[REPLACE];new=extra[REPLACE]
 p0=b"let seen=false;let conf=false;let boolfield";p1=b"let seen=false;let saw_confirmation=false;let conf=false;let boolfield"
 q0=b"else if r.field==1029&&k.n==24{if conf{return .None};conf=true}";q1=b"else if r.field==1029&&k.n==24{if saw_confirmation{return .None};saw_confirmation=true;conf=v.n>0}"
 require(old.count(p0)==old.count(q0)==new.count(p1)==new.count(q1)==1,'exact parser splice')
 require(new.replace(p1,p0,1).replace(q1,q0,1)==old,'nonparser source changed')
 out=base|extra
 require(all(out[n]==b for n,b in base.items()if n!=REPLACE),'old source changed')
 require(ledger(out)==bundle[f'PROPOSED-{mode}-STAGE-SHA256.txt'],'final exact ledger mismatch')
 return out
