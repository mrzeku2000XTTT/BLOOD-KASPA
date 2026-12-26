#!/usr/bin/env python3
from pathlib import Path
import hashlib,json,argparse
H=Path(__file__).resolve().parent
def gen():
 r=json.loads((H/'RUST-REFERENCE.json').read_text())
 def vec(v):return '['+','.join(str(x)+'u64' for x in v)+']'
 def boolb(x):return str(x).lower()
 out=['namespace kaspa.scalable_proof','test "original archive pruning worker and exact modeled metadata trace"{','provide {std.sys.Host}{','let .Ok(raw)=try std.sys.Fs.read_regular_bounded_nofollow("archive-source.bin",MAX_SOURCE) else{assert false;return}','let pin=unhex(b"27a1673fe21f4bb2a01d1c04745a28d48737b0291a0ce3f47992eadd532c70a2")','let .Ok(w)=open_pruning_workflow(raw.view_of(),pin) else{assert false;return}']
 for i,c in enumerate(r['cases']):
  a=c['input'];o=c['output'];ms='.None'if a['retention_ms'] is None else f'.Some({a["retention_ms"]}u64)'
  out.append(f'let s{i}=WorkflowStart{{history:{vec(a["history"])},position:{a["position"]},retention_root:{a["root"]},checkpoint:{a["checkpoint"]},archival:{boolb(a["archival"])},retention_ms:{ms}}}')
  msgs=','.join('WorkflowMessage{sink:%s,transitional:%s,stop_after:%su64}'%(x['sink'],boolb(x['transition']),x['stop'])for x in a['messages'])
  out.append(f'let .Ok(q{i})=audit_workflow(w,s{i},[{msgs}]) else{{assert false;return}}')
  keys={'point':'point','position':'position','retention_root':'root','checkpoint':'checkpoint','index':'index','events':'events','diff_batches':'diffs','movements':'moves','prune_callbacks':'prune_calls'}
  out.append('assert '+'&&'.join(f'q{i}.{k}=={o[v]}'for k,v in keys.items()))
  out.append(f'assert q{i}.history=={vec(o["history"])}&&q{i}.trace==unhex(b"{o["trace"]}")')
  out.append(f'assert q{i}.pending_position=={boolb(o["point"]!=o["position"])}&&q{i}.pending_retention=={boolb(o["root"]!=o["checkpoint"])}&&!q{i}.observed_status&&!q{i}.physical_root_verified&&!q{i}.current_allowed')
 out+=['let .Some(row)=depth_row(w.history,657) else{assert false;return}',
       'let stable=WorkflowStart{history:[0u64],position:0,retention_root:0,checkpoint:0,archival:false,retention_ms:.None}',
       'let .Ok(plan)=plan_pruning_move(w,stable,657,row.id) else{assert false;return}',
       'let review=pruning_move_review(plan)',
       'assert review.points==[206u64]&&review.chain.len()==67&&review.chain[66]==206&&review.sink==657&&review.virtual_blue==658&&review.next_retention_root==206&&!review.physical_write&&!review.current_allowed',
       'assert current_pruning_move(plan) is .Err(.Authority)',
       'assert plan_pruning_move(w,stable,657,Vec.filled(32,0u8)) is .Err(.Binding)',
       'let lag=WorkflowStart{history:[0u64,206u64],position:0,retention_root:206,checkpoint:0,archival:false,retention_ms:.None}',
       'assert plan_pruning_move(w,lag,657,row.id) is .Err(.Recovery)',
       'let bad=WorkflowStart{history:[0u64,655u64],position:655,retention_root:655,checkpoint:655,archival:false,retention_ms:.None}',
       'assert audit_workflow(w,bad,[]) is .Err(.Layout)',
       'let wrong=WorkflowStart{history:[0u64,206u64],position:655,retention_root:206,checkpoint:206,archival:false,retention_ms:.None}',
       'assert audit_workflow(w,wrong,[]) is .Err(.Ancestry)',
       'assert audit_workflow(w,stable,[WorkflowMessage{sink:656,transitional:false,stop_after:18446744073709551615u64},WorkflowMessage{sink:657,transitional:true,stop_after:18446744073709551615u64},WorkflowMessage{sink:855,transitional:false,stop_after:18446744073709551615u64}]) is .Err(.Recovery)',
       '}', '}']
 return '\n'.join(out)+'\n'
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--check',action='store_true');x=a.parse_args();p=H/'native_tests.blood';s=gen()
 if x.check:assert s==p.read_text()
 else:p.write_text(s)
 print('generated assertions',hashlib.sha256(s.encode()).hexdigest())
