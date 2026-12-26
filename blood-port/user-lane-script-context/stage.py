"""Minimal prior exact covenant+budget VM overlay, preserving native APIs."""
from pathlib import Path
import hashlib,runpy,sys,shutil
H=Path(__file__).resolve().parent;P=H.parent/'script-budget-policy'
def one(s,a,b):
 assert s.count(a)==1,(a,s.count(a));return s.replace(a,b)
def stage(d):
 d=Path(d);runpy.run_path(str(P/'stage.py'),run_name='prior_budget')['stage'](d)
 p=d/'cov/covenant.blood';data=p.read_bytes()
 assert hashlib.sha256(data).hexdigest()=='2d3df527e258b85b8819e90aabdca3a3531e15e23e6c336b1881fe53f4539f7d'
 s=data.decode()
 sig='pub fn check_context(tx:kaspa.validation.Tx,view:[kaspa.context_validation.UtxoEntry],current:kaspa.v1_context.V1Context)->Result<Context,Rule>{'
 s=one(s,sig,'''pub fn check_context(tx:kaspa.validation.Tx,view:[kaspa.context_validation.UtxoEntry],current:kaspa.v1_context.V1Context)->Result<Context,Rule>{
    check_context_scope(tx,view,current,false)
}
// New diagnostic only: user-lane shape/gas/version are checked FIRST by
// the existing pinned isolation gate; no caller-supplied lane parameters.
pub fn check_lane_context(tx:kaspa.validation.Tx,view:[kaspa.context_validation.UtxoEntry],current:kaspa.v1_context.V1Context)->Result<Context,Rule>{
    check_context_scope(tx,view,current,true)
}
priv fn check_context_scope(tx:kaspa.validation.Tx,view:[kaspa.context_validation.UtxoEntry],current:kaspa.v1_context.V1Context,lane:bool)->Result<Context,Rule>{''')
 s=one(s,'''    if tx.gas!=0{return .Err(.UnsupportedGas)}
    for b in tx.subnet{if b!=0{return .Err(.UnsupportedSubnet)}}''','''    if lane {
        // Exact user-lane shape: valid v1 namespace must not be the reserved
        // 19-zero-tail system form. Isolation checked the final 16 zeros.
        if tx.subnet[1]==0&&tx.subnet[2]==0&&tx.subnet[3]==0{return .Err(.UnsupportedSubnet)}
    }else{
        if tx.gas!=0{return .Err(.UnsupportedGas)}
        for b in tx.subnet{if b!=0{return .Err(.UnsupportedSubnet)}}
    }''')
 step_sig="""pub fn covenant_step(tx:kaspa.validation.Tx,view:[kaspa.context_validation.UtxoEntry],current:kaspa.v1_context.V1Context,
    source_input:Option<u64>,code:u8,stack:[Vec<u8>],remaining_units:u64)->Result<Step,Rule>{"""
 s=one(s,step_sig,step_sig+"""
    covenant_step_scope(tx,view,current,source_input,code,stack,remaining_units,false)
}
pub fn lane_covenant_step(tx:kaspa.validation.Tx,view:[kaspa.context_validation.UtxoEntry],current:kaspa.v1_context.V1Context,
    source_input:Option<u64>,code:u8,stack:[Vec<u8>],remaining_units:u64)->Result<Step,Rule>{
    covenant_step_scope(tx,view,current,source_input,code,stack,remaining_units,true)
}
priv fn covenant_step_scope(tx:kaspa.validation.Tx,view:[kaspa.context_validation.UtxoEntry],current:kaspa.v1_context.V1Context,
    source_input:Option<u64>,code:u8,stack:[Vec<u8>],remaining_units:u64,lane:bool)->Result<Step,Rule>{""")
 s=one(s,'    let c=check_context(tx,view,current)?\n    input_ok(c,src)?','    let c=check_context_scope(tx,view,current,lane)?\n    input_ok(c,src)?')
 p.write_text(s)
 raw=(d/'budget/vm_overlay.blood').read_bytes();assert hashlib.sha256(raw).hexdigest()=='165697b4624dca9596a5abed7f3993f0fa47c5f62eabb950f5b777d35c92382f'
 out=d/'lane';out.mkdir()
 for f in ('package.blood','lane.blood','tests.blood','vectors.blood'):shutil.copyfile(H/f,out/f)
 vm=one(raw.decode(),'namespace kaspa.script_budget_vm','namespace kaspa.user_lane_script')
 vm=one(vm,'let r=kaspa.covenant.covenant_step(tx,view,ctx,.Some(input),c,s.stack,s.limit-s.used)','''let r=if tx.subnet[1]!=0||tx.subnet[2]!=0||tx.subnet[3]!=0 {
            kaspa.covenant.lane_covenant_step(tx,view,ctx,.Some(input),c,s.stack,s.limit-s.used)
        }else{kaspa.covenant.covenant_step(tx,view,ctx,.Some(input),c,s.stack,s.limit-s.used)}''')
 (out/'vm_overlay.blood').write_text(vm)
 (out/'legacy.blood').write_text(one((d/'budget/legacy.blood').read_text(),'namespace kaspa.script_budget_vm','namespace kaspa.user_lane_script'))
 w=d/'workspace.blood';w.write_text(one(w.read_text(),'members:[','members:["lane",'))
if __name__=='__main__':stage(Path(sys.argv[1]))
