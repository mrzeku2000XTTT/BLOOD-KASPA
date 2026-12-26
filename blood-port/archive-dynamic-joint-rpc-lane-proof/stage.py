#!/usr/bin/env python3
from pathlib import Path
import argparse,hashlib,shutil
H=Path(__file__).resolve().parent;P=H.parent;OLD=P/'archive-dynamic-joint-rpc-populated'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def exact(p,h):assert sha(p)==h,(p,sha(p));return p
def rep(s,a,b):assert s.count(a)==1,(a,s.count(a));return s.replace(a,b)
def ledger(root):return ''.join(f'{sha(p)}  {p.relative_to(root)}\n'for p in sorted(root.rglob('*'))if p.is_file())
def retain_lane_receipts(root):
 # Retain the exact native checked_branch receipt from each original
 # already verified immutable branch, no second replay. Genesis has
 # no selected-parent receipt. Opaque Proof and History unchanged in
 # issuance/authority: only read-only derived witness getter.
 f=exact(root/'integrated/replay.blood','ac8a5ac04dd9559c0c04f0a31e8a89e171b528536f55146f0274e9465882745f');s=rep(f.read_text(),'priv struct PriorAccepted{branches:Vec<kaspa.active_sequence.Branch>,records:Vec<Vec<AcceptedSource>>}','''pub struct LaneWitness{pub lanes:Vec<kaspa.active_sequence.Lane>,pub root:Vec<u8>,pub receipt:kaspa.active_sequence.Receipt}
priv struct PriorAccepted{branches:Vec<kaspa.active_sequence.Branch>,records:Vec<Vec<AcceptedSource>>,receipts:Vec<Option<kaspa.active_sequence.Receipt>>}''')
 s=rep(s,'priv records:Vec<Vec<AcceptedSource>>','priv records:Vec<Vec<AcceptedSource>>,priv receipts:Vec<Option<kaspa.active_sequence.Receipt>>')
 s=rep(s,'pub fn accepted_sources(p:Proof,row:u64)->Option<Vec<AcceptedSource>>{','''pub fn lane_witness(p:Proof,row:u64)->Option<LaneWitness>{
 if row==0||row>=p.branches.len()||row>=p.receipts.len(){return .None}
 let b=p.branches[row];let receipt=p.receipts[row].clone()?;let root=kaspa.active_sequence.root(b)
 if root!=receipt.lanes_root||kaspa.active_sequence.tip(b).sequence!=receipt.sequence{return .None}
 .Some(LaneWitness{lanes:kaspa.active_sequence.lanes(b),root:root,receipt:receipt})
}
pub fn accepted_sources(p:Proof,row:u64)->Option<Vec<AcceptedSource>>{''')
 s=rep(s,'let records:Vec<Vec<AcceptedSource>>=[[]]','let records:Vec<Vec<AcceptedSource>>=[[]];let receipts:Vec<Option<kaspa.active_sequence.Receipt>>=[.None]')
 s=rep(s,'branches.push(move s);records.push(retain_sources(sources))','branches.push(move s);records.push(retain_sources(sources));receipts.push(.Some(kaspa.active_sequence.receipt(t)))')
 s=rep(s,'PriorAccepted{branches:move branches,records:move records}','PriorAccepted{branches:move branches,records:move records,receipts:move receipts}')
 s=rep(s,'let records=prev.records.clone()','let records=prev.records.clone();let receipts=prev.receipts.clone()')
 s=rep(s,'bounds.push(move next);branches.push(move branch);records.push(retain_sources(sources))','bounds.push(move next);branches.push(move branch);records.push(retain_sources(sources));receipts.push(.Some(kaspa.active_sequence.receipt(t)))')
 s=rep(s,'branches:move branches,records:move records})','branches:move branches,records:move records,receipts:move receipts})');f.write_text(s)
 f=exact(root/'bridge/bridge.blood','055feb90d0595beb77b2460c473fe9c1c4fcf4736f4074cab70f4a15a20db9cb');s=rep(f.read_text(),'priv accepted:Vec<Vec<kaspa.archive_ordinary_later.AcceptedSource>>}','priv accepted:Vec<Vec<kaspa.archive_ordinary_later.AcceptedSource>>,priv lanes:Vec<Option<kaspa.archive_ordinary_later.LaneWitness>>}')
 s=rep(s,'pub fn count(h:History)->u64{h.blocks.len()}','''pub fn count(h:History)->u64{h.blocks.len()}
pub fn lane_witness(h:History,row:u64)->Option<kaspa.archive_ordinary_later.LaneWitness>{
 if row==0||row>=h.lanes.len(){return .None};h.lanes[row].clone()
}''')
 s=rep(s,'let accepted:Vec<Vec<kaspa.archive_ordinary_later.AcceptedSource>>=[[]]','let accepted:Vec<Vec<kaspa.archive_ordinary_later.AcceptedSource>>=[[]];let lanes:Vec<Option<kaspa.archive_ordinary_later.LaneWitness>>=[.None]')
 s=rep(s,'accepted.push(groups);blocks.push(move b)','''let .Some(w)=kaspa.archive_ordinary_later.lane_witness(replay,row) else{return .Err(.Binding(row))}
        if w.receipt.block.id!=b.id||w.receipt.block.blue!=b.blue||w.receipt.block.daa!=b.daa||
            w.receipt.block.selected!=pm.id||w.receipt.parent_sequence!=pm.sequence||w.receipt.sequence!=b.sequence||
            w.root!=w.receipt.lanes_root||w.lanes.len()!=w.receipt.active_after{return .Err(.Binding(row))}
        lanes.push(.Some(w));accepted.push(groups);blocks.push(move b)''')
 s=rep(s,'History{blocks:move blocks,snapshots:move snapshots,accepted:move accepted}','History{blocks:move blocks,snapshots:move snapshots,accepted:move accepted,lanes:move lanes}');f.write_text(s)
def overlay(root,record=False):
 exact(OLD/'STAGED-SHA256.txt','6ffa2cd2834d63bf445c1bfbf98864f497610cf75cb9205fc21e6762c59bf4c7');assert ledger(root)==(OLD/'STAGED-SHA256.txt').read_text()
 retain_lane_receipts(root)
 d=root/'dynamic-receiver';shutil.copyfile(H/'lane_proof.blood',d/'joint_rpc_lane_proof.blood')
 f=d/'package.blood';f.write_text(rep(f.read_text(),'deps:[','deps:[Dep{name:"kaspa_kip21_smt_proof_stream"},Dep{name:"kaspa_peer_pruning_wire_sync"},Dep{name:"kaspa_sequence_commit"},Dep{name:"kaspa_active_sequence_state"},'))
 f=d/'joint_rpc_service.blood';s=rep(f.read_text(),'priv view:QView,priv pop:PopTable,priv method:str','priv view:QView,priv pop:PopTable,priv lanes:LaneTable,priv method:str')
 s=rep(s,'else{qdispatch(h.view,r)}','else if r.field==1118{lane_rpc(h.view,r,h.lanes)}else{qdispatch(h.view,r)}')
 s=rep(s,'let m=z.state.physical.marker;let method=','''let .Some(lanes)=lane_table(v) else{return 2}
 mark("DYNAMIC ARCHIVE LANE TABLE rows=320 entries=${lanes.entries} one=${lanes.one} two=${lanes.two} pin=${hex(lanes.pin)} archivedFloor206=true currentAuthority=false\\n")?
 let m=z.state.physical.marker;let method=''')
 s=rep(s,'let count=if rev==1{9u64}else{7u64}','let count=if rev==1{16u64}else{5u64}')
 s=rep(s,'QHandler{view:move v,pop:pop.clone(),method:method.clone(),stats_method:stats_method.clone()}','QHandler{view:move v,pop:pop.clone(),lanes:lanes.clone(),method:method.clone(),stats_method:stats_method.clone()}');f.write_text(s)
 t=ledger(root);out=H/'STAGED-SHA256.txt'
 if record:out.write_text(t)
 else:assert out.read_text()==t
 print('Exact original archived lane proof RPC stage',len(t.splitlines()),flush=True)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',type=Path,required=True);a.add_argument('--base',type=Path,required=True);a.add_argument('--record',action='store_true');o=a.parse_args();shutil.copytree(o.base,o.stage);overlay(o.stage,o.record)
