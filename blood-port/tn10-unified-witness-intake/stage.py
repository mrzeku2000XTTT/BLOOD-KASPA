#!/usr/bin/env python3
"""New source-only overlay on exact prior unified node. Producer fixtures
never become consumer source members."""
import argparse,hashlib,importlib.util,shutil,sys,json
from pathlib import Path
H=Path(__file__).resolve().parent;P=H.parent;U=P/'tn10-unified-native-node'
sys.dont_write_bytecode=True
def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);sys.modules[n]=m;s.loader.exec_module(m);return m
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def stage(root):
 old=load('prior_unified',U/'stage.py');old.ledger(U,'SOURCE-SHA256.txt');old.stage(root)
 f=root/'native-node/unified_entry.blood';text=f.read_text();needle='if cmd==.Some("serve")||cmd==.Some("serve-recover"){return dynamic_loopback()}'
 assert text.count(needle)==1
 f.write_text(text.replace(needle,needle+'\n   if cmd==.Some("batch-fetch"){return isolated_fetch_command()}'))
 ac=root/'native-acquire'
 shutil.copyfile(H/'app/emit_receipt.blood',ac/'witness_display.blood')
 shutil.copyfile(H/'app/witness_client.blood',root/'native-node/witness_client.blood')
 shutil.copyfile(H/'app/witness_tests.blood',root/'native-node/witness_tests.blood')
 f=root/'native-node/package.blood';text=f.read_text()
 ds='Dep{name:"grpc",caps:[.Clock,.Fs,.Net,.Process,.Random,.Scheduler]},Dep{name:"kaspa_peer_handshake"},Dep{name:"kaspa_p2p_keepalive"},Dep{name:"kaspa_peer_sync_messages"},Dep{name:"kaspa_peer_message_stream"},'
 assert text.count('deps:[')==1;f.write_text(text.replace('deps:[','deps:['+ds,1))
 if (H/'STAGED-SHA256.txt').exists():
  files=sorted(x for x in root.rglob('*')if x.is_file() and '.blood' not in x.relative_to(root).parts and (x.suffix=='.blood' or x.name=='LICENSE'))
  assert ''.join(f'{sha(x)}  {x.relative_to(root)}\n'for x in files)==(H/'STAGED-SHA256.txt').read_text()
 print('Unified source plus native isolated witness client staged; no producer response bytes linked.',flush=True)
def main():
 p=argparse.ArgumentParser();p.add_argument('--stage',type=Path,required=True);o=p.parse_args();o.stage.mkdir(parents=True,exist_ok=True);stage(o.stage)
if __name__=='__main__':main()
