"""Compose three exact, independently tested source layers on the same node."""
import sys,hashlib,importlib.util,shutil,re
from pathlib import Path
from factor import factor
H=Path(__file__).resolve().parent;P=H.parent
PINS={
 'next-tn10-first-admission-lab/proof_request.blood':'70bfc69e71203d3931a6c89179a8941f990d62495709526fe2917d2e8727f316',
 'next-tn10-first-admission-lab/proof_tests.blood':'d886051d516fc9bb11f269095b210c0476113b93c62438c3974340d40c95cf60',
 'next-tn10-authority-integration/terminal.blood':'5f8f3c6c7df42ab23f7f71776df6c38827deb066e26be957e4dc5c344952f72c',
 'next-tn10-authority-integration/tests.blood':'0480ffa188b7957a236fbf643567fc1f0f238d19e812abf953b78a8b850b8293',
 'next-tn10-authority-integration/stage.py':'fcbe8e6dbcf903220177e3824909437d26b613b6940f4f6e44fe8ef9fe675c82',
 'next-tn10-authority-integration/fixture.py':'981d8122bf34ea648fdf239a229d7af3a0c43f597a67f22e669acc075e23b84d',
 'next-acquisition-integration/locator.blood':'8781a52f7a922c56f9759e591a4530e29fce1d7455cb41a14aaeae9320bc0056',
 'next-acquisition-integration/locator_tests.blood':'fedc5f4934488ae7460d2da2a553b177ac4e8f35858a3e8237a88282e172716c',
 'tn10-unified-candidate-review/review.blood':'80c76a785a9db95f1fd000fb6c916f7ce9426a7f1220c36c5f0ca48ec7f04d31'}
def load(name,f):
 spec=importlib.util.spec_from_file_location(name,f);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
def replace(p,a,b):
 s=p.read_text();assert s.count(a)==1,(p,a);p.write_text(s.replace(a,b))
def stage(src,ws):
 for n,d in PINS.items():assert hashlib.sha256((P/n).read_bytes()).hexdigest()==d,n
 a=load('proof_terminal_verified',P/'next-tn10-authority-integration/stage.py');a.stage(src,ws)
 ac=ws/'native-acquire'
 for path,n in [('next-acquisition-integration/locator.blood','locator.blood'),('next-acquisition-integration/locator_tests.blood','locator_tests.blood'),('next-tn10-first-admission-lab/proof_tests.blood','proof_request_tests.blood'),('tn10-unified-candidate-review/review.blood','candidate_review.blood')]:
  shutil.copyfile(P/path,ac/n)
 (ac/'proof_request.blood').write_text(factor((P/'next-tn10-first-admission-lab/proof_request.blood').read_text()))
 shutil.copyfile(H/'progression.blood',ac/'proof_progression.blood')
 pkg=ac/'package.blood';t=pkg.read_text()
 defs=[('kaspa_peer_ibd_session',''),('kaspa_peer_message_stream',''),('kaspa_tn10_local_predecessor_authority',',caps:[.Fs]'),('kaspa_coinbase_reward',''),('kaspa_header_parser',''),('kaspa_pow','')]
 deps=','.join('Dep{name:"'+n+'"'+caps+'}'for n,caps in defs if 'name:"'+n+'"' not in t)
 replace(pkg,'deps:[','deps:['+deps+',')
 bridge=ac/'bridge.blood';needle=' let cmd=std.sys.Env.arg(4)'
 replace(bridge,needle,needle+'''
 if cmd==.Some("locator-review"){return local_locator_command()}
 if cmd==.Some("proof-request-review"){return proof_request_command()}
 if cmd==.Some("candidate-review"){return candidate_review_command()}
 if cmd==.Some("proof-progression"){return proof_progression_command()}''')
 entry=ws/'native-node/unified_entry.blood'
 replace(entry,' init|status|seed|receive|body|expand|retire|recover',' init|status|seed|receive|body|expand|retire|recover\\n--offline-acquire PREFIX ROSTER SHA proof-progression LOOKAHEAD_PIN LOCATOR SHA [FRAME_BUNDLE SHA] (read only)\\n--offline-acquire PREFIX ROSTER SHA candidate-review BLOCK_ID\\n--offline-acquire PREFIX ROSTER SHA proof-request-review LOCATOR SHA\\n--offline-acquire PREFIX ROSTER SHA proof-terminal LOOKAHEAD_PIN [FRAME_BUNDLE SHA]\\n--offline-acquire PREFIX ROSTER SHA locator-review FRAME SHA [ZOOM_FRAME SHA]')
if __name__=='__main__':
 sys.dont_write_bytecode=True
 stage(*map(lambda p:Path(p).resolve(),sys.argv[1:]))
