"""Stage frozen prior sources; extend three explicit bounded output-count
guards only. No changes to earlier package source or any shared state."""
from pathlib import Path
import hashlib,runpy,sys,shutil
H=Path(__file__).resolve().parent;P=H.parent/'covenant-lane-body-guard'
def one(s,a,b):
 assert s.count(a)==1,(a,s.count(a));return s.replace(a,b)
def stage(d):
 d=Path(d)
 assert hashlib.sha256((P/'STAGED-SHA256.txt').read_bytes()).hexdigest()=='8ec22b94e6080fc866526f106368ff4e1b6ae853d23ff72c81e021277d3b59a8'
 runpy.run_path(str(P/'stage.py'),run_name='prior_guard')['stage'](d)
 for l in (P/'STAGED-SHA256.txt').read_text().splitlines():
  h,n=l.split('  ');assert hashlib.sha256((d/n).read_bytes()).hexdigest()==h,n
 # Rust's output iterator may be empty. All input/amount/plurality guards
 # remain, and original harmonic/arithmetic computation yields 0.
 p=d/'mass/mass.blood'
 p.write_text(one(p.read_text(),' || outputs.len() == 0 || outputs.len() > 128',' || outputs.len() > 128'))
 # General v1 native/user-lane context still checks all existing rules,
 # including isolation, all inputs, maturity, amounts, mass, sequence,
 # empty output covenant grouping and actual script execution.
 p=d/'cov/covenant.blood'
 p.write_text(one(p.read_text(),'||tx.outputs.len()==0||tx.outputs.len()>128','||tx.outputs.len()>128'))
 # General v0 script context used by lane VM's native entry; preserve
 # unrelated narrower P2PK-only diagnostic packages unchanged.
 p=d/'lane/vm_overlay.blood'
 p.write_text(one(p.read_text(),'||tx.outputs.len()==0||tx.outputs.len()>128','||tx.outputs.len()>128'))
 out=d/'zero';out.mkdir()
 for f in ('package.blood','review.blood','tests.blood','vectors.blood'):shutil.copyfile(H/f,out/f)
 w=d/'workspace.blood';w.write_text(one(w.read_text(),'members:[','members:["zero",'))
if __name__=='__main__':stage(Path(sys.argv[1]))
