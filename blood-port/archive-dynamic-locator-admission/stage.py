"""Compose verified source-bound locator receiver and exact existing original archive admission."""
from pathlib import Path
import argparse,hashlib,shutil,json,re
H=Path(__file__).resolve().parent
assert __debug__
p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--locator-stage',type=Path,required=True);p.add_argument('--locator-package',type=Path);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
M=a.repo.resolve()/'blood-port';C=a.locator_stage.resolve();Q=(a.locator_package or M/'archive-dynamic-locator-resume').resolve();W=a.out.resolve()
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def tree(r):return ''.join(f'{sha(f)}  {f.relative_to(r)}\n'for f in sorted(r.rglob('*'))if f.is_file())
assert sha(Q/'STAGED-SHA256.txt')=="9276ab8b127fe1fb75de037e3d468366a2fd4e13379695748bbc82a7ab92d43e"
assert tree(C)==(Q/'STAGED-SHA256.txt').read_text()
shutil.copytree(C,W);members=json.loads(re.search(r'members:\s*(\[.*?\])',(W/'workspace.blood').read_text(),re.S).group(1))
pkgname=lambda s:re.search(r'name:\s*"([^"\n]+)"',s).group(1)
existing={pkgname((W/d/'package.blood').read_text()):d for d in members}
repo_paths={};pin={}
for q in sorted(M.glob('*/package.blood')):
 n=pkgname(q.read_text());repo_paths.setdefault(n,[]).append(q.parent)
def exact(q):pin[str(q.relative_to(M))]=sha(q);return q
aliases={'blood_kaspa_tx_hash_lab':'kaspa_txcodec','kaspa_public_pow_validation':'kaspa_pow'}
def add(n):
 n=aliases.get(n,n)
 if n in existing:return
 candidates=repo_paths[n];assert len(candidates)==1,(n,candidates)
 d=candidates[0];folder=d.name;assert folder not in members
 s=exact(d/'package.blood').read_text();members.append(folder);existing[n]=folder
 for old,new in aliases.items():s=s.replace('"'+old+'"','"'+new+'"')
 for dep in re.findall(r'Dep\s*\{\s*name:\s*"([^"\n]+)"',s):add(dep)
 dst=W/folder;dst.mkdir();(dst/'package.blood').write_text(s)
 for f in sorted(d.glob('*.blood')):
  if f.name=='package.blood' or f.name.endswith('_tests.blood') or f.name in ('tests.blood',):continue
  shutil.copyfile(exact(f),dst/f.name)
for n in ('kaspa_archive_context_windows','kaspa_archive_ordinary_replay_later','kaspa_archive_history_bridge'):add(n)
D=M/'archive-dynamic-admission'
for f in ('admission.blood','post_receive.blood','controls.blood'):shutil.copyfile(exact(D/f),W/'dynamic-receiver'/f)
# Deliberately use the existing exact archive admission overlay, generalized only
# to work with the separately frozen locator function and diagnostic entry.
def replace(text,x,y):assert text.count(x)==1,x;return text.replace(x,y)
f=W/'dynamic-receiver/entry.blood';s=f.read_text()
s=replace(s,'priv fn run(p:u16,path:str,mode:str)->u8','priv fn run(p:u16,path:str,mode:str,supplement:str)->u8')
s=replace(s,'archiveStateApplied=false PID ${std.sys.Process.pid()}\\n")?;0','archiveStateApplied=false PID ${std.sys.Process.pid()}\\n")?;final_archive(l,a,raw.view_of(),supplement)?')
s=replace(s,'let .Some(mode)=std.sys.Env.arg(2) else{return 3};if std.sys.Env.arg(3).is_some()','let .Some(mode)=std.sys.Env.arg(2) else{return 3};let .Some(supplement)=std.sys.Env.arg(3) else{return 3};if std.sys.Env.arg(4).is_some()')
s=replace(s,'run(n,path,mode)?','run(n,path,mode,supplement)?');f.write_text(s)
f=W/'dynamic-receiver/package.blood';f.write_text(replace(f.read_text(),'Dep{name:"kaspa_utxo_state"}','Dep{name:"kaspa_utxo_state"},Dep{name:"kaspa_archive_context_windows"},Dep{name:"kaspa_archive_ordinary_replay_later"},Dep{name:"kaspa_archive_history_bridge"}'))
(W/'workspace.blood').write_text('Workspace {members:'+json.dumps(members)+',toolchain:"0.0.22"}\n')
for f in ('archive-dynamic-admission/FIXTURES.json','archive-live-dynamic-receiver/FIXTURES.json','peer-rust-reference-loopback/isolation.py'):exact(M/f)
led=''.join(f'{h}  {f}\n' for f,h in sorted(pin.items()));stage=tree(W)
assert led==(H/'REUSED-SOURCE-SHA256.txt').read_text() and stage==(H/'STAGED-SHA256.txt').read_text()
print('Verified',len(pin),'exact reused source pins;',len(stage.splitlines()),'staged files;',len(members),'member packages')
