from pathlib import Path
import runpy,shutil,hashlib,sys
H=Path(__file__).resolve().parent;P=H.parent;Q=P/'archive-processed-virtual-commit';S=P/'smt-incremental-batch';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def stage(w,write=False):
 runpy.run_path(str(Q/'stage.py'),run_name='previous_qualified')['stage'](w,False);v=w/'virtual';(v/'next_tests.blood').unlink()
 s=w/'smt';s.mkdir();shutil.copyfile(S/'batch.blood',s/'batch.blood');(s/'package.blood').write_text((S/'package.blood').read_text().replace(',toolchain:"0.0.22"',''))
 p=v/'package.blood';p.write_text(p.read_text().replace('deps:[','deps:[Dep{name:"kaspa_smt_incremental_batch"},',1))
 m=w/'workspace.blood';m.write_text(m.read_text().replace('"key","value"]','"key","value","smt"]'))
 for n in ('qualified_smt.blood','pins.blood','tests.blood'):
  if (H/n).exists():shutil.copyfile(H/n,v/('smt_'+n if n!='qualified_smt.blood'else n))
 ledger=''.join(f'{sha(x)}  {x.relative_to(w)}\n'for x in sorted(w.rglob('*'))if x.is_file());p=H/'STAGED-SHA256.txt'
 if write:p.write_text(ledger)
 elif p.exists():assert p.read_text()==ledger
if __name__=='__main__':stage(Path(sys.argv[1]))
