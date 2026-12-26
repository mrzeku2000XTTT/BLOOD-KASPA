from pathlib import Path
import hashlib,json,os,runpy,subprocess,argparse
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent;sha=lambda b:hashlib.sha256(b).hexdigest();G=P/'ghostdag-rust-reference-differential'
def run(o,inp,rustc,write):
 o.mkdir(parents=True,exist_ok=True);m=runpy.run_path(str(G/'stage_reference.py'),run_name='prior_original_ghostdag');m['stage'](R,o);heap=R/'utils/src/binary_heap.rs';assert sha(heap.read_bytes())=='613f923a6ae76e9bf81fe33d516406cbb00f15f3d8d6db3fcddd8c58fb12ef17';(o/'binary_heap.rs').write_bytes(heap.read_bytes());m['PINS']['utils/src/binary_heap.rs']=sha(heap.read_bytes());extract=m['extract'];p=R/'consensus/src/pipeline/virtual_processor/processor.rs';s=p.read_text();sink=extract(s,'pub(super) fn sink_search_algorithm(')
 old=(o/'virtual_methods.rs').read_text().replace('impl VirtualReference {','impl VirtualReference<\'_> {',1);(o/'virtual_methods.rs').write_text(old);(o/'sink_selected.rs').write_text('impl VirtualReference<\'_>{\n'+sink+'\n}\n')
 (o/'reference-source-pins.json').unlink();f=json.load(open(H/'FIXTURES.json'));assert sha((inp/'reference.txt').read_bytes())==f['input_sha256'];ref=(G/'reference.rs').read_text().split('mod virtual_reference{',1)[0];ref=ref.replace('#![feature(let_chains)]','#![feature(let_chains)]');start=ref.index('  pub fn calc_work(bits:u32)');end=ref.index('\n',start);ref=ref[:start]+'  pub fn calc_work(bits:u32)->BlueWorkType{match bits{'+''.join(f'{k}=>{v}u64.into(),'for k,v in f['work_by_bits'].items())+'_=>panic!("unrecognized original fixture bits")}}'+ref[end:];(o/'reference.rs').write_text(ref+(H/'reference_tail.rs').read_text());subprocess.run([str(rustc.resolve(strict=True)),'--edition=2024','-C','opt-level=1','-C','debuginfo=0',str(o/'reference.rs'),'-o',str(o/'reference')],check=True,env=dict(os.environ,RUSTC_BOOTSTRAP='1'));cmd=['unshare','--user','--map-root-user','--net','--pid','--fork','--kill-child=KILL',str(o/'reference'),str(inp/'reference.txt'),str(o/'out.bin')];subprocess.run(cmd,check=True);raw=(o/'out.bin').read_bytes();subprocess.run(cmd,check=True);assert raw==(o/'out.bin').read_bytes();assert raw[:8]==b'KBVPO001';a=8
 def u():
  nonlocal a;assert a+8<=len(raw);n=int.from_bytes(raw[a:a+8],'little');a+=8;return n
 def v():return [u()for _ in range(u())]
 assert u()==len(f['cases']);cases=[]
 for q in f['cases']:
  z=[u()for _ in range(7)];assert z[:6]==[q[k]for k in ('case','old','cutoff','processing_point','cap','budget')];tips=v();assert tips==q['tips'];r=dict(case=q['case'],old=q['old'],cutoff=q['cutoff'],finality=z[6],tips=tips,filtered=v(),attempts=v(),reverse=v(),forward=v());gate=u();r['gate']=gate
  if gate==0:
   r.update(sink=u(),candidates=v(),parents=v(),blues=v(),reds=v(),score=u());r['work_le']=raw[a:a+24].hex();a+=24;r.update(merge_root=u(),computed_finality=u(),virtual_finality=u())
  else:r.update(missing_child=u(),missing_parent=u())
  cases.append(r)
 assert a==len(raw)
 for i,row in [(2,605),(5,657)]:
  x=cases[i];c=f['canonical_equivalents'][str(row)];assert x['parents']==c['parents']and x['score']==c['blue_score']and bytes.fromhex(x['work_le'])[::-1].hex()==c['blue_work_be'];x['canonical_equivalent']=row
 r=dict(scope='Exact original compiled sink search and parent/mergeset/depth/GHOSTDAG methods with actual original header geometry and actual source root-anchor difference callback. Model body tips/status only; no physical writes/current.',source_pins=m['PINS'],prior_reference=sha((G/'reference.rs').read_bytes()),prior_stage=sha((G/'stage_reference.py').read_bytes()),sink_method_sha256=sha(sink.encode()),staged={x.name:sha(x.read_bytes())for x in sorted(o.glob('*.rs'))},reference_output_sha256=sha(raw),rows=f['rows'],repeat_exact=True,private_network_pid=True,cases=cases);t=json.dumps(r,indent=2,sort_keys=True)+'\n';q=H/'RUST-REFERENCE.json';q.write_text(t)if write else None
 if not write:assert q.read_text()==t
 print('actual original results',r['reference_output_sha256'],[(x['case'],x['gate'],x.get('sink'),x.get('parents'),x.get('missing_child'))for x in cases],flush=True);return r
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--stage',type=Path,required=True);p.add_argument('--input',type=Path,required=True);p.add_argument('--rustc',type=Path,required=True);p.add_argument('--write',action='store_true');a=p.parse_args();run(a.stage,a.input,a.rustc,a.write)
