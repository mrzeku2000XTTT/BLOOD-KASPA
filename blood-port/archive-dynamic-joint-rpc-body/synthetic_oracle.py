#!/usr/bin/env python3
"""Pure structural synthetic transaction codec test only. No valid signatures,
no funds, consensus validity, state or live transaction creation."""
from pathlib import Path
import runpy,argparse,sys
H=Path(__file__).resolve().parent;P=H.parent;sys.dont_write_bytecode=True
q=runpy.run_path(str(H/'rpc_oracle.py'),run_name='body_rpc_reference')
wire=runpy.run_path(str(P/'consensus-replay-orchestrator/generate.py'),run_name='independent_p2p_wire')['wire']
arr=lambda b:'['+','.join(map(str,b))+']'
lines=['// Independent non-spendable structural protobuf vectors; no real funds or network.','namespace kaspa.archive_dynamic']
for version in (0,1):
 t=dict(version=version,inputs=[dict(previousOutpoint=dict(transactionId='01'*32,index=3),signatureScript='00ff',sequence=9,sigOpCount=5 if version==0 else 0,computeBudget=12345 if version==1 else 0,verboseData=None)],outputs=[dict(value=7,scriptPublicKey='0200abcd',verboseData=None,covenant=None)],lockTime=5,subnetworkId='00'*20,gas=6,payload='41',storageMass=19,verboseData=None)
 text=q['tx_text'](t);assert text.startswith('transactions { ')and text.endswith(' }')
 expected=q['proto']('RpcTransaction',text[len('transactions { '):-2])
 lines.append(f'test "archive RPC body version{version} synthetic field projection"{{let .Some(w)=kaspa.peerblockbody.decode_transaction({arr(wire(t))}) else{{assert false;return}};let .Ok(v)=qtransaction(w) else{{assert false;return}};assert v=={arr(expected)}}}')
out='\n'.join(lines)+'\n'
a=argparse.ArgumentParser();a.add_argument('--check',action='store_true');o=a.parse_args();p=H/'synthetic_tests.blood'
if o.check:assert p.read_text()==out
else:p.write_text(out)
print('Independent structural version0/version1 nonzero mass, sigop/budget, outpoint, script and payload vectors: 2')
