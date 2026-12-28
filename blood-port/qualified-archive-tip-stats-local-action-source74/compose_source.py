"""Exact source-only source72 -> dedicated local stats action overlay."""
from pathlib import Path,PurePosixPath
import hashlib,re,stat,runpy
H=Path(__file__).resolve().parent
BASE={'PURE':(490,'4f0741857bdad2d1bca8cd89e2f1ebce51cb24f08afb92713686a6fae13da0ea'),
      'NATIVE':(502,'81a5719038b89b6a117aa26c37fc0691b3b40e084b88b4e038e9b475723f9912')}
REPLACE='native-node/unified_entry.blood'
COMMON=['qualified-index/local_tip_stats_fixture.blood','rpc-parity/local_tip_stats_record.blood','archive-fixture-front/tip_stats_command.blood','archive-fixture-front/tip_stats_command_tests.blood',REPLACE]
NATIVE=['archive-fixture-front/tip_stats_front_expected.blood','archive-fixture-front/tip_stats_local_native_tests.blood']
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
def compose(base,mode,expected72):
 require(mode in BASE and (len(base),sha(ledger(base)))==BASE[mode],'exact source72 parent mismatch')
 extra={n:read(H,'overlay/'+n)for n in COMMON}
 require(set(base)&set(extra)=={REPLACE},'old source collision')
 before=base[REPLACE];new=extra[REPLACE]
 branch=b'  if std.sys.Env.arg(0)==.Some("--offline-archive-fixture-tip-stats"){\n   return kaspa.archive_fixture_rpc.tip_stats_command()\n  }\n'
 help_add=b'\\n--offline-archive-fixture-tip-stats <absolute-archive-dir> <read-pin> <one-framed-request-file> --custom450-tip-stats-only (read-only archival selected tip; no current state)'
 require(new.count(branch)==new.count(help_add)==1 and new.replace(branch,b'',1).replace(help_add,b'',1)==before,'unified entry changed beyond exact additive branch/help')
 generated=runpy.run_path(str(H/'derive_front_expected.py'))['derive'](expected72)
 require(generated==read(H,'native-only/'+NATIVE[0]),'expected public model differs')
 if mode=='NATIVE':
  require(not(set(NATIVE)&set(base))and not(set(NATIVE)&set(extra)),'native source collision')
  extra[NATIVE[0]]=generated;extra[NATIVE[1]]=read(H,'native-only/'+NATIVE[1])
 out=base|extra
 require(all(out[n]==b for n,b in base.items()if n!=REPLACE),'old source changed')
 require(ledger(out)==read(H,f'PROPOSED-{mode}-STAGE-SHA256.txt'),'final exact ledger mismatch')
 return out
