"""Future source-only correction of a fresh exact configured RPC proposal stage.

Does not compile or run a node. Never point this at a real state directory.
"""
import argparse,pathlib as P,json,hashlib
H=P.Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
def ledger(path):return {n:h for h,n in (line.split('  ',1)for line in path.read_text().splitlines())}
def main():
 p=argparse.ArgumentParser();p.add_argument('--private-stage',type=P.Path,required=True);p.add_argument('--base-plan',type=P.Path,required=True)
 a=p.parse_args();r=a.private_stage.resolve()
 assert sha(a.base_plan.read_bytes())=='eaad842cffa2184c2798142e03cea18c5fbe054279d9a9e682671593b661dd8d'
 expected=json.loads(a.base_plan.read_text())['expected_combined_stage_sha256']
 final=ledger(H/'FINAL-STAGE-SHA256.txt')
 changes=json.loads((H/'CHECKFIX-SOURCE-PINS.json').read_text())
 assert len(expected)==len(final)==475 and set(expected)==set(final)
 assert set(changes)=={n for n in expected if expected[n]!=final[n]}
 actual={str(f.relative_to(r)):sha(f.read_bytes())for f in r.rglob('*') if f.is_file() and (f.suffix=='.blood' or f.name=='LICENSE') and '.blood'not in f.relative_to(r).parts}
 assert actual==expected,'not exact fresh proposed source stage'
 for n,v in changes.items():
  f=r/n;assert f.is_file() and not f.is_symlink() and r in f.resolve().parents
  b=(H/n).read_bytes();assert actual[n]==v['before'] and sha(b)==v['after']==final[n]
 for n in changes:(r/n).write_bytes((H/n).read_bytes())
 actual={str(f.relative_to(r)):sha(f.read_bytes())for f in r.rglob('*')if f.is_file() and (f.suffix=='.blood' or f.name=='LICENSE') and '.blood'not in f.relative_to(r).parts}
 assert actual==final
 print('PASS exact 2-file source correction; 475 final pins verified')
if __name__=='__main__':main()
