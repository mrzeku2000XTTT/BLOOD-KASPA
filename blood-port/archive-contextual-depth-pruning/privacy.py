#!/usr/bin/env python3
"""Test external package attempts, not same-namespace source inspection."""
import os, subprocess, sys
from pathlib import Path
root=Path(sys.argv[2]).resolve()
exe=str(Path(sys.argv[1]).resolve())
workspace=root/'workspace.blood'
original=workspace.read_text()
rogue=root/'depth-untrusted'
assert not rogue.exists()
rogue.mkdir()
(rogue/'package.blood').write_text('Package{name:"depth_untrusted",src:".",caps:[],deps:[Dep{name:"kaspa_scalable_pruning_proof_context"}]}\n')
attempts=[
 ('history constructor','pub fn fake(s:Vec<u8>,r:Vec<kaspa.scalable_proof.DepthRow>,p:Vec<u64>,w:u64,t:kaspa.scalable_proof.DepthSummary)->kaspa.scalable_proof.DepthHistory{kaspa.scalable_proof.DepthHistory{source:s,rows:r,past:p,words:w,report:t}}','privacy_violation'),
 ('processing anchor point','pub fn fake(a:kaspa.scalable_proof.ProcessingAnchor)->u64{a.point}','sealed_field_read: point'),
 ('current capability constructor','pub fn fake()->kaspa.scalable_proof.DepthCurrent{kaspa.scalable_proof.DepthCurrent{impossible:[]}}','privacy_violation'),
 ('private depth calculation','pub fn fake(rows:[kaspa.scalable_proof.DepthRow])->bool{kaspa.scalable_proof.depth_chain(rows,0,0,1)}','unbound_name: kaspa.scalable_proof'),
]
try:
 workspace.write_text(original.replace('"adapter"]','"adapter","depth-untrusted"]'))
 assert workspace.read_text()!=original
 for kind,code,reason in attempts:
  (rogue/'probe.blood').write_text('namespace external.depthprobe\n'+code+'\n')
  result=subprocess.run([exe,'check'],cwd=root,env=os.environ.copy(),capture_output=True,text=True)
  out=result.stdout+result.stderr
  print(kind,out)
  assert result.returncode!=0 and reason in out,(kind,reason,out)
finally:
 workspace.write_text(original)
 for p in rogue.iterdir():p.unlink()
 rogue.rmdir()
print('verified',len(attempts),'external privacy refusals',flush=True)
