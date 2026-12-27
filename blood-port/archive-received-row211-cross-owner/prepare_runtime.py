#!/usr/bin/env python3
"""Create one fresh exact source stage, or check an existing final stage. Never a DB action."""
from pathlib import Path
import argparse,subprocess,sys,hashlib
H=Path(__file__).resolve().parent;sha=lambda b:hashlib.sha256(b).hexdigest()
def final_check(stage):
 stage=Path(stage)
 ledger=''.join(f'{sha(x.read_bytes())}  {x.relative_to(stage)}\n'for x in sorted(stage.rglob('*'))if x.is_file()and 'crossprivacy'not in x.relative_to(stage).parts)
 assert ledger==(H/'FINAL-STAGE-SHA256.txt').read_text()and len(ledger.splitlines())==391
 print('exact final 391-source stage',sha(ledger.encode()))
def apply(stage):
 stage=Path(stage)
 fixes=[('complete/package.blood','85e21d188f0b139fdc6fae3328e9a764373ed6a49d9eda923f79d86d46293380',b'Dep{name:"kaspa_compact_header_index",caps:[.Fs]}',b'Dep{name:"kaspa_compact_header_index",caps:[.Fs,.Env,.Stdio]}','8b859b67b7bf5ac63854e9f8632cade4050799ee32c1bf7c554eb113a0a99aa4'),('compact-header-index/candidate_snapshot.blood','6d0d604d468acaa05a82f94d0c469c1e7e6b0d13836ab688cdbb69bcd2dc8072',b'candidate_compact:compact.clone()',b'candidate_compact:compact','8635555ed9d249a7297bda81694bbce8a5da0b37e2fe3f09b50cf5056a26d12f'),('independent211/main.blood','ceb0869ba945774683e674e297311afb4370874908ecc6d63474967fad9f2d20',b'independent211_cli',b'cross211_cli','892abac62d7e2e8c52967c990264140ddd47d734d409cecfc055d7068a682873')]
 for dest,prior,old,new,want in fixes:
  f=stage/dest;b=f.read_bytes();assert sha(b)==prior and b.count(old)==1;v=b.replace(old,new);assert sha(v)==want;f.write_bytes(v)
 for name,want in [('cross211_driver.blood','a44a836c18e8a15ccb1f035d383cdb3ef24a50424e9f9833d513364c85b891fd'),('strict211.blood','95b98b29ea620df03befd6d432bde25dd27a6f46b8bd39bc027e14b9ccf84c68')]:
  f=stage/'complete'/name;b=(H/name).read_bytes();assert sha(b)==want and not f.exists()
  with f.open('xb')as out:out.write(b)
 final_check(stage)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('paths',nargs='+');p.add_argument('--verify-existing-final',action='store_true');a=p.parse_args()
 if a.verify_existing_final:
  assert len(a.paths)==1;final_check(a.paths[0])
 else:
  assert len(a.paths)==10 and not Path(a.paths[-1]).exists()
  result=subprocess.check_output([sys.executable,str(H/'materialize.py'),*a.paths]);assert result==(H/'MATERIALIZED-SOURCE-CHECK.json').read_bytes();apply(a.paths[-1])
