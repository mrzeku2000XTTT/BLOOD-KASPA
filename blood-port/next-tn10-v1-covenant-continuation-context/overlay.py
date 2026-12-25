#!/usr/bin/env python3
"""Bounded stable v1 user-lane extension of existing Blood context/interpreter."""
import hashlib,runpy
from pathlib import Path
H=lambda b:hashlib.sha256(b).hexdigest()
COV='2d3df527e258b85b8819e90aabdca3a3531e15e23e6c336b1881fe53f4539f7d'
BASE='46604bdb2d86a38a4868a7de4497eae3d9aaad603ff2de35d1309c0731a6e9cf'
PREV='f3f0a23708e876cdb889895a2c597108cb54107eb96a2cca2a880bccb1d2c4f6'
GENERATED='7a3573984f24771f5a0715a643e8bee6a2e641ed2f2596fe3f95331659c18593'
def apply(cov:bytes,interpret:bytes,previous:Path):
 assert H(cov)==COV and H(interpret)==BASE and H(previous.read_bytes())==PREV
 c=cov.decode()
 old='    if tx.gas!=0{return .Err(.UnsupportedGas)}\n    for b in tx.subnet{if b!=0{return .Err(.UnsupportedSubnet)}}'
 # The earlier exact isolation check has already enforced v1 user-lane
 # namespace shape, gas only in non-system lanes and no coinbase inputs.
 # This removes an artificial native-only lab cap, not a consensus rule.
 new='''    // Isolation above has checked the actual v1 namespace and gas rules.
    // The contextual validator applies the same UTXO rules to user lanes.
    // Retain the explicit non-coinbase boundary of this ordinary-tx review.
    if tx.subnet[0]==1 {
        let coinbase=true
        for i in 1..20{if tx.subnet[i]!=0{coinbase=false}}
        if coinbase{return .Err(.UnsupportedSubnet)}
    }'''
 assert c.count(old)==1
 c=c.replace(old,new,1).replace('namespace kaspa.covenant','namespace kaspa.tn10_v1_lane_context',1)
 s=runpy.run_path(str(previous),run_name='previous_overlay')['apply'](interpret)
 assert H(s.encode())==GENERATED
 s=s.replace('namespace kaspa.tn10_covenant_script','namespace kaspa.tn10_v1_lane_script',1).replace('kaspa.covenant.','kaspa.tn10_v1_lane_context.')
 s+='''
// Scope: actual ordinary v1 user lanes, with supplied historical/synthetic
// content only. Independent current accepted-past authority is NOT created.
pub struct LaneInput{pub execution:Execution,pub schnorr_all:Vec<u8>}
pub struct LaneReview{
    pub fee:u64,pub storage_mass:u64,pub inputs:Vec<LaneInput>,
    pub shared:Vec<kaspa.tn10_v1_lane_context.SharedContext>,
    pub content_only:bool,pub current_authority:bool
}
pub fn review_lane_content(tx:kaspa.validation.Tx,view:[kaspa.context_validation.UtxoEntry],ctx:kaspa.v1_context.V1Context)->Result<LaneReview,Error>{
    if tx.version!=1{return .Err(.Covenant(.UnsupportedVersion(tx.version)))}
    let iso=kaspa.validation.validate(tx,kaspa.validation.default_limits())
    if iso is .Err(e){return .Err(.Covenant(.Isolation(e)))}
    let user=false
    for i in 1..4{if tx.subnet[i]!=0{user=true}}
    if !user{return .Err(.Covenant(.UnsupportedSubnet))}
    let c=check_general(tx,view,ctx)?
    let checks:Vec<LaneInput>=[]
    for i in 0..tx.inputs.len(){
        let r=run_checked(tx,view,ctx,c,i)?
        let .Ok(d)=kaspa.script_crypto.schnorr_digest(c.dtx,i,1) else{return .Err(.DigestFailure)}
        if !r.content_only||r.current_authority{return .Err(.CurrentAuthorityUnavailable)}
        checks.push(LaneInput{execution:move r,schnorr_all:move d})
    }
    .Ok(LaneReview{fee:c.fee,storage_mass:c.storage_mass,inputs:move checks,shared:c.shared.clone(),content_only:true,current_authority:false})
}
'''
 return c,s
