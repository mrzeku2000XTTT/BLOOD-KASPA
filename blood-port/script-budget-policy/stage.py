"""Preserve prior chain-opcode overlay; add only tag+meter boundary."""
from pathlib import Path
import importlib.util,sys,hashlib,shutil
H=Path(__file__).resolve().parent;P=H.parent/'chain-seq-script-context'
def one(s,a,b):
 assert s.count(a)==1,(a,s.count(a));return s.replace(a,b)
def stage(d):
 d=Path(d)
 spec=importlib.util.spec_from_file_location('prior_stage',P/'stage.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);m.stage(d,False)
 p=d/'exec/general_overlay.blood';raw=p.read_bytes()
 assert hashlib.sha256(raw).hexdigest()=='e65705d34262dc079aa39a1a667668481d5da1cd4923cfd1df457a4b8fa911f9'
 s=raw.decode();s=one(s,'namespace kaspa.chain_seq_script','namespace kaspa.script_budget_vm')
 s=one(s,'ZkUnsupported,V0CovenantUnsupported','ZkUnsupported,ZkTag(kaspa.script_budget.TagError),ZkVerifierUnavailable(u8,u64),V0CovenantUnsupported')
 s=one(s,'    if c==0xa6{return .Err(.ZkUnsupported)}\n','')
 s=one(s,'||is_hash(c)||is_covenant(c)','||c==0xa6||is_hash(c)||is_covenant(c)')
 s=one(s,'    if !active(s) {return .Ok(0)}\n','''    if !active(s) {return .Ok(0)}
    if c==0xa6{
        let raw=pop(mut s.stack)?
        let r=kaspa.script_budget.parse_tag(raw)
        if r is .Err(e){return .Err(.ZkTag(e))}
        let .Ok(tag)=r else{return .Err(.LabLimit)}
        charge(mut s,kaspa.script_budget.tag_cost(tag))?
        // Exact tag and budget gate, but no deprecated proof verifier is
        // available. Never return true or call a synthetic verifier.
        return .Err(.ZkVerifierUnavailable(kaspa.script_budget.tag_code(tag),s.used))
    }
''')
 out=d/'budget';out.mkdir()
 for f in ('package.blood','budget.blood','tests.blood','vectors.blood'):shutil.copyfile(H/f,out/f)
 (out/'vm_overlay.blood').write_text(s)
 legacy=(d/'exec/legacy.blood').read_text()
 (out/'legacy.blood').write_text(one(legacy,'namespace kaspa.chain_seq_script','namespace kaspa.script_budget_vm'))
 p=d/'workspace.blood';p.write_text(one(p.read_text(),'members:[','members:["budget",'))
if __name__=='__main__':stage(Path(sys.argv[1]))
