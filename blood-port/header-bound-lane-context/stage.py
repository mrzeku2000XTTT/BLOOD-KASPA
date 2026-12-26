"""Compose exact prior covenant-body/user-lane stage. No new heavy fixtures."""
from pathlib import Path
import hashlib,runpy,shutil,sys
H=Path(__file__).resolve().parent;P=H.parent/'covenant-lane-body-guard'
def stage(d):
 d=Path(d)
 assert hashlib.sha256((P/'STAGED-SHA256.txt').read_bytes()).hexdigest()=='8ec22b94e6080fc866526f106368ff4e1b6ae853d23ff72c81e021277d3b59a8'
 runpy.run_path(str(P/'stage.py'),run_name='prior_guard')['stage'](d)
 for l in (P/'STAGED-SHA256.txt').read_text().splitlines():
  h,n=l.split('  ');assert hashlib.sha256((d/n).read_bytes()).hexdigest()==h,n
 out=d/'headerbound';out.mkdir()
 for f in ('package.blood','context.blood','tests.blood','vectors.blood'):shutil.copyfile(H/f,out/f)
 w=d/'workspace.blood';s=w.read_text();assert s.count('members:[')==1;w.write_text(s.replace('members:[','members:["headerbound",'))
if __name__=='__main__':stage(Path(sys.argv[1]))
