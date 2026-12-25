"""Offline reference replay using historical Go-origin datasets in pinned Rusty Kaspa."""
import gzip, hashlib,json, subprocess, sys
from pathlib import Path
base=Path(__file__).resolve().parents[2]
exe=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else base/'bin/bloodkaspad'
q=lambda n:int(n).to_bytes(8,'little')
h=lambda s:bytes.fromhex(s)
def preimage(a):
    p=int(a['version']).to_bytes(2,'little')+q(len(a['parentsByLevel']))
    for level in a['parentsByLevel']:
        p+=q(len(level))+b''.join(h(x) for x in level)
    p+=b''.join(h(a[x]) for x in ('hashMerkleRoot','acceptedIdMerkleRoot','utxoCommitment'))
    p+=q(a['timestamp'])+int(a['bits']).to_bytes(4,'little')+q(a['nonce'])+q(a['daaScore'])+q(a['blueScore'])
    w=h(a['blueWork']).lstrip(b'\0')
    p+=q(len(w))+w+h(a['pruningPoint'])
    return p
total=0
for source in sorted((base/'testing/integration/testdata/dags_for_json_tests').glob('*/blocks.json.gz')):
    lines=[]
    with gzip.open(source,'rt') as f:
        params=json.loads(next(f))
        for i,line in enumerate(f,1):
            a=json.loads(line)['header'];p=preimage(a)
            digest=hashlib.blake2b(p,key=b'BlockHash',digest_size=32).hexdigest()
            if digest!=a['hash']:raise ValueError(f'Python reference digest mismatch {source.parent.name} #{i}')
            lines.append(p.hex()+' '+a['hash']+'\n')
    result=subprocess.run([str(exe),'verify-header-batch'],input=''.join(lines).encode(),stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=180)
    assert result.returncode==0,(source.parent.name,result.stderr.decode())
    assert result.stdout.decode().startswith(f'PASS: {len(lines)} canonical header hash records.')
    print(source.parent.name,len(lines),'records,',hashlib.sha256(source.read_bytes()).hexdigest(),flush=True)
    total+=len(lines)
print('PASS: total',total,'canonical native header digest checks (includes each corpus genesis).')
