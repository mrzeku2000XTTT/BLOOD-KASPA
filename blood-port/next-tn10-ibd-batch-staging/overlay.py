#!/usr/bin/env python3
"""Install typed read-only current batch gate into a disposable combined stage."""
from pathlib import Path
import hashlib,shutil,re,json,sys
H=Path(__file__).resolve().parent;P=H.parent
def install(ws):
 assert hashlib.sha256((ws/'commit-gate/gate.blood').read_bytes()).hexdigest()=='a08d18ec67be2ec99a15bc8e9efb9df7f4d0ba5ab10512858c42c765b6e18d01'
 assert (ws/'native-acquire/commit_prepare.blood').read_bytes()==(P/'next-tn10-commit-integration/command.blood').read_bytes()
 d=ws/'ibd-batch-current';d.mkdir();shutil.copyfile(H/'current.blood',d/'current.blood');shutil.copyfile(H/'current-package.blood.txt',d/'package.blood')
 ac=ws/'native-acquire';shutil.copyfile(H/'current-command.blood',ac/'ibd_batch_review.blood')
 p=ac/'package.blood';s=p.read_text();assert s.count('deps:[')==1;p.write_text(s.replace('deps:[','deps:[Dep{name:"kaspa_tn10_ibd_current_batch",caps:[.Fs]},'))
 p=ac/'bridge.blood';s=p.read_text();n=' if cmd==.Some("commit-prepare")';assert s.count(n)==1;p.write_text(s.replace(n,' if cmd==.Some("ibd-batch-review"){return ibd_batch_command()}\n'+n))
 p=ws/'workspace.blood';s=p.read_text();m=re.search(r'members:\s*(\[.*?\])\s*,\s*toolchain:',s);members=json.loads(m[1]);members.append('ibd-batch-current');p.write_text('Workspace{members:'+json.dumps(sorted(set(members)))+',toolchain:"0.0.22"}\n')
if __name__=='__main__':install(Path(sys.argv[1]).resolve())
