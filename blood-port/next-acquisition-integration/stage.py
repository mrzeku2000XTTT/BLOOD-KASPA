"""Overlay one new command onto the hash-checked unified native node stage."""
import argparse, hashlib, importlib.util, shutil, sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def replace(p,old,new):
 s=p.read_text()
 if s.count(old)!=1: raise ValueError(f'Unexpected integration point in {p.name}')
 p.write_text(s.replace(old,new))
def stage(src,ws):
 baseline=src/'blood-port/tn10-unified-native-node'
 assert sha(baseline/'stage.py')=='748ae832df83d71186a1cc13768ba1a935907740ce77f6e469d7b1222763769f'
 assert sha(baseline/'STAGED-SHA256.txt')=='c42483ae8afb67a4ba63c55f70694cf20e32cf274ab8fc52081578ccbfed6cf4'
 m=importlib.util.spec_from_file_location('unified_locator_previous',baseline/'stage.py');u=importlib.util.module_from_spec(m);m.loader.exec_module(u)
 ws.mkdir(parents=True);u.stage(ws)
 ac=ws/'native-acquire'
 shutil.copyfile(HERE/'locator.blood',ac/'locator.blood')
 shutil.copyfile(HERE/'locator_tests.blood',ac/'locator_tests.blood')
 replace(ac/'package.blood','deps:[','deps:[Dep{name:"kaspa_peer_ibd_session"},Dep{name:"kaspa_peer_message_stream"},Dep{name:"kaspa_tn10_local_predecessor_authority",caps:[.Fs]},')
 replace(ac/'bridge.blood',' let cmd=std.sys.Env.arg(4)',' let cmd=std.sys.Env.arg(4)\n if cmd==.Some("locator-review"){return local_locator_command()}')
 replace(ws/'native-node/unified_entry.blood',' init|status|seed|receive|body|expand|retire|recover',' locator-review FRAME SHA [ZOOM_FRAME SHA] (read only)\\n--offline-acquire <prefix> <roster-file> <roster-sha256> init|status|seed|receive|body|expand|retire|recover')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('src',type=Path);p.add_argument('ws',type=Path);a=p.parse_args();stage(a.src,a.ws)
