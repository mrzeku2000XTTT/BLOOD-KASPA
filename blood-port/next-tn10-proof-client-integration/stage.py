"""Exact previously verified local wire/transport staging; only new code overlays."""
import argparse,hashlib,importlib.util,sys,shutil,json
from pathlib import Path
H=Path(__file__).resolve().parent;B=H.parent/'next-tn10-proof-source-lab'
def stage(src,w):
 for line in (B/'SHA256SUMS').read_text().splitlines():
  x,p=line.split('  ');assert hashlib.sha256((B/p).read_bytes()).hexdigest()==x,p
 d=src/'blood-port/peer-pruning-wire-sync';s=importlib.util.spec_from_file_location('prior_wire',d/'verify_pruning.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m);w.mkdir(parents=True);m.stage(w)
 # Old helper function preserved verbatim, with only fixture-specific
 # explicit opt-in variant adapted in staged namespace.
 f=w/'app/client.blood';text=f.read_text();a=text.index('priv fn handshake(');b=text.index('priv fn normal(',a)
 block=text[a:b].replace('priv fn handshake(','priv fn budget_handshake(',1).replace('rx:grpc.CallReceiver,p:u32)','rx:grpc.CallReceiver,p:u32,replay:bool)').replace('ref_agent(info.user_agent)','(if replay{fixture_agent(info.user_agent)}else{ref_agent(info.user_agent)})')
 assert block!=text[a:b]
 f.write_text(text.split('pub fn main()->u8 needs',1)[0]+'\n'+block)
 shutil.copyfile(B/'receive_budget.blood',w/'wire/receive_budget.blood')
 for name in ['client_budgeted.blood','fixture_server.blood','entry.blood']:shutil.copyfile(H/name,w/'app'/name)
 # Read-only test instrumentation already verified on local genesis node.
 target=w/'pkg/grpc/server.blood';access=src/'blood-port/node-genesis-dual-service/grpc-handler-accessors.blood';target.write_bytes(target.read_bytes()+b'\n'+access.read_bytes())
 # For this isolated fixture executable only: one callback replays the 252 genuine archived frames.
 # Original production transport is untouched; the client path does not use the server limit.
 t=target.read_text();old='SERVER_MAX_QUEUED_ACTIONS: u64 = 64;';assert t.count(old)==1;target.write_text(t.replace(old,'SERVER_MAX_QUEUED_ACTIONS: u64 = 256;'))
 capture=json.loads((d/'ACTUAL-GENESIS-PROOF.json').read_text())
 assert hashlib.sha256((d/'ACTUAL-GENESIS-PROOF.json').read_bytes()).hexdigest()=='f1a4bd39db5ad68242619448e8b33fffdc78030885b6ac397251aca7ed6d9b8e'
 frames=capture['frames'][:252];assert all(x['field']==64 for x in frames[:-1])and frames[-1]['field']==65
 for r in frames:assert hashlib.sha256(bytes.fromhex(r['wire_hex'])).hexdigest()==r['wire_sha256']
 text='namespace kaspa.reference\npriv fn fixture_proof_frames()->Vec<Vec<u8>>{['+','.join(str(list(bytes.fromhex(x['wire_hex'])))for x in frames)+']}\n'
 (w/'app/fixture_frames.blood').write_text(text)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('src',type=Path);p.add_argument('work',type=Path);a=p.parse_args();sys.dont_write_bytecode=True;stage(a.src,a.work)
