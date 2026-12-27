"""Use the unchanged existing scope6 joint owner on the new actual reset-aware archival proof."""
from pathlib import Path
import argparse,hashlib,shutil,re,json
H=Path(__file__).resolve().parent;assert __debug__
p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--admission-stage',type=Path,required=True);p.add_argument('--admission-package',type=Path);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
M=a.repo.resolve()/'blood-port';A=a.admission_stage.resolve();Q=(a.admission_package or M/'archive-dynamic-locator-admission').resolve();W=a.out.resolve();J=M/'archive-dynamic-joint-replay';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def ledger(r):return ''.join(f'{sha(f)}  {f.relative_to(r)}\n' for f in sorted(r.rglob('*'))if f.is_file())
def rep(s,x,y):assert s.count(x)==1,(x,s.count(x));return s.replace(x,y)
assert sha(Q/'STAGED-SHA256.txt')=='d9b61872d43d119bbd71146fcd267d7f3e1a71de64e4c10b5e329c0789fb3542'
assert ledger(A)==(Q/'STAGED-SHA256.txt').read_text();assert sha(J/'overlay.py')=='1e1cc462d8d99bdba31125becaad98d8755033fe1b993cb3447fcf7c19938758';assert sha(J/'STAGED-SHA256.txt')=='6db44ff6dfa0ded683ab3bea4f36432dc69c931f0c9d31f19ac786a0e881ca96'
for n,expected in [('archive-sharded-state/shards.blood','df87124d5be8aea028a8d255bccca82e8f29724fb9d2577f84d1801d84df42af'),('archive-sharded-state/disk.blood','5539355488cee39a9c87f946cd4cc2c342d650dae0605a1d5bd994bec85c9870'),('archive-live-intermediate-joint-reorg/joint.blood','44d3eefa0659ea1c3193b2ddf7112c31a20bbc242bd7a58017c823761aeafd02'),('archive-dynamic-joint-replay/range.blood','d72b36cf8c1288e0c9dcf14f9724fdbea714a338edd950d375afa89393703af0'),('archive-dynamic-joint-replay/route.blood','a96bcf6fb31a275069279513e405cb17d5d97976287c4af337c448fbedaddd5b'),('archive-dynamic-joint-replay/controls.blood','64907c62731e7b7ee9075326c33618019e5254c9e1c36ca5335ce33847bc76e5')]:assert sha(M/n)==expected,n
shutil.copytree(A,W)
# Reconstruct the exact two original scope3 precursor files used by the prior
# scope6 overlay; they are temporary and not independent workspace packages.
S=W/'shards';S.mkdir();s=(M/'archive-sharded-state/shards.blood').read_text();s=rep(s,'(scope!=1&&scope!=2)||count>MAX_ROWS','(scope!=1&&scope!=2&&scope!=3)||(scope==3&&row!=206&&row!=320)||count>MAX_ROWS');old='if !check_delta(w,next){return .Err(.Root)}';s=rep(s,old,'if w.scope==3&&!((w.row==206&&next.row==320)||(w.row==320&&next.row==206)){return .Err(.Authority)}\n        '+old);(S/'shards.blood').write_text(s);shutil.copyfile(M/'archive-sharded-state/disk.blood',S/'disk.blood');assert sha(S/'shards.blood')=='794037f1c0aca889fb5825eddfcd35aa19efab94f43a3f9db22bd8551460b341'
# Invoke the frozen original overlay, substitute only the two exact prior
# reset-aware source pins and omit the irrelevant native sender mutation.
g={'__file__':str(J/'overlay.py')};src=(J/'overlay.py').read_text().split(' # Same prior on-demand validated serving process;')[0];d=W/'dynamic-receiver'
oldstage={q:h for h,q in (l.split('  ')for l in (J/'STAGED-SHA256.txt').read_text().splitlines())}
for n in ('entry.blood','package.blood'):
 pin=sha(d/n);orig={'entry.blood':'7382bb07e531fe4bc410e49e259890d50e32551f7abb6281736413fae1b1553f','package.blood':'1f8f9d636f424c5c805a4930ac62f8dc6122cb48b60d433fb17495211afb632d'}[n];src=rep(src,orig,pin)
exec(compile(src,str(J/'overlay.py'),'exec'),g);g['apply'](W);shutil.rmtree(S)
# No new store: exact six original generated scope6 source hashes, all typed
# key/value codecs, persistence and journal dependencies unchanged.
verified=[]
for name,pin in oldstage.items():
 if name.startswith(('dynamic-receiver/joint_','journal/','key/','value/','persist/')):
  assert sha(W/name)==pin,name;verified.append(name)
assert len(verified)==16
# Scope6 command retains source-bound locator review dispatch but needs no
# additional current authority. Existing package only is modified.
text=ledger(W)
assert text==(H/'STAGED-SHA256.txt').read_text()
print('Verified',len(verified),'old exact scope6 owner/codec files;',len(text.splitlines()),'new full staged source files')
