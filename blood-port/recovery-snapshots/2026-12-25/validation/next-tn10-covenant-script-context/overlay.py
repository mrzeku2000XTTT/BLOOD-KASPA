#!/usr/bin/env python3
"""Generate precise new Blood interpreter source from immutable prior source.
No writes to any earlier package, no current authority from caller context."""
import hashlib
from pathlib import Path
BASE='46604bdb2d86a38a4868a7de4497eae3d9aaad603ff2de35d1309c0731a6e9cf'
def apply(raw:bytes)->str:
 assert hashlib.sha256(raw).hexdigest()==BASE
 s=raw.decode()
 def replace(a,b):
  nonlocal s
  assert s.count(a)==1,(a,s.count(a));s=s.replace(a,b,1)
 replace('namespace kaspa.general_script','namespace kaspa.tn10_covenant_script')
 replace('ChainAccessorUnavailable,ZkUnsupported,V0CovenantUnsupported,UnknownOpcode(u8)','ChainAccessorUnavailable,ZkUnsupported,V0CovenantUnsupported,UnknownOpcode(u8),LegacyCovenant(kaspa.tn10_covenant_authorization.Error),CurrentAuthorityUnavailable')
 replace('non_push_ops:u64,used_sigops:u64\n}', 'non_push_ops:u64,used_sigops:u64,content_only:bool,current_authority:bool\n}')
 replace('pub struct ProgramResult {fee:u64,storage_mass:u64,inputs:Vec<Execution>}','pub struct ProgramResult {fee:u64,storage_mass:u64,inputs:Vec<Execution>,content_only:bool,current_authority:bool}')
 replace('      non_push_ops:s.operations,used_sigops:s.sigops})','      non_push_ops:s.operations,used_sigops:s.sigops,content_only:true,current_authority:false})')
 replace('    if is_covenant(c){\n        if tx.version!=1{return .Err(.V0CovenantUnsupported)}','''    if is_covenant(c){
        if tx.version==0 {
            let r=kaspa.tn10_covenant_authorization.build_content(tx,view)
            if r is .Err(e){return .Err(.LegacyCovenant(e))}
            let .Ok(g)=r else{return .Err(.LabLimit)}
            // Previous single-op proof charges its result, but charge the
            // real executing VM at its actual used units in the outer step.
            let result=kaspa.tn10_covenant_authorization.step(g,.Some(input),c,s.stack,0)
            if result is .Err(e){return .Err(.LegacyCovenant(e))}
            let .Ok(step)=result else{return .Err(.LabLimit)}
            if step.allowed!=s.limit||step.live_admission{return .Err(.LabLimit)}
            s.stack=step.stack.clone()
            return .Ok(step.charged)
        }
        if tx.version!=1{return .Err(.V0CovenantUnsupported)}''')
 replace('        if view[j].covenant_id is .Some(_){return .Err(.V0CovenantUnsupported)}\n','')
 replace('let .Some(p)=kaspa.mass.plurality(e.script.len(),false) else{return .Err(.Covenant(.MassIncomputable))}', 'let .Some(p)=kaspa.mass.plurality(e.script.len(),e.covenant_id.is_some()) else{return .Err(.Covenant(.MassIncomputable))}')
 replace('        ids.push(.None);auth.push([])','        ids.push(e.covenant_id);auth.push([])')
 replace('    .Ok(kaspa.covenant.Context{input_ids:move ids,output_bindings:move bindings,auth_outputs:move auth,shared:[],genesis:[],','''    let g0=kaspa.tn10_covenant_authorization.build_content(tx,view)
    if g0 is .Err(e){return .Err(.LegacyCovenant(e))}
    let .Ok(g)=g0 else{return .Err(.LabLimit)}
    let shared:Vec<kaspa.covenant.SharedContext>=[]
    for i in 0..ids.len(){
        if ids[i] is .Some(id){
            let known=false
            for x in shared{if equal(x.id,id){known=true}}
            if !known{
                let group=kaspa.tn10_covenant_authorization.group_inputs(g,id)
                if group.len()==0{return .Err(.LabLimit)}
                shared.push(kaspa.covenant.SharedContext{id:id,input_indices:move group,output_indices:[]})
            }
        }
    }
    if shared.len()!=kaspa.tn10_covenant_authorization.group_count(g){return .Err(.LabLimit)}
    .Ok(kaspa.covenant.Context{input_ids:move ids,output_bindings:move bindings,auth_outputs:move auth,shared:move shared,genesis:[],''')
 replace('pub fn execute_input(', 'pub fn execute_content(')
 replace('pub fn validate_programs(', 'pub fn validate_content(')
 replace('.Ok(ProgramResult{fee:c.fee,storage_mass:c.storage_mass,inputs:move results})','.Ok(ProgramResult{fee:c.fee,storage_mass:c.storage_mass,inputs:move results,content_only:true,current_authority:false})')
 s+='''\n// Current input must originate in accepted prior state, not a caller view.
 // This current diagnostic binds the exact captured source, then refuses:
 // there is no independently authenticated current spent-output issuer.
pub fn execute_current(header:[u8],id:[u8],body:[Vec<u8>],ordinal:u64,input:u64)->Result<Execution,Error>{
    let .Ok(d)=kaspa.tn10_covenant_context.inspect_current(header,id,body,ordinal,input) else{return .Err(.CurrentAuthorityUnavailable)}
    if !d.selected_context_authenticated||!d.spent_output_authenticated||!d.opcode_execution_allowed||!d.live_admission{return .Err(.CurrentAuthorityUnavailable)}
    .Err(.CurrentAuthorityUnavailable)
}
'''
 return s
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 root=Path(__file__).resolve().parent.parent
 a.output.write_text(apply((root/'general-script-execution/general.blood').read_bytes()))
