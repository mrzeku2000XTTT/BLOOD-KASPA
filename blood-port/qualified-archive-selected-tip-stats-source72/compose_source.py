"""Source-only exact source68 -> one Grok188 test -> selected-tip stats."""
from pathlib import Path, PurePosixPath
import hashlib,runpy,re,stat
H=Path(__file__).resolve().parent
BASE={'PURE':(488,'47522a8f5211baddf284542131433bb403aa92754629d738d85bb861ef6cca0a'),
      'NATIVE':(498,'03872ccc44d25259591712dced7aba7ea9df8f2c226dc3ef36eac975a28aa56b')}
INTER={'PURE':(489,'e0ce1bf9fa2cc55ec4bda7a3deeefc3a6457d0b6a26a76696b799fc463c5a655'),
       'NATIVE':(499,'c566a795951bc869fc325bbf1236c95fa6d8c8e78a70380286fcc1c0f99f9bfe')}
KEY='rpc-parity/notify_prepare_reduced_tests.blood'
TEST='4844bc51b09ad01dce6b3bf71320deeb918b43913dfc8a0e2c1b91fe54cb60ae'
def sha(b):return hashlib.sha256(b).hexdigest()
def require(ok,msg):
 if not ok:raise ValueError(msg)
def read(root,name):
 q=PurePosixPath(name)
 require(q.parts and not q.is_absolute() and '..'not in q.parts and str(q)==name and '\\'not in name,'unsafe relative source path')
 p=Path(root);require(stat.S_ISDIR(p.lstat().st_mode),'invalid root')
 for n in q.parts:
  p=p/n;require(not stat.S_ISLNK(p.lstat().st_mode),'symlink source')
 require(stat.S_ISREG(p.lstat().st_mode),'not a regular source')
 return p.read_bytes()
def ledger(m):return ''.join(f'{sha(b)}  {n}\n' for n,b in sorted(m.items())).encode()
def verify_manifest(expected):
 raw=read(H,'PACKAGE-SHA256.txt');require(sha(raw)==expected,'packet manifest mismatch')
 files={}
 for ln in raw.decode().splitlines():
  h,n=ln.split('  ',1)
  require(re.fullmatch('[a-f0-9]{64}',h) and n not in files and n!='PACKAGE-SHA256.txt','invalid manifest row')
  b=read(H,n);require(sha(b)==h,'packet file mismatch '+n);files[n]=b
 require(ledger(files)==raw,'noncanonical manifest')
 actual=set()
 for p in H.rglob('*'):
  s=p.lstat().st_mode
  require(stat.S_ISDIR(s) or stat.S_ISREG(s),'unsafe packet entry')
  if stat.S_ISREG(s):actual.add(p.relative_to(H).as_posix())
 require(actual==set(files)|{'PACKAGE-SHA256.txt'},'packet roster differs')
 return files
def compose(base,mode,context,prior,messages,proto):
 """Only an already exact source68 map; no archive database or stage writes.
 Caller authenticates this entire packet before use. No contributor script.
 """
 require(mode in BASE and (len(base),sha(ledger(base)))==BASE[mode],'exact source68 parent mismatch')
 test=read(H,'overlay/'+KEY)
 require(sha(test)==TEST and KEY not in base,'Grok188 exact single test mismatch')
 require(not any(b'vm archive prepare refuses original all-scope and block-added start from reduced'in v for k,v in base.items()if k.endswith('.blood')),'duplicate test body')
 middle=base|{KEY:test}
 expected=read(H,f'INTERMEDIATE-TEST-{mode}-STAGE-SHA256.txt')
 require(ledger(middle)==expected and (len(middle),sha(expected))==INTER[mode],'exact source71 intermediate mismatch')
 gen,models=runpy.run_path(str(H/'derive_public_expected.py'))['derive'](context,prior,messages,proto,base['qualified-index/rpc_existing.blood'])
 require(gen==read(H,'native-only/qualified-index/lease_tip_stats_expected.blood'),'expected source fixture mismatch')
 add={'qualified-index/lease_tip_stats_rpc.blood':read(H,'overlay/qualified-index/lease_tip_stats_rpc.blood')}
 if mode=='NATIVE':
  add['qualified-index/lease_tip_stats_expected.blood']=gen
  add['qualified-index/lease_tip_stats_tests.blood']=read(H,'native-only/qualified-index/lease_tip_stats_tests.blood')
 require(not (set(middle)&set(add)),'unexpected source replacement')
 new=middle|add
 require(all(new[k]==v for k,v in base.items()),'old source changed')
 require(ledger(new)==read(H,f'PROPOSED-{mode}-STAGE-SHA256.txt'),'exact final stage mismatch')
 return new,models
