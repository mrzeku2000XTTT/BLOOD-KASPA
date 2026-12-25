"""Verify independent canonical encodings and invoke the real combined Blood CLI.

Public batch REST captures only. Per-hash incomplete projections are intentionally
not repaired. Invalid identity/commitments cause rejection.
"""
import hashlib,json,runpy,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
SRC=HERE/'public-tn10-same-block'
REF=runpy.run_path(str(HERE/'replay_go_bodies.py'),run_name='same_block_reference')
def header(h):
    q=lambda x,n:int(x).to_bytes(n,'little')
    raw=q(h['version'],2)+q(len(h['parents']),8)
    for level in h['parents']:
        raw+=q(len(level['parentHashes']),8)+b''.join(bytes.fromhex(x) for x in level['parentHashes'])
    raw+=b''.join(bytes.fromhex(h[x]) for x in ['hashMerkleRoot','acceptedIdMerkleRoot','utxoCommitment'])
    raw+=q(h['timestamp'],8)+q(h['bits'],4)+q(h['nonce'],8)+q(h['daaScore'],8)+q(h['blueScore'],8)
    work=int(h['blueWork'],16).to_bytes(24,'big').lstrip(b'\0')
    return raw+q(len(work),8)+work+bytes.fromhex(h['pruningPoint'])
def transaction(t):
    return dict(version=t.get('version') or 0,
        inputs=[dict(previousOutpoint=dict(transactionId=i['previousOutpoint']['transactionId'],index=i['previousOutpoint'].get('index') or 0),signatureScript=i.get('signatureScript') or '',sigOpCount=i.get('sigOpCount') or 0,sequence=i.get('sequence') or 0,computeBudget=i.get('computeBudget') or 0) for i in t['inputs']],
        outputs=[dict(value=o['amount'],scriptPublicKey=int(o['scriptPublicKey'].get('version') or 0).to_bytes(2,'little').hex()+o['scriptPublicKey']['scriptPublicKey'],covenant=o.get('covenant')) for o in t['outputs']],
        lockTime=t.get('lockTime') or 0,subnetworkId=t['subnetworkId'],gas=t.get('gas') or 0,payload=t.get('payload') or '',storageMass=t.get('mass') or 0)
def check():
    src=json.loads((SRC/'source.json').read_text())
    expected=json.loads((SRC/'vectors.json').read_text())
    rows=[]
    for b in src['blocks']:
        h=b['header']; claim=b['verboseData']['hash']; pre=header(h)
        txs=b['transactions']; raw=[REF['tx'](transaction(t)) for t in txs]
        dig=[REF['hashd'](x,b'TransactionHash') for x in raw]
        assert REF['hashd'](pre,b'BlockHash').hex()==claim
        assert all(x.hex()==t['verboseData']['hash'] for x,t in zip(dig,txs))
        assert REF['merkle'](dig).hex()==h['hashMerkleRoot']
        rows.append(dict(hash=claim,now_ms=int(h['timestamp']),header_hex=pre.hex(),tx_preimages=[x.hex() for x in raw],root=h['hashMerkleRoot'],transaction_count=len(raw)))
    assert rows==expected
    return rows
def line(d,raw=None,claim=None):
    return (' '.join([str(d['now_ms']),claim or d['hash'],d['header_hex'],*(raw or d['tx_preimages'])])+'\n').encode()
def run(exe,row,want):
    p=subprocess.run([str(exe),'validate-block-isolation'],input=row,capture_output=True,timeout=90)
    assert p.returncode==want,(p.returncode,p.stderr)
    if want==0:assert b'PASS:' in p.stdout
if __name__=='__main__':
    rows=check()
    print('independent identities, full transaction digests, and body roots:',len(rows),'blocks',sum(d['transaction_count'] for d in rows),'transactions')
    if len(sys.argv)>1:
        exe=Path(sys.argv[1]).resolve()
        for row in rows:run(exe,line(row),0)
        for row in rows:run(exe,line(row,claim='00'*32),2)
        run(exe,line(rows[0],raw=rows[1]['tx_preimages']),2)
        run(exe,line(rows[0])+line(rows[1]),2)
        run(exe,b'',2)
        print('PASS: combined native header+body isolation for',len(rows),'complete TN10 blocks; 13 rejection checks')
