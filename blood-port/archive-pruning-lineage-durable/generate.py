"""Independent canonical archival lineage receipts from frozen verified
transition, no authority flags serialized. Reuse exact prior source inputs."""
from pathlib import Path
import argparse,json,hashlib,subprocess,sys,tempfile,shutil,os
H=Path(__file__).resolve().parent;P=H.parent;A=P/'archive-authenticated-pruning-transition'
sha=lambda x:hashlib.sha256(x).hexdigest();hx=bytes.fromhex;le=lambda n:int(n).to_bytes(8,'little');zero=bytes(32)
a=argparse.ArgumentParser();a.add_argument('--write',action='store_true');a.add_argument('--emit',type=Path,required=True);a.add_argument('--transition-input',type=Path);a.add_argument('--multi-input',type=Path);o=a.parse_args();o.emit.mkdir(exist_ok=True)
d=json.load(open(A/'FIXTURES.json'));p=d['pins'];assert d['next_points']==[602] and d['comparison']['superior']
# Strictly exact previous source input files. Existing independently
# generated inputs can avoid re-materializing the bounded 402-row witness.
nmap={'archive.bin':'source','def-context.bin':'def_smt_context','cand-context.bin':'cand_smt_context','defender.bin':'defender_file','candidate.bin':'candidate_file'}
def transfer(folder):
 for n,k in nmap.items():
  raw=(folder/n).read_bytes();assert sha(raw)==p[k];(o.emit/n).write_bytes(raw)
if o.transition_input:transfer(o.transition_input)
else:
 with tempfile.TemporaryDirectory(prefix='lineage-transition-',dir=os.environ.get('TMPDIR')or H.parent.parent)as t:
  cmd=[sys.executable,str(A/'generate.py'),'--emit',t]
  if o.multi_input:cmd+=['--multi-input',str(o.multi_input)]
  subprocess.run(cmd,check=True,timeout=600);transfer(Path(t))
def nums(v):return le(len(v))+b''.join(map(le,v))
def generation(rev,prev):
 x='def'if rev==0 else 'cand';h=[0,206,402]if rev==0 else [0,206,402,602]
 z=b'KBLGEN01'+le(rev)+b''.join(hx(p[k])for k in ('source','authority','def_smt_context','cand_smt_context','defender_file','candidate_file'))
 z+=prev+hx(p['head402'if rev==0 else 'head602'])+(zero if rev==0 else hx(p['head402']))+(zero if rev==0 else hx(p['transition']))
 z+=le(402 if rev==0 else 602)+le(855 if rev==0 else 1052)+le(587 if rev==0 else 987)
 for k in ('point','relay','root','sequence','state','smt_root','compact_wire','full_geometry','layout','snapshot'):z+=hx(p[x+'_'+k])
 z+=nums(h)
 z+=bytes(48)if rev==0 else hx(p['defender_total'])+hx(p['challenger_total'])
 f=d['header_finality'];z+=bytes(24)if rev==0 else le(f['vf'])+le(f['vff'])+le(f['last_known'])
 return z
base=generation(0,zero);nextg=generation(1,hx(sha(base)))
def marker(rev,gen,prior):
 b=b'KBLHEAD1'+le(rev)+hx(sha(gen))+prior+hx(p['head402'if rev==0 else 'head602'])
 return b+hx(sha(b))
base_m=marker(0,base,zero);next_m=marker(1,nextg,hx(sha(base_m)))
# Independently verify bytes/length shape and no serialized status bits;
# all fields are deterministic numerical coordinates and hashes.
assert len(nextg)==len(base)+8 and len(base_m)==len(next_m)==144
doc=dict(scope='Archival authenticated lineage metadata only, exact cold reauthentication of original p402 predecessor and actual prior p602 native capture; no serialized trust flags or active state',source_pins={k:p[k]for k in ('source','authority','def_smt_context','cand_smt_context','defender_file','candidate_file','head402','head602','transition')},
    prior_package_sha256=sha((A/'PACKAGE-SHA256.txt').read_bytes()),prior_receipt_sha256=sha((A/'VERIFICATION.json').read_bytes()),prior_fixture_sha256=sha((A/'FIXTURES.json').read_bytes()),
    base_generation=sha(base),next_generation=sha(nextg),base_marker=sha(base_m),next_marker=sha(next_m),base_bytes=len(base),next_bytes=len(nextg),marker_bytes=len(base_m),
    transition=p['transition'],expected_old_point=402,expected_next_point=602,stored_trust_flags=False,source_input_files=nmap)
def write(name,s):
 q=H/name
 if o.write:q.write_text(s)
 else:assert q.read_text()==s,name
write('FIXTURES.json',json.dumps(doc,indent=2)+'\n')
s='namespace kaspa.archive_pruning_lineage\n'
for k,v in {**doc['source_pins'],**{k:doc[k]for k in ('base_generation','next_generation','base_marker','next_marker')}}.items():s+='priv fn pin_'+k+'()->Vec<u8>{['+','.join(map(str,hx(v)))+']}\n'
for k in ('base_bytes','next_bytes','marker_bytes'):s+='priv fn expected_'+k+'()->u64{'+str(doc[k])+'}\n'
write('core/pins.blood',s)
for name,data in [('expected-base.bin',base),('expected-next.bin',nextg),('expected-base-marker.bin',base_m),('expected-next-marker.bin',next_m)]: (o.emit/name).write_bytes(data)
print('independent lineage',len(base),len(nextg),doc['base_generation'],doc['next_generation'],doc['base_marker'],doc['next_marker'],flush=True)
