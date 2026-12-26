#!/usr/bin/env python3
from pathlib import Path
import argparse,hashlib,shutil,sys
H=Path(__file__).resolve().parent;P=H.parent;OLD=P/'archive-dynamic-joint-rpc-range';sys.dont_write_bytecode=True
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def exact(p,h):assert sha(p)==h,(p,sha(p));return p
def rep(s,a,b):assert s.count(a)==1,(a,s.count(a));return s.replace(a,b)
def ledger(root):return ''.join(f'{sha(p)}  {p.relative_to(root)}\n'for p in sorted(root.rglob('*'))if p.is_file())
def retain_acceptance(root):
 # Retain actual original per-source accepted transaction records that the
 # existing validated native sequence engine consumed. No second replay,
 # nothing derived from unverified wire or from total block-body count.
 f=exact(root/'integrated/replay.blood','d28ad439888c1067df6d059f92dc1e9ec18d223a74f82bc0128f594b030393be');s=f.read_text();s=rep(s,'pub struct Proof {','''pub struct AcceptedSource{pub source_id:Vec<u8>,pub entries:Vec<kaspa.active_sequence.Accepted>}
priv struct PriorAccepted{branches:Vec<kaspa.active_sequence.Branch>,records:Vec<Vec<AcceptedSource>>}
pub struct Proof {''')
 s=rep(s,' priv branches:Vec<kaspa.active_sequence.Branch>',' priv branches:Vec<kaspa.active_sequence.Branch>,priv records:Vec<Vec<AcceptedSource>>')
 s=rep(s,'pub fn earlier(p:Proof)->kaspa.archive_ordinary_extended.Proof{p.earlier.clone()}','''pub fn earlier(p:Proof)->kaspa.archive_ordinary_extended.Proof{p.earlier.clone()}
pub fn accepted_sources(p:Proof,row:u64)->Option<Vec<AcceptedSource>>{
 if row==0||row>=p.records.len(){return .None};.Some(p.records[row].clone())
}
priv fn retain_sources(s:[kaspa.active_sequence.Source])->Vec<AcceptedSource>{
 let out:Vec<AcceptedSource>=[];for x in s{out.push(AcceptedSource{source_id:x.id.clone(),entries:x.accepted.clone()})};move out
}''')
 s=rep(s,'ctx:Vec<kaspa.archive_context.ContextRow>,p:kaspa.archive_ordinary_extended.Proof)->Option<Vec<kaspa.active_sequence.Branch>>{','ctx:Vec<kaspa.archive_context.ContextRow>,p:kaspa.archive_ordinary_extended.Proof)->Option<PriorAccepted>{')
 s=rep(s,'let branches:Vec<kaspa.active_sequence.Branch>=[first]','let branches:Vec<kaspa.active_sequence.Branch>=[first];let records:Vec<Vec<AcceptedSource>>=[[]]')
 s=rep(s,'let t=checked_branch(e,branches,c,sources)?','let t=checked_branch(e,branches,c,sources.clone())?;if kaspa.active_sequence.receipt(t).accepted_count!=n+1{return .None}')
 s=rep(s,'branches.push(move s)\n }\n .Some(move branches)','branches.push(move s);records.push(retain_sources(sources))\n }\n .Some(PriorAccepted{branches:move branches,records:move records})')
 s=rep(s,'let .Some(branches)=previous_branch(engine,seed,ctx,prior) else{return .Err(.Sequence(221))}','let .Some(prev)=previous_branch(engine,seed,ctx,prior) else{return .Err(.Sequence(221))};let branches=prev.branches.clone();let records=prev.records.clone()')
 s=rep(s,'let .Some(t)=checked_branch(engine,branches,c,sources) else{return .Err(.Sequence(row))}','let .Some(t)=checked_branch(engine,branches,c,sources.clone()) else{return .Err(.Sequence(row))};if kaspa.active_sequence.receipt(t).accepted_count!=kaspa.historical_later.accepted_count(p)+1{return .Err(.Sequence(row))}')
 s=rep(s,'bounds.push(move next);branches.push(move branch)','bounds.push(move next);branches.push(move branch);records.push(retain_sources(sources))')
 s=rep(s,'branches:move branches})','branches:move branches,records:move records})')
 f.write_text(s)
 # Cross-bind retained records to the exact original bodies when constructing
 # the existing sealed History. Private field, no source injection issuer.
 f=exact(root/'bridge/bridge.blood','6bf674267b489b89d162e030cca6b10920fb040c7df8d6174ba966ee2f89b9aa');s=f.read_text();s=rep(s,'pub struct History {priv blocks:Vec<Block>,priv snapshots:Vec<Snapshot>}','pub struct History {priv blocks:Vec<Block>,priv snapshots:Vec<Snapshot>,priv accepted:Vec<Vec<kaspa.archive_ordinary_later.AcceptedSource>>}')
 s=rep(s,'pub fn count(h:History)->u64{h.blocks.len()}','''pub fn count(h:History)->u64{h.blocks.len()}
pub fn accepted_records(h:History,row:u64)->Option<Vec<kaspa.archive_ordinary_later.AcceptedSource>>{
 if row==0||row>=h.accepted.len(){return .None};.Some(h.accepted[row].clone())
}''')
 s=rep(s,'let snapshots:Vec<Snapshot>=[Snapshot{row:0,rows:[]}]','let snapshots:Vec<Snapshot>=[Snapshot{row:0,rows:[]}];let accepted:Vec<Vec<kaspa.archive_ordinary_later.AcceptedSource>>=[[]]')
 s=rep(s,'        blocks.push(move b)','''        let .Some(groups)=kaspa.archive_ordinary_later.accepted_sources(replay,row) else{return .Err(.Binding(row))}
        if groups.len()==0||groups[0].source_id!=pm.id{return .Err(.Binding(row))}
        if merges is .Some(m){if m.len()!=groups.len(){return .Err(.Binding(row))}}
        let seen:Vec<Vec<u8>>=[]
        for i in 0..groups.len(){
            let group=groups[i];let .Some(sr)=id_index(blocks,group.source_id) else{return .Err(.Binding(row))}
            if merges is .Some(m){if m[i]!=sr{return .Err(.Binding(row))}}
            let origin=blocks[sr];if i==0&&(group.entries.len()==0||group.entries[0].ordinal!=0){return .Err(.Binding(row))}
            let prev:Option<u64>=.None
            for j in 0..group.entries.len(){
                let a=group.entries[j]
                if a.ordinal>=origin.transaction_ids.len()||origin.transaction_ids[a.ordinal]!=a.id||seen.contains(a.id)||(a.ordinal==0&&(i!=0||j!=0)){return .Err(.Binding(row))}
                if prev is .Some(x){if x>=a.ordinal{return .Err(.Binding(row))}}
                prev=.Some(a.ordinal);seen.push(a.id.clone())
            }
        }
        accepted.push(groups);blocks.push(move b)''')
 s=rep(s,'History{blocks:move blocks,snapshots:move snapshots}','History{blocks:move blocks,snapshots:move snapshots,accepted:move accepted}')
 f.write_text(s)
def overlay(root,record=False):
 exact(OLD/'STAGED-SHA256.txt','9bbab42496239bfc6495f7264b389e46920c2e6df84b200503e77aed6e93f825');assert ledger(root)==(OLD/'STAGED-SHA256.txt').read_text()
 retain_acceptance(root)
 d=root/'dynamic-receiver';shutil.copyfile(H/'acceptance.blood',d/'joint_rpc_acceptance.blood')
 f=d/'joint_rpc_query.blood';s=f.read_text()
 s=rep(s,'priv struct QOp{hash:Vec<u8>,large:bool,confirmation:bool}','priv struct QOp{hash:Vec<u8>,large:bool,confirmation:bool,min_confirm:u64}')
 s=rep(s,'let seen=false;let conf=false;let boolfield','let seen=false;let conf=false;let min_confirm:u64=0;let boolfield')
 s=rep(s,'if conf{return .None};conf=true','if conf{return .None};conf=true;min_confirm=v.n')
 s=rep(s,'QOp{hash:move hash,large:big,confirmation:conf}','QOp{hash:move hash,large:big,confirmation:conf,min_confirm:min_confirm}')
 a=s.index('priv fn qchain(');b=s.index('priv fn qdispatch',a)
 s=s[:a]+'''priv fn qchain(v:QView,r:QReq,op:QOp)->Result<Vec<u8>,QError>{qchain_verified(v,r,op)}
'''+s[b:];f.write_text(s)
 f=d/'joint_rpc_service.blood';s=rep(f.read_text(),'let count=if rev==1{11u64}else{8u64}','let count=if rev==1{7u64}else{5u64}')
 s=rep(s,' let m=z.state.physical.marker;let method=', ''' let .Some(t)=acceptance_table(v) else{return 2}
 mark("DYNAMIC ARCHIVE ACCEPTANCE TABLE rows=${t.rows} groups=${t.groups} acceptedIds=${t.ids} emptyGroups=${t.empty} pin=${hex(t.pin)} currentAuthority=false\n")?
 let m=z.state.physical.marker;let method=''');f.write_text(s)
 t=ledger(root);out=H/'STAGED-SHA256.txt'
 if record:out.write_text(t)
 else:assert out.read_text()==t
 print('Exact original archived accepted RPC source retention stage',len(t.splitlines()),flush=True)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',type=Path,required=True);a.add_argument('--base',type=Path,required=True);a.add_argument('--record',action='store_true');o=a.parse_args();shutil.copytree(o.base,o.stage);overlay(o.stage,o.record)
