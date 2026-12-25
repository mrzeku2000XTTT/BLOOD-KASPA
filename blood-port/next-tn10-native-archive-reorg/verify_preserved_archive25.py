"""Exact prior archive25 complete read-only output on archive26 binary."""
from pathlib import Path
import hashlib,sys,subprocess,os,json,importlib.util,argparse
def run(a):
 s,r,src,outer=a.staging,a.recovery,a.source,a.outer;old=r/'runtime/next-tn10-native-archive-admission';out=a.receipt;sha=lambda b:hashlib.sha256(b).hexdigest();tree=lambda p:{x.name:sha(x.read_bytes())for x in p.glob('node-*')if x.is_file()}
 p=src/'blood-port/peer-rust-reference-loopback/isolation.py';assert sha(p.read_bytes())=='7e42261c62ceb410fa3be62a36c287272d7e2800713c859f29ba43b52b98a66c';spec=importlib.util.spec_from_file_location('preserve_iso',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);assert os.getpid()==1;isolation,check=m.activate(outer)
 oldreceipt=json.loads((old/'independent-archive-receipt.json').read_text());assert sha((old/'independent-archive-receipt.json').read_bytes())=='a7ff08662c843ec71740a9f986ded4af6665975786a1cb586a26428c675f4a92'
 state=s/'capture24';roster=state/'split/consumer/expanded24.roster';rp=sha(roster.read_bytes());look='19c65ac72d3315d322f8900d7b04e527a4eabe5e582981f5b0e73e1c575a37e2';archive=s/'archive-admission-full-fixture/archive.bin';ap=sha(archive.read_bytes());before=tree(state);older=tree(s/'older');assert before==oldreceipt['originalLatestFilesUnchanged'] and older==oldreceipt['originalOlderFilesUnchanged'];h=a.home;h.mkdir();env=m.isolated_env(h)
 expect=oldreceipt['cases'][0]['receipt'];p=subprocess.run(list(map(str,[a.node,'--offline-acquire',state/'node',roster,rp,'offline-archive-admission',look,archive,ap])),cwd=state,env=env,stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=240)
 assert p.returncode==0,(p.returncode,p.stderr);got=json.loads(p.stdout);assert got==expect;assert tree(state)==before and tree(s/'older')==older and sha(roster.read_bytes())==rp and sha(archive.read_bytes())==ap;check();assert not [f for f in h.rglob('*')if f.is_file()]
 out.write_text(json.dumps({'nativeSha256':sha(a.node.read_bytes()),'priorReceiptSha256':sha((old/'independent-archive-receipt.json').read_bytes()),'identicalCompleteReceipt':True,'original99Unchanged':True,'noPublicConnections':True,'isolation':isolation,'receipt':got},indent=2,sort_keys=True)+'\n');print('PASS exact previous complete native25 receipt')
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ('node','staging','recovery','source','home','receipt'):p.add_argument(n,type=Path)
 p.add_argument('--outer',required=True);run(p.parse_args())
