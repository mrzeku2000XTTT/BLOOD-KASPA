#!/usr/bin/env python3
"""Pin and apply to a NEW exact 341-file source stage. No DB writes/network."""
import argparse,hashlib,json,os,pathlib,shutil,struct,sys
P=pathlib.Path; here=P(__file__).resolve().parent;sys.path.insert(0,str(here/'frozen-proposal'));sys.dont_write_bytecode=True
from combined_overlay import apply
sha=lambda b:hashlib.sha256(b).hexdigest()
def install(root,port):
 apply(root,port)
 p=root/'complete/depth_live_gate.blood';s=p.read_bytes();assert sha(s)=='7fffb1a9c67bedc406bd4e0b1f16da76ea6e36b183fc49daa86bb5d8e9eccebb'
 old=b'gd:move gd,depth:move depth,report:CombinedHeader211Report';new=b'gd:gd.clone(),depth:depth.clone(),report:CombinedHeader211Report'
 assert s.count(old)==1;s=s.replace(old,new);assert sha(s)=='8ba44eb70c93c57cac3f20fd54ca3ed1b24b1d28da55e22b2fc6d6b4bf0ff59b';p.write_bytes(s)
 assert not(root/'complete/independent211.blood').exists()and not(root/'independent211').exists();(root/'independent211').mkdir()
 for f in ['main.blood','package.blood']:shutil.copyfile(here/'harness'/f,root/'independent211'/f)
 shutil.copyfile(here/'harness/independent211.blood',root/'complete/independent211.blood')
 w=root/'workspace.blood';s=w.read_text();assert s.count('"live-client"]')==1;w.write_text(s.replace('"live-client"]','"live-client","independent211"]'))
 # Exact ordered source-only stage ledger pinned after compiler bug fix.
 actual=''.join(f'{sha(p.read_bytes())}  {p.relative_to(root)}\n' for p in sorted(root.rglob('*')) if p.is_file())
 assert actual==(here/'FINAL-STAGE-SHA256.txt').read_text()
def emit_whole(captured,out):
 assert sha(captured.read_bytes())=='93bee72c5d15debdd9caa30d28b53a4cf1ac1be81febdac6211cc4ff5bfa9983'
 events=json.loads(captured.read_text())['events'];assert len(events)==456
 raw=bytearray(b'KBAWHO01'+struct.pack('<I',456))
 for e in events:
  w=bytes.fromhex(e['wire_hex']);assert len(w)==e['wire_bytes']and sha(w)==e['wire_sha256']
  raw+=bytes([{'send':0,'recv':1}[e['direction']]])+struct.pack('<I',len(w))+w
 assert len(raw)==341802 and sha(raw)=='52ccba6f950f16f8afd91b7a57f4d39faf1c4354e1c7f596b2355cf9a3350e3a'
 with open(out,'xb')as f:f.write(raw)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('blood_port',type=P);a.add_argument('new_stage',type=P);a.add_argument('whole_output',type=P);args=a.parse_args()
 install(args.new_stage,args.blood_port);emit_whole(args.blood_port/'archive-complete-ibd-loopback/ACTUAL-COMPLETE-IBD.json',args.whole_output)
