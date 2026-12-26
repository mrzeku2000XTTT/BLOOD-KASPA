#!/usr/bin/env python3
"""Exact existing native engine stage; additive contextual depth gate only."""
from pathlib import Path
import hashlib,runpy,shutil,argparse,sys
H=Path(__file__).resolve().parent;P=H.parent;sys.dont_write_bytecode=True
L=P/'archive-live-ibd-state-loopback';DEP=P/'archive-contextual-depth-pruning'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def exact(p,d):assert sha(p)==d,(p,sha(p));return p
def replace(s,a,b):assert s.count(a)==1,a;return s.replace(a,b)
def check_manifest(p,d):
 exact(p,d)
 for line in p.read_text().splitlines():
  h,n=line.split('  ');exact(p.parent/n,h)
def stage(root,network,write=False):
 check_manifest(L/'PACKAGE-SHA256.txt','b4eefc487511dc98aba8d5c8125b4e4e8a0400c2d22d8a98c159ae91787d0a59')
 check_manifest(DEP/'SOURCE-SHA256.txt','6518793498503b0a98e7d4e0011540d9fad58c9a60e19704c0db95673d849885')
 live=runpy.run_path(str(L/'stage.py'),run_name='depth_preexisting_live_stage')
 live['sources'](False);live['stage'](root,network,False)
 # Use exact production sidecar in the same namespace as depth and retained
 # GHOSTDAG; source files from both prior packages remain unmodified.
 scaled=root/'scaled'
 shutil.copyfile(exact(DEP/'depth.blood','5efa4079a03711a7f6f1fd13f7c58041f86ca497542a2e160a73d36afae2b4de'),scaled/'depth.blood')
 shutil.copyfile(exact(P/'scalable-pruning-proof-context/current_fixture.blood','1c8f1fe788349f395cef79d3d3ea0e08d096ed1bcaa4a1615b14cee11bf395e1'),scaled/'current_fixture.blood')
 shutil.copyfile(H/'range.blood',scaled/'depth_range.blood')
 shutil.copyfile(H/'controls.blood',scaled/'depth_range_tests.blood')
 c=root/'complete'
 shutil.copyfile(H/'depth_live_gate.blood',c/'depth_live_gate.blood')
 # Patch only the staged copy of the frozen same-running adapter. Existing
 # full wire Review -> Whole -> archive durable proof -> Complete remains
 # unchanged. The additional contextual gate is mandatory before run_state.
 p=exact(c/'state_handoff.blood','0b9b6112e5360a94469ba055127f69433d7b6ab3d86c792bfe46410767d6c6b1');s=p.read_text()
 s=replace(s,'paths:LivePaths)->Result<str,Error>','paths:LivePaths)->Result<LiveDepthResult,Error>')
 s=replace(s,' let s=run_state(paths.state,c)?',' let depth=depth_live_join(c,whole,v,r,source)?\n let s=run_state(paths.state,c)?')
 s=replace(s,' .Ok(json_state(c,state_json(d),"none"))',' .Ok(LiveDepthResult{state:json_state(c,state_json(d),"none"),depth:depth})')
 p.write_text(s)
 p=exact(root/'live-client/client.blood','1a989f79233ad5dc49e90d068762e6e4e663f4101df35a89d9ef7c2fc9510237');s=p.read_text()
 s=replace(s,'    mark("LIVE STATE ${j}\\n")?','    mark("LIVE DEPTH ${j.depth}\\n")?\n    mark("LIVE STATE ${j.state}\\n")?')
 p.write_text(s)
 text=''.join(f'{sha(x)}  {x.relative_to(root)}\n'for x in sorted(root.rglob('*'))if x.is_file());ledger=H/'STAGED-SHA256.txt'
 if write:ledger.write_text(text)
 else:assert ledger.read_text()==text
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',type=Path,required=True);a.add_argument('--network-stage',type=Path,required=True);a.add_argument('--record',action='store_true');o=a.parse_args();o.stage.mkdir();o.network_stage.mkdir();stage(o.stage,o.network_stage,o.record)
