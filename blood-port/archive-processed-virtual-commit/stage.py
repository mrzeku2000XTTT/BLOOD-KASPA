from pathlib import Path
import runpy,shutil,hashlib,json,sys
H=Path(__file__).resolve().parent;P=H.parent;B=P/'archive-cold-body-state-admission';V=P/'virtual-atomic-chain-commit-differential';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def stage(w,write=False):
 runpy.run_path(str(B/'stage.py'),run_name='prior_body')['stage'](w,False);v=w/'virtual';(v/'body_tests.blood').unlink();(v/'body_vectors.blood').unlink()
 # Preserve prior body wire pins required by unchanged original body code.
 text=(B/'vectors.blood').read_text();(v/'body_vectors.blood').write_text(text.split('priv struct BodyCase',1)[0])
 # Separate existing pure sequence package from prior flat owner stage
 # so the existing immutable relative commit planner can also depend on it.
 seq=w/'seq';seq.mkdir();act=w/'active';act.mkdir();key=w/'key';key.mkdir();val=w/'value';val.mkdir()
 for name in ('seq_primitive.blood','seq_shorthash.blood','seq_tags.blood'):shutil.move(v/name,seq/name)
 shutil.move(v/'seq_active.blood',act/'state.blood')
 (seq/'package.blood').write_text('Package{name:"kaspa_sequence_commit",src:".",caps:[]}\n')
 (act/'package.blood').write_text('Package{name:"kaspa_active_sequence_state",src:".",caps:[],deps:[Dep{name:"kaspa_sequence_commit"},Dep{name:"kaspa_archive_pruning_finality_authority"}]}\n')
 for n in ('seed_restore.blood','seed_pins.blood'):shutil.copyfile(H/n,act/n)
 for d,p in ((key,P/'storage-codec'),(val,P/'storage-value')):
  for x in p.glob('*.blood'):
   if x.name=='package.blood'or x.name in ('key.blood','value.blood'):shutil.copyfile(x,d/x.name)
 rel=w/'relative'
 for n in ('commit.blood','gold.blood'):shutil.copyfile(V/n,rel/n)
 p=rel/'package.blood';p.write_text(p.read_text().replace('deps:[','deps:[Dep{name:"kaspa_utxo_key_codec"},Dep{name:"kaspa_utxo_value_codec"},Dep{name:"kaspa_active_sequence_state"},Dep{name:"kaspa_sequence_commit"},',1))
 p=v/'package.blood';p.write_text(p.read_text().replace('deps:[','deps:[Dep{name:"kaspa_active_sequence_state"},Dep{name:"kaspa_sequence_commit"},',1))
 m=w/'workspace.blood';m.write_text(m.read_text().replace('"virtual"]','"virtual","seq","active","key","value"]'))
 shutil.copyfile(H/'roster.blood',v/'roster.blood')
 for n in ('virtual_transition.blood','pins.blood','tests.blood','vectors.blood'):
  if (H/n).exists():shutil.copyfile(H/n,v/('next_'+n if n in ('pins.blood','tests.blood','vectors.blood')else n))
 s=''.join(f'{sha(x)}  {x.relative_to(w)}\n'for x in sorted(w.rglob('*'))if x.is_file());p=H/'STAGED-SHA256.txt'
 if write:p.write_text(s)
 elif p.exists():assert p.read_text()==s
if __name__=='__main__':stage(Path(sys.argv[1]))
