#!/usr/bin/env python3
from pathlib import Path
import argparse
from run_reference import compare
H=Path(__file__).resolve().parent
def gen(stage):
 r=compare(stage);s='''namespace kaspa.scalable_proof
test "actual archived pruning identities modeled status original Rust finality parity"{
 provide {std.sys.Host}{
 let .Ok(raw)=try std.sys.Fs.read_regular_bounded_nofollow("archive-source.bin",MAX_SOURCE) else{assert false;return}
 let pin=unhex(b"27a1673fe21f4bb2a01d1c04745a28d48737b0291a0ce3f47992eadd532c70a2")
 let .Ok(src)=open_archive(raw.view_of(),pin) else{assert false;return}
 let .Ok(h)=open_depth_history(src,pin) else{assert false;return}
'''
 for i,x in enumerate(r['cases']):
  names=['Missing','Invalid','HeaderOnly','UtxoPending','Disqualified','UtxoValid']
  v='['+','.join(f'ModeledPruningStatus{{row:{q}u64,status:.{names[t]}}}'for q,t in x['history'])+']'
  s+=f''' let .Ok(a{i})=reference_anchor(h,{x['tip']},pin) else{{assert false;return}}
 let .Ok(q{i})=reference_status_finality(h,a{i},{v}) else{{assert false;return}}
 assert q{i}.local_tip=={x['tip']}&&q{i}.processing_point=={x['point']}&&q{i}.virtual_finality=={x['vf']}&&q{i}.double_finality=={x['vff']}&&q{i}.last_status_known=={x['last']}
 assert q{i}.modeled_violation=={str(x['violation']).lower()}&&q{i}.no_known_status=={str(x['last']==3056).lower()}&&!q{i}.actual_block_status_authenticated&&!q{i}.live_finality_decision
 assert status_finality_authority(q{i}) is .Err(.MissingStatusAuthority)
'''
 s+=''' let .Ok(a)=reference_anchor(h,320,pin) else{assert false;return}
 assert reference_status_finality(h,a,[ModeledPruningStatus{row:602,status:.HeaderOnly}]) is .Err(.Binding)
 assert reference_status_finality(h,a,[ModeledPruningStatus{row:1,status:.HeaderOnly}]) is .Err(.Pruning)
 assert reference_status_finality(h,a,[ModeledPruningStatus{row:0,status:.HeaderOnly},ModeledPruningStatus{row:0,status:.Invalid}]) is .Err(.Pruning)
 }
}
'''
 return s
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--rust-stage',required=True,type=Path);a.add_argument('--check',action='store_true');x=a.parse_args();s=gen(x.rust_stage);p=H/'native_tests.blood'
 if x.check:assert p.read_text()==s
 else:p.write_text(s)
 print('actual original status fixture unchanged' if x.check else 'generated actual original status fixture')
