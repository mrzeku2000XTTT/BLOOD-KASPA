from pathlib import Path
import argparse,json,hashlib,runpy,subprocess,os,gzip
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent;sha=lambda b:hashlib.sha256(b).hexdigest()
def main(out,rustc,write=False):
 out.mkdir(parents=True,exist_ok=True);e=runpy.run_path(str(P/'contextual-rust-reference-differential/stage_reference.py'))['extract'];pins={}
 def extract(p,ms):
  b=(R/p).read_bytes();pins[p]=sha(b);return '\n'.join(e(b.decode(),m)for m in ms).replace('pub(super) fn','pub(crate) fn')
 u='consensus/src/pipeline/virtual_processor/utxo_validation.rs';p='consensus/src/pipeline/virtual_processor/processor.rs'
 (out/'qualification.rs').write_text('impl Processor{\n'+extract(u,['pub(super) fn verify_expected_utxo_state<','fn verify_header_pruning_point(','fn verify_coinbase_transaction('])+'\n}\n')
 (out/'commit_selected.rs').write_text('impl Processor{\n'+extract(p,['fn commit_utxo_state(','fn calculate_and_commit_virtual_state(','pub(super) fn calculate_virtual_state(','fn commit_virtual_state('])+'\n}\n')
 f=json.load(open(H/'FIXTURES.json'));v=f['virtual_657'];b=next(x for x in f['body_rows']if x['row']==657);old=f['lane_seed_656'];src=R/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz'
 with gzip.open(src,'rt')as z:next(z);hs=[json.loads(next(z))['header']for _ in range(661)]
 assert hs[657]['hash']==b['id'] and hs[657]['utxoCommitment']==v['past_root'] and hs[657]['acceptedIdMerkleRoot']==v['past_sequence']
 row=['KBPVRF01',b['id'],v['past_root'],v['past_sequence'],hs[206]['hash'],hs[602]['hash'],hs[655]['hash'],hs[656]['hash'],*b['full_hashes'],v['parent_payload'],hs[v['parent_shortcut']]['hash'],v['root'],v['sequence'],v['daa'],v['bits'],v['pmt'],v['blue'],hs[657]['daaScore']]
 text=' '.join(map(str,row))+'\n';(out/'input.txt').write_text(text);(out/'reference.rs').write_text((H/'reference.rs').read_text())
 subprocess.run([str(rustc.resolve(strict=True)),'--edition=2024','-C','opt-level=1','-C','debuginfo=0',str(out/'reference.rs'),'-o',str(out/'reference')],check=True,env=dict(os.environ,RUSTC_BOOTSTRAP='1'))
 cmd=['unshare','--user','--map-root-user','--net','--pid','--fork','--kill-child=KILL',str(out/'reference'),str(out/'input.txt'),str(out/'out.bin')];subprocess.run(cmd,check=True);b=(out/'out.bin').read_bytes();subprocess.run(cmd,check=True);assert b==(out/'out.bin').read_bytes()and b[:8]==b'KBPVRF01'
 a=[int.from_bytes(b[j:j+8],'little')for j in range(8,len(b),8)];i=0;q=[];vs=[]
 for _ in range(7):
  m,g,s,n=a[i:i+4];i+=4;q.append(dict(mode=m,gate=g,pruning_sample_set=bool(s),trace=a[i:i+n]));i+=n
 for _ in range(3):
  m,g,n=a[i:i+3];i+=3;vs.append(dict(mode=m,gate=g,trace=a[i:i+n]));i+=n
 assert i==len(a)
 r=dict(scope='Exact original verify_expected_utxo_state, pruning and coinbase rule methods, commit_utxo_state batch and calculate_and_commit_virtual_state/calculate_virtual_state/commit_virtual_state. Actual source hash/numeric/spend/SMT-lane results from prior independent verified receipts supplied as explicit semantic adapters; native Blood independently derives narrow state, no actual full Rust crypto or DB.',source_pins=pins,input_sha256=sha(text.encode()),staged={p.name:sha(p.read_bytes())for p in sorted(out.glob('*.rs'))},output_sha256=sha(b),repeat_exact=True,qualification=q,virtual=vs)
 s=json.dumps(r,sort_keys=True,indent=2)+'\n';p=H/'RUST-REFERENCE.json';p.write_text(s)if write else None
 if not write:assert p.read_text()==s
 print('chain qualifiers',q,'virtual order',vs,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--rustc',type=Path,required=True);p.add_argument('--write',action='store_true');a=p.parse_args();main(a.out,a.rustc,a.write)
