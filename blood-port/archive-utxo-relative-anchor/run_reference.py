from pathlib import Path
import hashlib,json,runpy,subprocess,argparse,os,shutil
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent;sha=lambda b:hashlib.sha256(b).hexdigest()
C=P/'contextual-rust-reference-differential/stage_reference.py';assert sha(C.read_bytes())=='bd22711394cb010dd21278a58761ec7f24e31410d8bcd66d8e23d739fb63f799';extract=runpy.run_path(str(C),run_name='original_extraction')['extract']
PINS={'consensus/src/pipeline/virtual_processor/processor.rs':'dbee4f3fcb30c0ed9f4bc27db3c208f6233bf4493e8e7e51a4de7d069e22c5bb','consensus/core/src/utxo/utxo_diff.rs':'f4b41e69c9a5d9e6f4230ccbb1a08af2516914e3887dbc298f2cf82110ced3d6','consensus/core/src/utxo/utxo_collection.rs':'8bf2e12bf10bb890a9b6ababdd49cb44eb74e1789a6e2c4aaede97f30c28ade7'}
def run(d,inp,rustc,write):
 d.mkdir(parents=True,exist_ok=True);ss=[]
 for p,h in PINS.items():b=(R/p).read_bytes();assert sha(b)==h;ss.append(b.decode())
 pr,df,co=ss;v=extract(pr,'fn calculate_utxo_state_relatively(');di='#[derive(Clone,Default,Debug)]\n'+extract(df,'pub struct UtxoDiff')+'\n'+extract(df,'pub trait ImmutableUtxoDiff')+'\n'+extract(df,'impl ImmutableUtxoDiff for UtxoDiff')+'\n'+extract(df,"pub struct ReversedUtxoDiff<'a>")+'\n'+extract(df,"impl<'a> ReversedUtxoDiff<'a>")+'\n'+extract(df,"impl ImmutableUtxoDiff for ReversedUtxoDiff<'_>")+'\nimpl UtxoDiff{\n'+extract(df,'pub fn as_reversed')+'\n'+extract(df,'pub fn with_diff_in_place')+'\n}\n'+extract(co,'pub trait UtxoCollectionExtensions')+'\n'+extract(co,'impl UtxoCollectionExtensions for UtxoCollection')+'\n'+extract(co,'pub(super) fn intersection_with_remainder_having_daa_score_in_place').replace('pub(super) fn','fn',1)
 (d/'relative_selected.rs').write_text('impl Reference<\'_>{\n'+v+'\n}\n');(d/'diff_selected.rs').write_text(di);shutil.copyfile(H/'reference.rs',d/'reference.rs');subprocess.run([str(rustc.resolve(strict=True)),'--edition=2024','-C','opt-level=1','-C','debuginfo=0',str(d/'reference.rs'),'-o',str(d/'reference')],check=True,env=dict(os.environ,RUSTC_BOOTSTRAP='1'))
 cmd=['unshare','--user','--map-root-user','--net','--pid','--fork','--kill-child=KILL',str(d/'reference'),str(inp/'reference.txt'),str(d/'out.bin')];subprocess.run(cmd,check=True);raw=(d/'out.bin').read_bytes();subprocess.run(cmd,check=True);assert (d/'out.bin').read_bytes()==raw
 f=json.load(open(H/'FIXTURES.json'));assert sha((inp/'reference.txt').read_bytes())==f['reference_input_sha256'];assert raw[:8]==b'KBRAOUT1';at=8
 def u():
  nonlocal at;assert at+8<=len(raw);v=int.from_bytes(raw[at:at+8],'little');at+=8;return v
 def seq():return [u()for _ in range(u())]
 assert u()==len(f['cases']);out=[]
 for c in f['cases']:
  i,a,b,g,end=[u()for _ in range(5)];assert [i,a,b]==[c['case'],c['from_row'],c['to_row']];calls=seq();recalc=seq();n=u();x=raw[at:at+n];at+=n
  expected=c['reverse']+c['forward'];missing=c['missing'];assert g=={'Reverse':1,'Forward':2,'None':0}[c['direction']];assert calls==(expected if missing is None else expected[:expected.index(missing)+1]);assert end==(b if g==0 else 65535);assert (sha(x)if x else None)==c['aggregate'];assert bool(recalc)==(g==2)
  if g==2:assert recalc==[next(e['parent']for e in f['edges']if e['child']==missing)]
  out.append(dict(case=i,blocked=g,endpoint=end,calls=calls,recalc_parent=recalc,aggregate=sha(x)if x else None))
 assert at==len(raw);r=dict(scope='Exact pinned original relative method and UtxoDiff algebra, actual independently replayed public archive UTXO records, explicit fixture-only status and missing-forward refusal instead of mock validation. No status commits or live writes.',original_source_pins=PINS,relative_method_sha256=sha(v.encode()),diff_selected_sha256=sha(di.encode()),input_sha256=f['reference_input_sha256'],output_sha256=sha(raw),repeat_exact=True,private_network_pid_namespace=True,cases=out)
 text=json.dumps(r,indent=2,sort_keys=True)+'\n';p=H/'RUST-REFERENCE.json'
 if write:p.write_text(text)
 else:assert p.read_text()==text
 print('original exact differential',r['output_sha256'],flush=True);return r
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--stage',type=Path,required=True);p.add_argument('--input',type=Path,required=True);p.add_argument('--rustc',type=Path,required=True);p.add_argument('--write',action='store_true');a=p.parse_args();run(a.stage,a.input,a.rustc,a.write)
