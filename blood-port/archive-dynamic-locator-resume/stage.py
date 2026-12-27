from pathlib import Path
import shutil,hashlib,json,re,sys
import argparse
H=Path(__file__).resolve().parent;D=H
p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--canonical-stage',type=Path,required=True);p.add_argument('--locator-package',type=Path);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
assert __debug__
M=a.repo.resolve()/'blood-port';C=a.canonical_stage.resolve();Q=(a.locator_package or M/'archive-source-locator-resume').resolve();W=a.out.resolve();W.mkdir(parents=True,exist_ok=False)
def ledger(root,manifest,exact=False):
 expected={}
 for line in (H/manifest).read_text().splitlines():
  h,p=line.split('  ');expected[p]=h
  assert hashlib.sha256((root/p).read_bytes()).hexdigest()==h,p
 if exact:assert set(expected)=={str(f.relative_to(root))for f in root.rglob('*')if f.is_file()}
 return len(expected)
print('Verified canonical stage',ledger(C,'BASE-STAGED-SHA256.txt',True),'files; repo',ledger(M,'REPO-PINS.txt'),'inputs; locator',ledger(Q,'LOCATOR-PINS.txt'),'inputs')
# Copy only the verified canonical stage (9 MB), not a new repository or corpus.
members=json.loads(re.search(r'members:\s*(\[.*?\])', (C/'workspace.blood').read_text(),re.S).group(1))
for path in C.iterdir():
 if path.is_dir():shutil.copytree(path,W/path.name,dirs_exist_ok=True)
 elif path.is_file()and path.name!='workspace.blood':shutil.copyfile(path,W/path.name)
def put(folder,name,origin):
 dest=W/folder;dest.mkdir(exist_ok=True);shutil.copyfile(origin,dest/name)
def new(folder):assert folder not in members;members.append(folder);(W/folder).mkdir(exist_ok=True)
new('original-genesis-archive');G=M/'genesis-coinbase-archive-extended'
for f in ['replay.blood','archive_ids.blood']:put('original-genesis-archive',f,G/f)
man=(G/'package.blood').read_text().replace('blood_kaspa_tx_hash_lab','kaspa_txcodec').replace('kaspa_public_pow_validation','kaspa_pow');(W/'original-genesis-archive/package.blood').write_text(man)
A=M/'archive-ancestry-authority'
for f in ['header','parse','hash']:assert (A/(f+'.blood')).read_bytes()==(W/'header'/(f+'.blood')).read_bytes()
assert (A/'coloring.blood').read_bytes()==(W/'ghost-bounded/coloring.blood').read_bytes()
assert (A/'work.blood').read_bytes()==(W/'work/work.blood').read_bytes()
assert (A/'authority.blood').read_bytes()==(W/'archive-header/authority.blood').read_bytes()
new('locator-resume')
for f in ['negotiation.blood','pins.blood']:put('locator-resume',f,Q/f)
(W/'locator-resume/package.blood').write_text((Q/'manifests/app/package.blood').read_text().replace('kaspa_archive_ancestry_authority','kaspa_archive_header_context'))
new('on-demand-wire');O=M/'archive-live-on-demand-peer/common'
for f in ['wire.blood','package.blood']:put('on-demand-wire',f,O/f)
p=W/'on-demand-wire/wire.blood';text=p.read_text();assert text.count('MAX_REQUESTS:u64=24')==1;p.write_text(text.replace('MAX_REQUESTS:u64=24','MAX_REQUESTS:u64=40'))
put('on-demand-wire','locator_wire.blood',M/'archive-live-locator-peer/common/locator_wire.blood')
new('dynamic-receiver');src=M/'archive-live-dynamic-receiver/receiver'
for f in src.glob('*.blood'):put('dynamic-receiver',f.name,f)
p=W/'dynamic-receiver/entry.blood';text=p.read_text();a=text.index('priv fn negotiate(');b=text.index('priv struct Score',a);text=text[:a]+(H/'negotiate_overlay.blood').read_text()+text[b:];needle='pub fn main()->u8 needs {std.sys.Env}{';assert text.count(needle)==1;text=text.replace(needle,needle+'if std.sys.Env.arg(0)==.Some("--locator-review"){provide{http.LiteralLookup,std.sys.Host}{return locator_review_cli()}};');p.write_text(text)
put('dynamic-receiver','locator_review.blood',H/'review_entry.blood')
man=(src/'package.blood').read_text().strip();assert man.endswith(']}');(W/'dynamic-receiver/package.blood').write_text(man[:-2]+',Dep{name:"kaspa_archive_locator_resume"},Dep{name:"kaspa_archive_header_context"}]}\n')
(W/'workspace.blood').write_text('Workspace {members:'+json.dumps(members)+',toolchain:"0.0.22"}\n')

print('Verified exact modified stage',ledger(W,'STAGED-SHA256.txt',True),'files')
