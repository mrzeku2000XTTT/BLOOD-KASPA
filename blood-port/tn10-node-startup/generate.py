"""Independent lifecycle exact bytes over original reference genesis + verified sync."""
import hashlib,json,struct
from pathlib import Path
P=Path(__file__).resolve().parent;B=P.parent
sha=lambda x:hashlib.sha256(x).digest()
le=lambda x,n:x.to_bytes(n,'little')
# Single-chunk unkeyed BLAKE3 for the exact small existing checkpoint image.
# Uses independent Python 32-bit compression, checked against empty vector.
IV=[0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19]
PERM=[2,6,3,10,7,0,4,13,1,11,12,5,9,14,15,8]
MASK=2**32-1
def ror(x,n):return ((x>>n)|(x<<(32-n)))&MASK
def compress(cv,block,flags):
    v=cv+IV[:4]+[0,0,len(block),flags]
    m=list(struct.unpack('<16I',block.ljust(64,b'\0')))
    def g(a,b,c,d,x,y):
        v[a]=(v[a]+v[b]+x)&MASK;v[d]=ror(v[d]^v[a],16)
        v[c]=(v[c]+v[d])&MASK;v[b]=ror(v[b]^v[c],12)
        v[a]=(v[a]+v[b]+y)&MASK;v[d]=ror(v[d]^v[a],8)
        v[c]=(v[c]+v[d])&MASK;v[b]=ror(v[b]^v[c],7)
    for rnd in range(7):
        for i,(a,b,c,d)in enumerate([(0,4,8,12),(1,5,9,13),(2,6,10,14),(3,7,11,15),(0,5,10,15),(1,6,11,12),(2,7,8,13),(3,4,9,14)]):
            g(a,b,c,d,m[2*i],m[2*i+1])
        if rnd!=6:m=[m[i]for i in PERM]
    return [v[i]^v[8+i]for i in range(8)]
def b3(x):
    assert len(x)<=1024
    cv=IV[:];pos=0
    while len(x)-pos>64:
        cv=compress(cv,x[pos:pos+64],int(pos==0));pos+=64
    cv=compress(cv,x[pos:],2|8|int(pos==0))
    return struct.pack('<8I',*cv)
assert b3(b'').hex()=='af1349b9f5f9a1a6a0404dea36dcc9499bcb25c9adc112b7cc9a93cae41f3262'
capture=(B/'node-p2p-rpc-checkpoint-loopback/VERIFICATION.json').read_bytes()
r=json.loads((B/'tn10-local-predecessor-authority/source-receipt.json').read_bytes())
assert sha(capture).hex()==r['capture_sha256']
c=json.loads(capture)['cases'][0];frames=[bytes.fromhex(f['wire_hex'])for f in c['actual_capture']]
for b,f in zip(frames,c['actual_capture']):assert sha(b).hex()==f['sha256']
cap=sha(b'KBLSTA01'+b''.join(le(len(f),8)+f for f in frames));assert cap.hex()==r['capture_pin']
raw=b'KBSYNC01'+b''.join(le(len(f),4)+f for f in frames)+b'\0\0';raw+=b3(raw)
gen_image=sha(raw)
g=bytes.fromhex(r['genesis'])+bytes.fromhex(r['empty_utxo_root'])+cap+gen_image+bytes.fromhex(r['genesis_proof_pin'])
a=json.loads((B/'tn10-sync-progress-store/oracle.json').read_text());x=json.loads((B/'tn10-window-acquisition/source-receipt.json').read_text())
vectors=json.loads((B/'cli-replay/public-tn10-same-block/vectors.json').read_text())
def ref(j):
    if j is None:return b'\0'*178
    d=a[j];f=x['fixtures'][d['scenario']]
    b=b'\1'+le(j,8)+bytes.fromhex(d['generation'])+bytes.fromhex(d['catalog'])+bytes.fromhex(f['source_pin'])+bytes.fromhex(d['checkpoint_pin'])+bytes.fromhex(vectors[8]['hash'])+le(d['high_water'],4)+bytes([2 if any(r['staged']for r in d['routes'])else 1])+le(len(d['routes']),2)+le(d['count'],2)
    assert len(b)==178;return b
def marker(epoch,clean,j):
    b=b'KBNODE01'+bytes([1,int(clean)])+le(epoch,8)+g+ref(j)
    assert len(b)==356;b+=sha(b);return sha(b).hex()
cases=[(1,False,None),(1,True,2),(2,False,2),(3,False,3),(3,True,3),(1,False,0),(2,False,1),(2,True,1)]
out={'capture_pin':cap.hex(),'genesis_image_sha256':gen_image.hex(),'genesis_proof_pin':r['genesis_proof_pin'],'markers':[dict(epoch=e,clean=c,revision=j,digest=marker(e,c,j))for e,c,j in cases]}
(P/'oracle.json').write_text(json.dumps(out,indent=2)+'\n')
arr=lambda v:'['+','.join(map(str,v))+']'
ls=['namespace kaspa.tn10_node_startup',f'fn capture_pin()->Vec<u8>{{{arr(cap)}}}',f'fn image_pin()->Vec<u8>{{{arr(gen_image)}}}',f'fn proof_pin()->Vec<u8>{{{arr(bytes.fromhex(r["genesis_proof_pin"]))}}}']
ls.append('fn expected_markers()->Vec<Vec<u8>>{['+','.join(arr(bytes.fromhex(z['digest']))for z in out['markers'])+']}')
ls.append('fn expected_progress()->Vec<Vec<u8>>{['+','.join(arr(bytes.fromhex(d['generation']))for d in a)+']}')
(P/'oracle.blood').write_text('\n'.join(ls)+'\n')
print('actual genesis image SHA',gen_image.hex(), 'marker digests', [z['digest'][:12] for z in out['markers']])
