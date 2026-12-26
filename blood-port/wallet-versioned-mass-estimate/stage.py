"""Only two very small packages; exact previous mass source, allowing original
empty output vector as already proven in zero-output transaction context."""
from pathlib import Path
import hashlib,shutil,sys
H=Path(__file__).resolve().parent;B=H.parent
def stage(d):
 d=Path(d);d.mkdir(parents=True,exist_ok=True);assert not list(d.iterdir())
 m=d/'mass';m.mkdir();p=B/'storage-mass'
 manifest=B/'zero-output-transaction-context/STAGED-SHA256.txt'
 assert hashlib.sha256(manifest.read_bytes()).hexdigest()=='bd7eddab2e45903acf7742883318cdeee0dcf4a9e277698b51fce33de9045bea'
 bound=dict(l.split('  ')[::-1] for l in manifest.read_text().splitlines())
 # Reproduce the exact three-word prior verified mass overlay only.
 f=(p/'mass.blood').read_text()
 assert f.count(' || outputs.len() == 0 || outputs.len() > 128')==1
 (m/'mass.blood').write_text(f.replace(' || outputs.len() == 0 || outputs.len() > 128',' || outputs.len() > 128'))
 shutil.copyfile(p/'package.blood',m/'package.blood')
 for x in ('mass.blood','package.blood'):assert hashlib.sha256((m/x).read_bytes()).hexdigest()==bound['mass/'+x],x
 out=d/'sdk';out.mkdir()
 for x in ('package.blood','estimate.blood','tests.blood','vectors.blood'):shutil.copyfile(H/x,out/x)
 (d/'workspace.blood').write_text('Workspace{members:["mass","sdk"],toolchain:"0.0.22"}\n')
if __name__=='__main__':stage(sys.argv[1])
