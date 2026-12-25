#!/usr/bin/env python3
"""Extend immutable prior strict protobuf receiver to typed v1 covenants."""
from pathlib import Path
import hashlib
BASE='0a56827073f80b5202e08a9b1717df4c1fb4f9d277d3071c23ae6c57004b7ed5'
def apply(raw):
 assert hashlib.sha256(raw).hexdigest()==BASE
 s=raw.decode()
 def rep(a,b):
  nonlocal s
  assert s.count(a)==1,(a,s.count(a));s=s.replace(a,b,1)
 rep('namespace kaspa.peerblockbody','namespace kaspa.tn10_covenant_wire')
 rep('''    tx:kaspa.txlab.Tx,
    canonical:Vec<u8>,
    full_hash:Vec<u8>,
    id:Vec<u8>''','''    priv tx:kaspa.validation.Tx,
    priv canonical:Vec<u8>,
    priv full_hash:Vec<u8>,
    priv id:Vec<u8>,
    priv ignored_v0_covenants:u64''')
 rep('''    transactions:Vec<TxWitness>,
    hash_merkle_root:Vec<u8>''','''    priv transactions:Vec<TxWitness>,
    priv hash_merkle_root:Vec<u8>''')
 rep('''    header:kaspa.peerheader.HeaderWitness,
    body:BodyWitness''','''    priv header:kaspa.peerheader.HeaderWitness,
    priv body:BodyWitness''')
 rep('struct RawInput {point:Outpoint,script:Vec<u8>,seq:u64,commit:u64}', '''struct RawInput {point:Outpoint,script:Vec<u8>,seq:u64,commit:u64}
struct RawBinding{auth:u32,id:Option<Vec<u8>>}
struct RawOutput{value:u64,script_version:u16,script:Vec<u8>,binding:Option<RawBinding>}
// The v0 converter drops the covenant before semantic conversion. Parse
// only its bounded well-formed protobuf shape here; defer u16/32-byte checks.
fn raw_hash(data:[u8])->Option<Vec<u8>>{
    if data.len()==0{return .Some([])}
    let .Some(k)=varint(data,0) else{return .None}
    if k.value!=10{return .None}
    let .Some(s)=span(data,k.next) else{return .None}
    if s.end!=data.len()||s.end-s.start>128{return .None}
    .Some(cp(data[s.start..s.end]))
}
fn binding(data:[u8])->Option<RawBinding>{
    let p:u64=0;let seen:u64=0;let r=RawBinding{auth:0,id:.None}
    while p<data.len(){
        let .Some(k)=varint(data,p) else{return .None};p=k.next
        if k.value==8{
            if seen&1!=0{return .None};seen=seen|1
            let .Some(n)=varint(data,p) else{return .None};p=n.next
            if n.value>4294967295{return .None};r.auth=n.value.to_u32()
        }else if k.value==18{
            if seen&2!=0{return .None};seen=seen|2
            let .Some(s)=span(data,p) else{return .None};p=s.end
            let .Some(id)=raw_hash(data[s.start..s.end]) else{return .None};r.id=.Some(move id)
        }else{return .None}
    }
    .Some(move r)
}
fn bytes32(a:[u8])->Option<[u8;32]>{
    if a.len()!=32{return .None};let b:[u8;32]=[0u8;32];for i in 0..32{b[i]=a[i]};.Some(b)
}
fn bytes20(a:[u8])->Option<[u8;20]>{
    if a.len()!=20{return .None};let b:[u8;20]=[0u8;20];for i in 0..20{b[i]=a[i]};.Some(b)
}''')
 rep('fn output(data:[u8])->Option<kaspa.txlab.Output> {','fn output(data:[u8])->Option<RawOutput> {')
 rep('let out=kaspa.txlab.Output {value:0,script_version:0,script:[],has_covenant:false}','let out=RawOutput {value:0,script_version:0,script:[],binding:.None}')
 rep('if f==0 || f>2 { return .None } // covenant rejected, even if v0 would ignore it','if f==0 || f>3 { return .None }')
 rep('''            out.script_version=key.version
        } else { return .None }''','''            out.script_version=key.version
        } else if k.value==26 {
            let .Some(s)=span(data,p) else{return .None};p=s.end
            let .Some(c)=binding(data[s.start..s.end]) else{return .None}
            out.binding=.Some(move c)
        } else { return .None }''')
 rep('let tx=kaspa.txlab.Tx {version:0,inputs:[],outputs:[],lock_time:0,subnet:[],gas:0,payload:[],storage_mass:0}','let tx=kaspa.validation.Tx {version:0,inputs:[],outputs:[],lock_time:0,subnet:[0u8;20],gas:0,payload:[],storage_mass:0}')
 rep('let raw_inputs:Vec<RawInput>=[]','let raw_inputs:Vec<RawInput>=[]\n    let raw_outputs:Vec<RawOutput>=[]')
 rep('''                if tx.outputs.len()>=MAX_TX_COUNT { return .None }
                let .Some(x)=output(data[s.start..s.end]) else { return .None }
                tx.outputs.push(move x)''','''                if raw_outputs.len()>=MAX_TX_COUNT { return .None }
                let .Some(x)=output(data[s.start..s.end]) else { return .None }
                raw_outputs.push(move x)''')
 rep('tx.subnet=move x','let .Some(l)=bytes20(x) else{return .None};tx.subnet=l')
 rep('''    if tx.subnet.len()!=20 { return .None }
    for x in raw_inputs {
        if tx.version==0 && x.commit>255 { return .None }
        tx.inputs.push(kaspa.txlab.Input {
            transaction_id:cp(x.point.id),index:x.point.index,
            signature_script:cp(x.script),sequence:x.seq,
            sigops:if tx.version==0 { x.commit.to_u8() } else { 0 },
            budget:if tx.version==1 { x.commit.to_u16() } else { 0 }
        })
    }
    let .Some(canonical)=kaspa.txlab.preimage(tx,0) else { return .None }
    let .Some(full)=kaspa.txhash.full_hash(tx) else { return .None }
    let id_result=if tx.version==0 { kaspa.txhash.txid_v0(tx) } else { kaspa.txhash3.txid_v1(tx) }
    let .Some(id)=id_result else { return .None }
    .Some(TxWitness {tx:move tx,canonical:move canonical,full_hash:move full,id:move id})''','''    if seen&32==0{return .None}
    for x in raw_inputs {
        if tx.version==0 && x.commit>255 { return .None }
        let .Some(id)=bytes32(x.point.id) else{return .None}
        let commit:kaspa.validation.Commit=if tx.version==0{.Sigops(x.commit.to_u8())}else{.Budget(x.commit.to_u16())}
        tx.inputs.push(kaspa.validation.Input{transaction_id:id,index:x.point.index,signature_script:x.script.clone(),sequence:x.seq,commit:commit})
    }
    let ignored:u64=0
    // Final version may have appeared after every input/output.
    for x in raw_outputs{
        let cov:Option<kaspa.validation.Covenant>=.None
        if x.binding is .Some(c){
            if tx.version==0{ignored+=1}
            else{
                if c.auth>65535{return .None}
                let .Some(raw)=c.id else{return .None}
                let .Some(id)=bytes32(raw) else{return .None}
                cov=.Some(kaspa.validation.Covenant{authorizing_input:c.auth.to_u16(),id:id})
            }
        }
        tx.outputs.push(kaspa.validation.Output{value:x.value,script_version:x.script_version,script:x.script.clone(),covenant:cov})
    }
    let .Some(canonical)=kaspa.tn10_covenant_codec.preimage(tx,0) else{return .None}
    let .Some(c)=kaspa.tn10_covenant_codec.decode(canonical) else{return .None}
    .Some(TxWitness{tx:move tx,canonical:move canonical,full_hash:kaspa.tn10_covenant_codec.full_hash(c),id:kaspa.tn10_covenant_codec.id(c),ignored_v0_covenants:ignored})''')
 return s
