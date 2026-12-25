#!/usr/bin/env python3
"""Generate independent canonical status and portable intent bytes using the
previous pinned independently verified historical linked-transaction fixture."""
from pathlib import Path
import argparse, hashlib, json, re, struct, subprocess, sys, zlib
HERE=Path(__file__).resolve().parent
UP=HERE.parent/'consensus-replay-persistence'
CHAIN=HERE.parent/'consensus-chain-replay'
subprocess.run([sys.executable,str(UP/'generate.py'),'--check'],check=True)
src=(UP/'fixture_tests.blood').read_text()
src=src.replace('namespace kaspa.replay_persistence','namespace kaspa.node_replay_service')
mf=json.loads((CHAIN/'fixture-manifest.json').read_text())
roots=[bytes.fromhex(r) for r in mf['roots']]
cp=[bytes([n])*32 for n in (1,2,3)]
source=[bytes([n])*32 for n in (9,8)]
q=lambda *n:struct.pack('<'+'Q'*len(n),*n)
def arr(s):return bytes(map(int,s.split(','))) if s else b''
def fn_array(name):
    return arr(re.search(rf'fn {name}\(\)->Vec<u8>\{{\[(.*?)\]\}}',src).group(1))
def rows(i):
    line=re.search(rf'fn rows_{i}\(\)->Vec<kaspa.utxostate.Record> \{{(.*?)\n',src).group(1)
    return [(arr(tx),int(idx),int(amt),int(ver),arr(script),int(daa),cb=='true')
        for tx,idx,amt,ver,script,daa,cb in re.findall(
        r'Record \{tx_id:\[(.*?)\],index:(\d+),amount:(\d+),script_version:(\d+),script:\[(.*?)\],daa_score:(\d+),coinbase:(true|false),covenant_id:\.None\}',line)]
def snapshot(i,rev,m):
    data={}
    for j in range(i+1):
        data[b'\x14'+q(j)]=cp[j]
        data[b'\x15'+cp[j]]=q(j)
    data[b'\x16']=q(i)
    data[b'\x1c\x01']=m
    for tx,index,amount,version,script,daa,coinbase in rows(i):
        key=b'\x1b'+tx+index.to_bytes(max(1,(index.bit_length()+7)//8),'little')
        value=struct.pack('<QHQ',amount,version,len(script))+script+q(daa)+bytes([int(coinbase),0])
        data[key]=value
    d=b'KBP10DB!\x01'+q(rev)+struct.pack('<I',len(data))
    for k,v in sorted(data.items()):
        d+=struct.pack('<HI',len(k),len(v))+k+v
    return d+struct.pack('<I',zlib.crc32(d))
def digest(domain,raw):return hashlib.blake2b(raw,key=domain,digest_size=32).digest()
def status(i,rev,m,img,dig):
    return b'BRSERVICE01\x01'+q(rev)+cp[i]+roots[i]+dig+digest(b'BloodReplaySnapshotV1',img)+q(len(rows(i)),len(m))+m
initial=b'BRCPERSIST01'+cp[0]+roots[0]+q(0)+bytes(32)
both=fn_array('both_marker_bytes')
assert len(rows(0))==2 and len(rows(1))==3 and len(rows(2))==4
s0=snapshot(0,0,initial);s1=snapshot(2,1,both);s2=snapshot(0,2,initial)
d1=bytes.fromhex(mf['chain_receipts']['both']['digest'])
def step(i):
    wire=arr(re.search(rf'fn step_{i}\(\).*?wire:\[(.*?)\]',src,re.S).group(1))
    rec=mf['records'][i]
    daa=[88658000,88658002][i];median=[500000000000,500000000100][i]
    ordinal=rec['position'][1]
    return cp[i]+cp[i+1]+roots[i]+roots[i+1]+q(daa,1)+source[i]+q(daa,median,1,0,ordinal)+bytes.fromhex(rec['original_id'])+bytes.fromhex(rec['supplemented_full'])+q(1,0,ordinal,len(wire))+wire
request=b'BRSREQ001'+q(len(s0))+s0+q(0)+cp[0]+roots[0]+bytes(32)+q(2)+step(0)+step(1)+q(2)+cp[1]+source[0]+cp[2]+source[1]
reqdig=digest(b'BloodReplayIntentV1',request)
vectors=dict(initial_snapshot=s0,final_snapshot=s1,inverse_snapshot=s2,initial_status=status(0,0,initial,s0,bytes(32)),
             final_status=status(2,1,both,s1,d1),inverse_status=status(0,2,initial,s2,bytes(32)),request=request,request_digest=reqdig)
for name,raw in vectors.items():
    src+='\nfn expected_'+name+'()->Vec<u8>{['+','.join(map(str,raw))+']}\n'
manifest=json.dumps(dict(public_fixture_sha256=mf['source_sha256'],
    intent_digest=reqdig.hex(),vectors={k:dict(length=len(v),sha256=hashlib.sha256(v).hexdigest()) for k,v in vectors.items()}),indent=2)+'\n'
p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');args=p.parse_args()
for name,raw in [('fixture_tests.blood',src),('fixture-manifest.json',manifest)]:
    file=HERE/name
    if args.check:
        if file.read_text()!=raw:raise SystemExit('fixture drift '+name)
    else:file.write_text(raw)
print('independent intent, exact snapshot generations and canonical status vectors verified')
