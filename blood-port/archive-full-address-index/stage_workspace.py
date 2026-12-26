#!/usr/bin/env python3
"""Run only the exact prior full proof/storage stage; no heavy duplicate
native replay before the new integrated augmented test."""
from pathlib import Path
import hashlib,subprocess,shlex,os,sys
H=Path(__file__).resolve().parent;P=H.parent;U=P/'archive-full-type-state'
def main():
 p=U/'run_tests.sh';b=p.read_bytes();assert hashlib.sha256(b).hexdigest()=='0b1ac767fa6ecef5acd00aa9b0c123d2a750928d74c515aa1989dd1d44c06a80'
 for name,h in [('stage.py','7f035c7f30b1debef6f7f7cb97e87b4c985a4eecb2f816affad69874aeb8adf9'),('adapter.blood','8e20b8c2f7ddc070792b8fffea880dd9e2aa9fff897ec5b772826c894b886bce')]:
  assert hashlib.sha256((P/'archive-full-durable-storage'/name).read_bytes()).hexdigest()==h
 s=b.decode();marker='export BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1'
 assert s.count(marker)==1;s=s.split(marker,1)[0]
 old='here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"'
 assert s.count(old)==1;s=s.replace(old,'here='+shlex.quote(str(U)),1)
 s+='printf "Full address query base workspace: %s\\n" "$scratch"\n'
 env=dict(os.environ,ENGINE='check',PYTHONDONTWRITEBYTECODE='1')
 r=subprocess.run(['bash','-s'],input=s,text=True,capture_output=True,env=env);print(r.stdout,end='');print(r.stderr,end='',file=sys.stderr);r.check_returncode()
 roots=[l.split(': ',1)[1]for l in r.stdout.splitlines()if l.startswith('Full address query base workspace: ')]
 assert len(roots)==1 and Path(roots[0]).is_dir()
 if '--overlay'in sys.argv:subprocess.run([sys.executable,str(H/'stage.py'),roots[0]],check=True)
if __name__=='__main__':main()
