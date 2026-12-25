"""Exact checked extraction of the prior proof-request body.

Refactor only the previously tested shell of the native command: move its
existing proof and threshold checks to a typed, pure function over one
already-open startup view. Check exact markers and never skip unknown code.
"""
import re
def factor(text):
 prefix,cmd=text.split('pub fn proof_request_command()->u8 needs {std.sys.Fs,std.sys.Env,std.sys.Stdio}{\n')
 marker=' let .Ok(receipt)=source_view(x,v)'
 start=cmd.index(marker);before=cmd[:start];payload=cmd[start:cmd.index(' emit("{')]
 # Only effectful locator-file read moves to wrapper. The exact session,
 # proof, genesis, header binding, thresholds and request codec remain.
 line=' let .Ok(f)=locator_file(args[5],args[6]) else{return err("Pinned locator refused")}\n'
 assert payload.count(line)==1;payload=payload.replace(line,'')
 assert 'args[' not in payload
 lines=re.sub(r'return err\(("[^"]+")\)',r'return .Err(\1)',payload)
 assert 'err(' not in lines
 assert lines.count('return .Err(')==18,lines.count('return .Err(')
 old_emit=cmd[cmd.index(' emit("{'):].strip()
 # Verify exactly previous JSON fields are retained using Receipt values.
 swap={'st.target':'r.target','h.pruning_point':'r.declared_point','st.source_pin':'r.source','snap.lifecycle_digest':'r.lifecycle',
       'x.roster.clock':'r.clock','h.blue_score':'r.blue_score','h.blue_work_be':'r.blue_work','depth':'r.depth','finality_ms':'r.finality_ms','req':'r.request'}
 for a,b in swap.items():
  old_emit=old_emit.replace('${'+a+'}','${'+b+'}').replace('quote('+a+')','quote('+b+')')
 assert not any('quote('+a+')' in old_emit or '${'+a+'}' in old_emit for a in swap)
 return prefix+'''
struct RequestPlanReceipt{
 target:Vec<u8>,declared_point:Vec<u8>,source:Vec<u8>,generation:Vec<u8>,lifecycle:Vec<u8>,
 clock:u64,blue_score:u64,blue_work:Vec<u8>,depth:u64,finality_ms:u64,request:Vec<u8>
}
priv fn proof_request_view(x:RuntimeSource,v:kaspa.tn10_node_startup.View,f:[u8])->Result<RequestPlanReceipt,str>{
'''+lines+'''
 .Ok(RequestPlanReceipt{target:st.target.clone(),declared_point:h.pruning_point.clone(),source:st.source_pin.clone(),generation:kaspa.tn10_sync_progress.generation_digest(recovered),lifecycle:snap.lifecycle_digest.clone(),clock:x.roster.clock,blue_score:h.blue_score,blue_work:h.blue_work_be.clone(),depth:depth,finality_ms:finality_ms,request:move req})
}
pub fn proof_request_command()->u8 needs {std.sys.Fs,std.sys.Env,std.sys.Stdio}{
'''+before+line+'''
 let a=proof_request_view(x,v,f)
 let .Ok(r)=a else{if a is .Err(e){return err(e)};return err("Pruning proof request plan unavailable")}
 '''+old_emit+'\n'
