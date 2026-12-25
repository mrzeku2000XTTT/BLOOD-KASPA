"""Offline body hash-Merkle replay from historical Go-origin datasets."""
import gzip,hashlib,json,subprocess,sys
from pathlib import Path
root=Path(__file__).resolve().parents[2]
q=lambda n,w=8:int(n).to_bytes(w,'little')
h=bytes.fromhex
var=lambda b:q(len(b))+b
def tx(t):
    v=t['version']; p=q(v,2)+q(len(t['inputs']))
    assert v in (0,1)
    for i in t['inputs']:
        p+=h(i['previousOutpoint']['transactionId'])+q(i['previousOutpoint']['index'],4)+var(h(i['signatureScript']))
        if v==0:p+=q(i['sigOpCount'],1)
        p+=q(i['sequence'])
        if v==1:p+=q(i['computeBudget'],2)
    p+=q(len(t['outputs']))
    for o in t['outputs']:
        s=h(o['scriptPublicKey']);p+=q(o['value'])+s[:2]+var(s[2:])
        if v==1:
            assert o['covenant'] is None
            p+=bytes(1)
    p+=q(t['lockTime'])+h(t['subnetworkId'])+q(t['gas'])+var(h(t['payload']))
    if v==1 or t['storageMass']!=0:p+=q(t['storageMass'])
    return p
def hashd(p,k):return hashlib.blake2b(p,key=k,digest_size=32).digest()
def merkle(leaves):
    if not leaves:return bytes(32)
    while len(leaves)>1:
        leaves=[hashd(leaves[i]+(leaves[i+1] if i+1<len(leaves) else bytes(32)),b'MerkleBranchHash') for i in range(0,len(leaves),2)]
    return leaves[0]
def batch(exe):
    blocks=txs=0
    for p in sorted((root/'testing/integration/testdata/dags_for_json_tests').glob('*/blocks.json.gz')):
        lines=[];count=0
        with gzip.open(p,'rt') as f:
            next(f)
            for line in f:
                d=json.loads(line);pre=[tx(t) for t in d['transactions']]
                want=d['header']['hashMerkleRoot'];count+=len(pre)
                assert merkle([hashd(x,b'TransactionHash') for x in pre]).hex()==want
                lines.append(want+' '+' '.join(x.hex() for x in pre)+'\n')
        result=subprocess.run([str(exe),'verify-body-batch'],input=''.join(lines).encode(),capture_output=True,timeout=180)
        assert result.returncode==0,(p,result.stderr)
        assert result.stdout.decode().startswith(f'PASS: {len(lines)} block body Merkle commitments.')
        print(p.parent.name,len(lines),'bodies,',count,'transactions',flush=True)
        blocks+=len(lines);txs+=count
    print('PASS:',blocks,'body commitments,',txs,'transaction records (counts include fixture genesis)')
def smoke(exe):
    p=next((root/'testing/integration/testdata/dags_for_json_tests').glob('goref-1060*/blocks.json.gz'))
    with gzip.open(p,'rt') as f:
        next(f); d=json.loads(next(f))
    leaf=tx(d['transactions'][0]); want=d['header']['hashMerkleRoot']
    def check(line,code,fragment):
        result=subprocess.run([str(exe),'verify-body-batch'],input=line,capture_output=True)
        assert result.returncode==code,(result.returncode,result.stderr)
        assert fragment in (result.stdout+result.stderr).decode()
    row=(want+' '+leaf.hex()+'\n').encode()
    check(row,0,'PASS: 1')
    bad=bytearray(leaf);bad[-1]^=1
    check((want+' '+bad.hex()+'\n').encode(),2,'body root mismatch')
    check(b'',2,'empty body batch')
    check((want+' g0\n').encode(),2,'malformed transaction')
    check((want+' '+leaf[:2].hex()+'\n').encode(),2,'body root mismatch')
    print('PASS: 5 native body CLI checks')
def generate(out):
    p=next((root/'testing/integration/testdata/dags_for_json_tests').glob('goref-1060*/blocks.json.gz'))
    a=[]
    with gzip.open(p,'rt') as f:
        next(f)
        for line in f:
            d=json.loads(line)
            if len(d['transactions'])>=2:
                a=[tx(t) for t in d['transactions']];digest=bytes.fromhex(d['header']['hashMerkleRoot']);break
    assert a
    arr=lambda b:'['+','.join(map(str,b))+']'
    lines=['namespace kaspa.body', 'fn example() -> Vec<Vec<u8>> { ['+','.join(arr(x) for x in a)+'] }','fn root_expected() -> Vec<u8> { '+arr(digest)+' }',
        'test "archived full body commitment" { assert matches_body(example(),root_expected()) }',
        'test "wrong body root" { let hash=root_expected(); hash[0]=hash[0]^1; assert !matches_body(example(),hash) }',
        'test "mutated body transaction digest" { let txs=example(); txs[0][txs[0].len()-1]=txs[0][txs[0].len()-1]^1; assert !matches_body(txs,root_expected()) }',
        'test "malformed empty transaction" { assert parse_full([]) is .None }',
        'test "invalid transaction version" { let data=example()[0].clone(); data[0]=2; assert parse_full(data) is .None }',
        'test "oversized input count" { let data=example()[0].clone(); data[2]=129; assert parse_full(data) is .None }',
        'test "truncated transaction" { let data=example()[0].clone(); let short:Vec<u8>=[]; for i in 0..data.len()-1 { short.push(data[i]) }; assert parse_full(short) is .None }',
        'test "empty body not accepted" { assert !matches_body([],root_expected()) }']
    Path(out).write_text('\n'.join(lines)+'\n')
if __name__=='__main__':
    if sys.argv[1]=='--generate':generate(sys.argv[2])
    elif sys.argv[1]=='--smoke':smoke(Path(sys.argv[2]).resolve())
    else:batch(Path(sys.argv[1]).resolve())
