"""Materialize verified prior source and this exact additive diagnostic overlay.
No compiler, fixture generation, runtime tests, network or original mutation.
Use only new output roots and retained pinned input source trees.
"""
from pathlib import Path
import argparse,hashlib,shutil,runpy,sys
sys.dont_write_bytecode=True
H=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ledger(p):return {n:h for h,n in (l.split('  ',1)for l in p.read_text().splitlines())}
def mapping(p):return {str(x.relative_to(p)):sha(x)for x in p.rglob('*')if x.is_file()}
def main():
 ap=argparse.ArgumentParser()
 ap.add_argument('--reference',type=Path,required=True,help='retained prior complete repo source')
 ap.add_argument('--verified-hst',type=Path,required=True,help='verified precise PR148 package, optionally its local retained copy')
 ap.add_argument('--out',type=Path,required=True)
 ap.add_argument('--current-source-out',type=Path,required=True)
 a=ap.parse_args();B=a.reference.resolve()/'blood-port';V=a.verified_hst.resolve();ws=a.out.resolve();cur=a.current_source_out.resolve()
 assert not ws.exists() and not cur.exists() and ws!=cur
 assert ws not in cur.parents and cur not in ws.parents
 # Prior pipeline stage.py verifies its source and pinned ledgers and builds
 # only in the two explicitly new output roots.
 p=B/'archive-staged-header-commit-diagnostic'
 assert sha(p/'STAGED-SHA256.txt')==sha(H/'BASE-292-STAGE-SHA256.txt')=='24ec7fa4747f1a7e91227398c235737d14ce5ad09c96b2e401b78b68eceef60c'
 assert sha(V/'PACKAGE-SHA256.txt')=='422095986513463fedc6acaccf103e201a3aeee40d17602e3246e7cd9d0e31ed'
 assert sha(V/'PROPOSED-6-STAGE-SHA256.txt')==sha(H/'HST-6-OWNER-SHA256.txt')=='cb058f7878e05860cc44f569041a5973c20717d9f3d062786b0526d9d69cf78c'
 for x,h in ledger(V/'PACKAGE-SHA256.txt').items():
  assert sha(V/x)==h,x
 old=ledger(H/'BASE-292-STAGE-SHA256.txt');v=runpy.run_path(str(p/'stage.py'),run_name='old_exact_stage')
 v['sources'](False);v['stage'](ws,cur,False)
 assert len(old)==292 and mapping(ws)==old
 d=ws/'hst-order';d.mkdir();six=ledger(H/'HST-6-OWNER-SHA256.txt');assert len(six)==6
 for n,h in six.items():
  x=V/n if n.startswith('headers_selected_tip')else B/'selected-parent-order'/n
  assert sha(x)==h,n
  shutil.copyfile(x,d/n)
 assert mapping(d)==six
 for f in (H/'overlay').iterdir():shutil.copyfile(f,ws/'staged'/f.name)
 shutil.copyfile(H/'workspace.blood.template',ws/'workspace.blood')
 expected=ledger(H/'PROPOSED-299-STAGE-SHA256.txt');assert len(expected)==299 and mapping(ws)==expected
 assert {n for n in old if old[n]!=expected[n]}=={'workspace.blood','staged/package.blood','staged/tests.blood'}
 assert set(expected)-set(old)=={'staged/supplied_hst_join.blood'}|{'hst-order/'+n for n in six}
 print('Exact 299-file source-only stage',sha(H/'PROPOSED-299-STAGE-SHA256.txt'))
if __name__=='__main__':main()
