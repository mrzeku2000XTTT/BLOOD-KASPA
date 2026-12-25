"""Overlay terminal gate into same previous ledger-verified native node stage."""
import argparse,importlib.util,hashlib,json,shutil,sys
from pathlib import Path
H=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def stage(src,ws):
    prev=src/'blood-port/tn10-unified-state-readiness'
    assert sha(prev/'stage.py')=='1159ce8f74c1b1b53f0a3b0954de5db2cc1cb790ccf95fbd14a2d0aa10646fa9'
    if not (ws/'workspace.blood').exists():
        spec=importlib.util.spec_from_file_location('previous_state_readiness',prev/'stage.py')
        m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)
        ws.mkdir(parents=True,exist_ok=True);m.stage(ws)
    v=(prev/'STAGED-SHA256.txt').read_text()
    for line in v.splitlines():
        digest,name=line.split('  ');assert sha(ws/name)==digest,name
    wire=src/'blood-port/peer-pruning-wire-sync/core'
    assert sha(wire/'wire.blood')=='59bab72c94077cc5b4f715946320df5571f41d40a03f0adff70fa8695a06eecc'
    p=ws/'pruning-wire';p.mkdir();shutil.copyfile(wire/'wire.blood',p/'wire.blood')
    t=(wire/'package.blood').read_text().replace('Dep{name:"kaspa_pruning_trusted_data_transport"},','')
    (p/'package.blood').write_text(t)
    ac=ws/'native-acquire';shutil.copyfile(H/'terminal.blood',ac/'proof_terminal.blood')
    shutil.copyfile(H/'tests.blood',ac/'proof_terminal_tests.blood')
    pkg=ac/'package.blood';t=pkg.read_text();assert t.count('deps:[')==1;pkg.write_text(t.replace('deps:[','deps:[Dep{name:"kaspa_peer_pruning_wire_sync",caps:[.Fs]},'))
    entry=ws/'native-node/unified_entry.blood';s=entry.read_text();n='if cmd==.Some("state-readiness"){return kaspa.tn10_native_acquisition.state_readiness_command()}';assert s.count(n)==1
    entry.write_text(s.replace(n,n+'\n   if cmd==.Some("proof-terminal"){return kaspa.tn10_native_acquisition.terminal_command()}'))
    f=ws/'workspace.blood';v=f.read_text();members=json.loads(v.split('members: ',1)[1].split(', toolchain:',1)[0]);members+=['pruning-wire']
    f.write_text('Workspace {members:'+json.dumps(sorted(set(members)))+',toolchain:"0.0.22"}\n')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('src',type=Path);p.add_argument('ws',type=Path);a=p.parse_args();stage(a.src,a.ws)
