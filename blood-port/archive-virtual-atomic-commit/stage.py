#!/usr/bin/env python3
"""Exact prior accepted-index cold stage. Refactor only its private
ColdReader binding to validate staged immutable joint generations under
the sole new virtual-pointer guard. No prior source or data edited."""
from pathlib import Path
import argparse,hashlib,runpy,shutil,sys
H=Path(__file__).resolve().parent;P=H.parent;OLD=P/'archive-dynamic-accepted-index';sys.dont_write_bytecode=True
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def rep(s,a,b):assert s.count(a)==1,(a,s.count(a));return s.replace(a,b)
def patch(root):
 f=root/'dynamic-receiver/reader.blood';s=f.read_text()
 s=rep(s,'priv status:ColdReaderStatus}','priv status:ColdReaderStatus,priv virtual_guard:Option<VcGuard>}')
 s=rep(s,' if joint_pointer(v.prefix)?!=.Some(v.active_bytes.clone()){return .Err(.Stale)}',' if v.virtual_guard is .Some(g){if vc_pointer(v.prefix)?!=g.expected{return .Err(.Stale)}}else if joint_pointer(v.prefix)?!=.Some(v.active_bytes.clone()){return .Err(.Stale)}')
 a=s.index('pub fn cold_open_reader(');b=s.index(' let h=kaspa.archive_dynamic.cold_archived_history(proof)',a)
 s=s[:a]+'''pub fn cold_open_reader(prefix:str,proof:kaspa.archive_dynamic.ColdArchiveProof,active_pin:[u8],rev:u64,pin:[u8],state_pin:[u8],checkpoint:[u8],active_mode:bool)->Result<ColdReader,Error> needs {std.sys.Fs}{
 let j=cold_joint_milestones(proof)?;let .Some(b)=joint_pointer(prefix)? else{return .Err(.Missing)}
 cold_open_bound(prefix,proof,j,VcReaderBind{active_pin:cp(active_pin),rev:rev,pin:cp(pin),state_pin:cp(state_pin),checkpoint:cp(checkpoint),active_mode:active_mode,bytes:move b,gate:.None})
}
// Private staged/committed binding, only called with exact opaque joint
// milestone plan. Pending readers carry the prepublication pointer guard.
priv fn cold_open_bound(prefix:str,proof:kaspa.archive_dynamic.ColdArchiveProof,j:ColdJointMilestones,k:VcReaderBind)->Result<ColdReader,Error> needs {std.sys.Fs}{
 let active_pin=k.active_pin.clone();let rev=k.rev;let pin=k.pin.clone();let state_pin=k.state_pin.clone();let checkpoint=k.checkpoint.clone();let active_mode=k.active_mode;let b=k.bytes.clone()
 if active_pin.len()!=32||pin.len()!=32||state_pin.len()!=32||checkpoint.len()!=32||rev>2||active_pin==zero()||pin==zero()||state_pin==zero()||checkpoint==zero(){return .Err(.Bounds)}
 if !(joint_request_current(j)is .Err(.Authority)){return .Err(.Authority)}
 let .Some(m)=joint_parse(b) else{return .Err(.Corrupt)}
 if sha(b)!=active_pin||m.revision>2||m.revision>=j.joint.len()||b!=j.joint[m.revision].bytes||rev>m.revision||(active_mode&&rev!=m.revision){return .Err(.Stale)}
'''+s[b:]
 s=rep(s,'inverse_map_exact:inverse}}','inverse_map_exact:inverse},virtual_guard:k.gate.clone()}')
 f.write_text(s)
def stage(root,net,smt,record=False):
 for l in (H/'SOURCE-SHA256.txt').read_text().splitlines():
  d,n=l.split('  ');assert sha(P/n)==d,n
 runpy.run_path(str(OLD/'stage.py'),run_name='prior_accepted')['stage'](root,net,smt,False)
 patch(root)
 d=root/'dynamic-receiver'
 for n in ('entry.blood','virtual_marker.blood','virtual_commit.blood','vc_pins.blood','controls_virtual.blood'):shutil.copyfile(H/n,d/n)
 txt=''.join(f'{sha(x)}  {x.relative_to(root)}\n'for x in sorted(root.rglob('*'))if x.is_file());p=H/'STAGED-SHA256.txt'
 if record:p.write_text(txt)
 else:assert p.read_text()==txt
 print('Exact bounded original virtual atomic commit stage',len(txt.splitlines()),flush=True)
if __name__=='__main__':
 a=argparse.ArgumentParser()
 for n in ('stage','net','smt'):a.add_argument('--'+n,type=Path,required=True)
 a.add_argument('--record',action='store_true');o=a.parse_args()
 for p in (o.stage,o.net,o.smt):p.mkdir()
 stage(o.stage,o.net,o.smt,o.record)
