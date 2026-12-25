"""Test actual compiled executable, not a wrapper."""
import gzip,json,subprocess,sys
from pathlib import Path
base=Path(__file__).resolve().parents[2]
exe=Path(sys.argv[1]).resolve()
def run(args,code=0,fragment=None,data=None):
 r=subprocess.run([str(exe)]+args,input=data,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 assert r.returncode==code,(args[:2],r.returncode,r.stderr)
 if fragment: assert fragment in (r.stdout+r.stderr).decode(),(args,r.stdout,r.stderr)
run(['--version'],fragment='bloodkaspad 0.9.0-dev')
run(['--status'],fragment='"synced":false')
run(['--help'],fragment='No P2P')
run(['--testnet','--netsuffix=10','--offline-selftest'],fragment='PASS:')
for a in ([],['--mainnet'],['--testnet'],['--testnet','--netsuffix=11','--offline-selftest'],['--unknown']):run(a,2)
d=json.loads((base/'blood-port/live-header-fixtures/fixtures/expected-vectors.json').read_text())[0]
p,h=d['preimage_hex'],d['hash']
run(['verify-header',p,h],fragment='PASS:')
bad=('0' if h[0]!='0' else '1')+h[1:]
run(['verify-header',p,bad],2)
run(['verify-header-batch'],fragment='PASS: 2',data=((p+' '+h+'\n')*2).encode())
run(['verify-header-batch'],2,fragment='header mismatch at row 2',data=(p+' '+h+'\n'+p+' '+bad+'\n').encode())
run(['verify-header-batch'],2,fragment='empty header batch',data=b'')
run(['verify-header-batch'],2,fragment='batch line exceeds bounded length',data=b'x'*131139+b'\n')
print('PASS: 15 native CLI entry-point checks; live mode refusals, known digest, tamper, bounded batch.')
