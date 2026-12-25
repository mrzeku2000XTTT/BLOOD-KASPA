#!/usr/bin/env python3
"""Public verification vectors only. No signing, key derivation, network or secret inputs.
Independent affine verification checks frozen BIP340 + pinned Kaspa booleans
before exporting Blood test cases. Not called by production Blood code.
"""
from pathlib import Path
import csv, hashlib, json, sys
HERE=Path(__file__).resolve().parent
P=0xfffffffffffffffffffffffffffffffffffffffffffffffffffffffefffffc2f
N=0xfffffffffffffffffffffffffffffffebaaedce6af48a03bbfd25e8cd0364141
G=(0x79be667ef9dcbbac55a06295ce870b07029bfcdb2dce28d959f2815b16f81798,
   0x483ada7726a3c4655da4fbfc0e1108a8fd17b448a68554199c47d08ffb10d4b8)
def lift(x, parity):
    if not 0<=x<P: return None
    y=pow((x*x*x+7)%P,(P+1)//4,P)
    if (y*y-x*x*x-7)%P!=0:return None
    if y%2!=parity:y=P-y
    return x,y
def add(a,b):
    if a is None:return b
    if b is None:return a
    x,y=a; u,v=b
    if x==u:
        if (y+v)%P==0:return None
        m=(3*x*x*pow(2*y,-1,P))%P
    else:m=((v-y)*pow(u-x,-1,P))%P
    z=(m*m-x-u)%P
    return z,(m*(x-z)-y)%P
def mul(k,q):
    a=None
    while k:
        if k&1:a=add(a,q)
        q=add(q,q);k>>=1
    return a
def verify(mode,key,msg,sig):
    b=lambda x:int.from_bytes(x,'big')
    if len(msg)!=32:return 'InvalidDigestLength'
    if len(key)!=(32 if mode=='schnorr' else 33):return 'InvalidPublicKeyLength'
    if mode=='ecdsa' and key[0] not in (2,3):return 'InvalidPublicKey'
    q=lift(b(key if mode=='schnorr' else key[1:]),0 if mode=='schnorr' else key[0]&1)
    if q is None:return 'InvalidPublicKey'
    if len(sig)!=64:return 'InvalidSignatureLength'
    r,s=b(sig[:32]),b(sig[32:])
    if mode=='schnorr':
        if r>=P or s>=N:return 'Invalid'
        tag=hashlib.sha256(b'BIP0340/challenge').digest()
        e=b(hashlib.sha256(tag+tag+sig[:32]+key+msg).digest())%N
        t=add(mul(s,G),mul((-e)%N,q))
        return 'Valid' if t and t[0]==r and t[1]%2==0 else 'Invalid'
    if r>=N or s>=N:return 'InvalidSignatureEncoding'
    if not 0<r<N or not 0<s<=N//2:return 'Invalid'
    w=pow(s,-1,N)
    t=add(mul(b(msg)*w%N,G),mul(r*w%N,q))
    return 'Valid' if t and t[0]%N==r else 'Invalid'

def h(b):return f'from_hex("{b.hex()}")'
def emit(name,mode,key,msg,sig,want):
    assert verify(mode,key,msg,sig)==want,(name,want,verify(mode,key,msg,sig))
    return f'test "{name}" {{\n    assert verify_{mode}({h(key)},{h(msg)},{h(sig)})?==Verification.{want}\n}}\n'
def main():
    script=HERE/'../../crypto/txscript/test-data/script_tests.json'
    raw=script.read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='be49304b40f56e83240f73be088626aa8e441a0b319372239bb5fe4911dc99aa'
    corpus=json.loads(raw)
    s=['namespace kaspa.sigverify','// Generated from official public-only CSV and pinned Kaspa script fixtures.']
    rows=list(csv.DictReader((HERE/'bip340-public-vectors.csv').open()))
    assert [int(row['index']) for row in rows]==list(range(15))
    for row in rows:
        i=int(row['index']); k,m,v=(bytes.fromhex(row[c]) for c in ('public_key','digest','signature'))
        # These two malformed public keys produce distinct hard errors.
        want='Valid' if row['valid']=='TRUE' else 'InvalidPublicKey' if i in (5,14) else 'Invalid'
        s.append(emit(f'BIP340 public vector {i}','schnorr',k,m,v,want))
    selected=list(range(678,695))+[704]
    # Remaining 699..703,705 are duplicates; 695..698 and 706..707 test the stack, not crypto.
    cases=[]
    for i in selected:
        row=corpus[i]
        assert row[0]==''; parts=row[1].split()
        pushed=[]
        while parts and (parts[0]=='0' or parts[0].startswith('0x')):
            n=int(parts.pop(0),0)
            val=bytes.fromhex(parts.pop(0)[2:]) if n else b''
            assert len(val)==n
            pushed.append(val)
        sig,msg,key=pushed
        mode='ecdsa' if parts[0]=='CHECKSIGFROMSTACKECDSA' else 'schnorr'
        assert parts[0] in ('CHECKSIGFROMSTACKECDSA','CHECKSIGFROMSTACK')
        want={'INVALID_SIG':'InvalidSignatureLength','PUBKEYFORMAT':'InvalidPublicKeyLength','UNKNOWN_ERROR':'InvalidDigestLength'}.get(row[3])
        if want is None:
            assert row[3]=='OK'
            want='Invalid' if 'NOT' in parts else 'Valid'
        s.append(emit(f'Kaspa pinned public digest row {i}',mode,key,msg,sig,want))
        cases.append((mode,key,msg,sig))
    mode,k,m,v=cases[1]
    # Public encoding boundary negatives, no signing or private scalar material.
    r,low_s=v[:32],int.from_bytes(v[32:],'big')
    extra=[
        ('compact ECDSA high S rejected',mode,k,m,r+(N-low_s).to_bytes(32,'big'),'Invalid'),
        ('compact ECDSA r equals order',mode,k,m,N.to_bytes(32,'big')+v[32:],'InvalidSignatureEncoding'),
        ('compact ECDSA s equals order',mode,k,m,r+N.to_bytes(32,'big'),'InvalidSignatureEncoding'),
        ('compact ECDSA invalid compressed prefix',mode,b'\x04'+k[1:],m,v,'InvalidPublicKey'),
        ('compact ECDSA coordinate equal field',mode,b'\x02'+P.to_bytes(32,'big'),m,v,'InvalidPublicKey'),
        ('compact ECDSA signature with hash type suffix',mode,k,m,v+b'\x01','InvalidSignatureLength')
    ]
    mode,k,m,v=cases[0]
    extra.append(('Schnorr raw signature with hash type suffix',mode,k,m,v+b'\x01','InvalidSignatureLength'))
    for name,mode,k,m,v,want in extra:s.append(emit(name,mode,k,m,v,want))
    out='\n\n'.join(s)+'\n'
    p=HERE/'public_vectors_tests.blood'
    if '--check' in sys.argv:
        assert p.read_text()==out
    else:p.write_text(out)
    print(f'{len(rows)} BIP340 + {len(selected)} Kaspa + {len(extra)} boundary cases verified in independent affine Python, {hashlib.sha256(out.encode()).hexdigest()}')
if __name__=='__main__':main()
