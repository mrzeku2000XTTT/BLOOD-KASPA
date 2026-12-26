"""Exact actual prior archived phase bytes and independent original ancestry.
Not a same-stream historical or current official recording."""
from pathlib import Path
import argparse,hashlib,gzip,json,shutil,subprocess,sys
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent;sys.dont_write_bytecode=True
sha=lambda b:hashlib.sha256(b).hexdigest();hx=bytes.fromhex;le=lambda n:int(n).to_bytes(8,'little')
def gen(out=None,write=False,input_dir=None):
 a=P/'archive-live-smt-ibd-state-loopback/ACTUAL-LIVE-SMT-STATE-IBD.json';assert sha(a.read_bytes())=='55fd30c3c52613ab2cdca5b0e55dea471b7abcc4e22fb3d4bbcb3448a84ff580'
 actual=json.loads(a.read_text());e=actual['events'];assert len(e)==459 and not actual['current_admission']
 for r in e:assert len(hx(r['wire_hex']))==r['wire_bytes'] and sha(hx(r['wire_hex']))==r['wire_sha256']
 # Individually original observed groups; no fabricated reordered
 # transport capture. These are explicitly separate already observed phases.
 groups=[('proof',0,257),('trusted',257,314),('headers',330,342),('smt',317,320),('utxo',314,317)]
 pins={};frames={}
 for name,lo,hi in groups:
  r=e[lo:hi];b=b'KBOFPH01'+le(len(r))+b''.join(bytes([v['direction']=='recv'])+le(v['wire_bytes'])+hx(v['wire_hex']) for v in r)
  pins[name+'_phase']=sha(b);frames[name]=dict(start=lo,end_exclusive=hi,events=len(r),pin=sha(b))
  if out:(out/f'phase-{name}.bin').write_bytes(b)
 assert [x['field']for x in e[330:342]]==[45,41,42,41,42,41,42,41,42,41,42,43]
 src=R/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz';z=src.read_bytes()
 assert sha(z)=='b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970'
 rows=[json.loads(v)for v in gzip.decompress(z).splitlines()[:1201]];cfg=rows[0];meta=[x['header']for x in rows[1:]];assert len(meta)==1200 and cfg['skip_proof_of_work']
 assert cfg['blockrate']['mergeset_size_limit']==64;bound=cfg['blockrate']['mergeset_size_limit']*4
 idx={h['hash']:i for i,h in enumerate(meta)};past=[];sp=[]
 for i,h in enumerate(meta):
  p={i};parents=[idx[k]for k in (h.get('parentsByLevel')or [[]])[0]]
  for j in parents:p|=past[j]
  past.append(p);sp.append(max(parents,key=lambda k:(int(meta[k]['blueWork'],16),meta[k]['hash']))if parents else None)
 sc=[];cur=657
 while cur is not None:sc.append(cur);cur=sp[cur]
 assert 206 in sc and 655 in sc and 320 not in sc and 320 in past[657]
 # Source-scope topological row order; no claim actual antipast wire order.
 roster={}
 for high in (320,655,657):
  r=sorted(past[high]-past[206]);anti=sorted(past[657]-past[high]);tag=f'high{high}';d=sha(b''.join(map(le,r)));ad=sha(b''.join(map(le,anti)))
  roster[tag]=dict(high=high,range_count=len(r),range_rows=r,range_digest=d,antipast_count=len(anti),antipast_rows=anti,antipast_digest=ad)
  pins[tag+'_range']=d;pins[tag+'_antipast']=ad
 assert [(roster['high'+str(i)]['range_count'],roster['high'+str(i)]['antipast_count'])for i in (320,655,657)]==[(115,338),(448,5),(453,0)]
 assert roster['high655']['antipast_rows']==[652,653,654,656,657]
 c=json.load(open(P/'archive-complete-ibd-loopback/FIXTURES.json'))['pins'];s=json.load(open(P/'archive-smt-witness-loopback/FIXTURES.json'))['pins'];b=json.load(open(P/'archive-pruning-bundle-loopback/FIXTURES.json'))['pins']
 pins.update(source=c['source_pin'],trust_plan=c['trust_plan_pin'],header_source=c['ordinary_source_pin'],metadata=c['ordinary_metadata_pin'],authority=c['ordinary_authority_pin'],descriptor=c['descriptor_pin'],cover=c['cover_pin'],compact_wire=c['proof_pin'],point=c['point_pin'],high320=c['high_pin'],high655=meta[655]['hash'],relay657=meta[657]['hash'],utxo_root=c['root_pin'],sequence=c['sequence_pin'],state=c['state_pin'],smt_root=s['smt_root'],smt_parent=s['parent'],smt_shortcut=s['shortcut'],utxo_chunk=b['utxo_chunk_pin'],compact_geometry=b['geometry_pin'])
 for n,k in [('archive.bin','source'),('plan.bin','trust_plan'),('headers.bin','header_source'),('metadata.bin','metadata')]:
  if out:
   if input_dir:f=input_dir/n
   else:f=out/'original'/n
   if not input_dir and not (out/'original').exists():subprocess.run([sys.executable,str(P/'archive-complete-ibd-loopback/generate.py'),'--emit',str(out/'original')],check=True,timeout=1200)
   data=f.read_bytes();assert sha(data)==pins[k],n;(out/n).write_bytes(data)
 if out and (out/'original').exists():shutil.rmtree(out/'original')
 receipt=dict(scope='Actual earlier local laboratory-order captured proof/trusted/header/SMT/UTXO phase bytes independently extracted; no official-order network replay. Source-only archive structural high655/high657, older captured high320 antipast traversal bound refusal. Configured TN10 genesis separate, never archive/current authentication.',original_capture_sha256=sha(a.read_bytes()),source_archive_sha256=sha(z),phase_groups=frames,source_rosters=roster,original_mergeset_size_limit=64,antipast_traversal_bound=bound,pins=pins)
 txt=json.dumps(receipt,indent=2,sort_keys=True)+'\n';p=H/'FIXTURES.json'
 if write:p.write_text(txt)
 else:assert p.read_text()==txt
 q='namespace kaspa.archive_official_order\n'+''.join(f'priv fn pin_{k}()->Vec<u8>{{{list(hx(v))}}}\n'for k,v in pins.items())
 p=H/'pins.blood'
 if write:p.write_text(q)
 else:assert p.read_text()==q
 print('Exact source range and optional antipast counts',[(i,roster['high'+str(i)]['range_count'],roster['high'+str(i)]['antipast_count'])for i in (320,655,657)],flush=True)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--emit',type=Path);a.add_argument('--input-dir',type=Path);a.add_argument('--write',action='store_true');o=a.parse_args()
 if o.emit:o.emit.mkdir(parents=True,exist_ok=True)
 gen(o.emit,o.write,o.input_dir)
