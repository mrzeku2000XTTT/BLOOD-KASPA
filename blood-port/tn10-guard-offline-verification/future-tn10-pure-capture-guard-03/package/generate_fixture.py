#!/usr/bin/env python3
"""Re-encode three already supplied canonical public headers; no actual wire capture."""
import gzip,hashlib,json,pathlib,sys
from itertools import groupby
H=lambda b:hashlib.sha256(b).hexdigest()
def var(n):
    o=bytearray()
    while n>=128:o.append((n&127)|128);n>>=7
    o.append(n);return bytes(o)
def scalar(k,n):return var(k*8)+var(n) if n else b''
def field(k,b):return var(k*8+2)+var(len(b))+b
def hp(k,h):return field(k,field(1,bytes.fromhex(h)))
def levels(h):return tuple(tuple(r['parentHashes']) for r in h['parents'])
def preimage(h):
    le=lambda x,w=8:int(x).to_bytes(w,'little')
    p=levels(h);o=le(h['version'],2)+le(len(p))
    for l in p:o+=le(len(l))+b''.join(bytes.fromhex(x)for x in l)
    for k in ('hashMerkleRoot','acceptedIdMerkleRoot','utxoCommitment'):o+=bytes.fromhex(h[k])
    o+=le(h['timestamp'])+le(h['bits'],4)+le(h['nonce'])+le(h['daaScore'])+le(h['blueScore'])
    work=int(h['blueWork'] or '0',16).to_bytes(24,'big').lstrip(b'\0')
    return o+le(len(work))+work+bytes.fromhex(h['pruningPoint'])
def encode(h):
    o=scalar(1,h['version'])+hp(3,h['hashMerkleRoot'])+hp(4,h['acceptedIdMerkleRoot'])+hp(5,h['utxoCommitment'])
    for k,n in [(6,h['timestamp']),(7,h['bits']),(8,h['nonce']),(9,h['daaScore'])]:o+=scalar(k,int(n))
    work=int(h['blueWork'] or '0',16).to_bytes(24,'big').lstrip(b'\0')
    if work:o+=field(10,work)
    n=0
    for parents,g in groupby(levels(h)):
        n+=sum(1 for _ in g)
        o+=field(12,b''.join(hp(1,p) for p in parents)+scalar(2,n))
    o+=scalar(13,int(h['blueScore']))+hp(14,h['pruningPoint'])
    return o
def emit(name,b):
    chunks=[','.join(str(x) for x in b[i:i+30]) for i in range(0,len(b),30)]
    return 'priv fn '+name+'()->Vec<u8>{[\n    '+',\n    '.join(chunks)+'\n]}\n'
def target(bits):
    exp=bits>>24;mant=bits&0xffffff
    assert mant<=0x7fffff
    return mant>>(8*(3-exp)) if exp<=3 else mant<<(8*(exp-3))
def make(p):
    f=p/'tn10-header-bundle-context/public-header-bundle.json.gz';b=f.read_bytes()
    assert H(b)=='6b31af1832280d1e4c849e82da480234a4e8ad06e4b4563e7de1e95b3ea598ac'
    f2=p/'tn10-header-bundle-context/source-receipt.json';r=f2.read_bytes()
    assert H(r)=='f05fe16a039f20568d129dd8cc7f7f94f45c9aac307035035200a92893bdec1e'
    rows=json.loads(gzip.decompress(b))['rows'];proof=json.loads(r)['fixtures']['actual_full']['proofs'];assert len(rows)==len(proof)==251
    indices=[250,249,248];hashes=[rows[i]['id']for i in [250,249,247]]
    point=rows[250]['header']['pruningPoint'];hashes.append(point);assert len(set(hashes))==4
    out="// Re-encoded genuine public current headers; SYNTHETIC locator/ranges, no actual network capture.\nnamespace kaspa.captureguard\n"
    receipt=[]
    for i in indices:
        h=rows[i]['header'];p0=proof[i];c=preimage(h);hid=hashlib.blake2b(c,key=b'BlockHash',digest_size=32).hexdigest()
        assert hid==rows[i]['id']==p0['hash'];assert h['version']==2
        assert int.from_bytes(bytes.fromhex(p0['pow']),'little')<=target(h['bits'])
        assert rows[i-1]['id'] in levels(h)[0]
        w=encode(h);out+=emit('fixture_header_'+str(i),w)
        receipt.append({'row':i,'id':hid,'canonical_sha256':H(c),'reencoded_raw_sha256':H(w),'reencoded_raw_bytes':len(w),'previous_fixed_pow_receipt':p0['pow']})
    loc=b''.join(hp(1,h) for h in hashes)
    out+=emit('fixture_locator_payload',loc)
    rec={'scope':'static public-source re-encoding and three canonical BlockHash checks; prior fixed proof receipt checked against declared target (not a fresh PoW run); locator/range grouping synthetic, not actual peer transcript or proof',
      'public_header_bundle_sha256':H(b),'previous_proof_receipt_sha256':H(r),'headers':receipt,'claimed_synthetic_locator':hashes,'locator_payload_sha256':H(loc),'fixture_blood_sha256':H(out.encode()),'blood_tests_run':False,'authority':False}
    return out,rec
if __name__=='__main__':
    here=pathlib.Path(__file__).resolve().parent
    out,receipt=make(pathlib.Path(sys.argv[1]))
    if '--check' in sys.argv:
        assert (here/'fixture_headers.blood').read_text()==out
        assert json.loads((here/'FIXTURE-SOURCE.json').read_text())==receipt
        print(json.dumps(receipt,sort_keys=True))
    else:
        (here/'fixture_headers.blood').write_text(out)
        (here/'FIXTURE-SOURCE.json').write_text(json.dumps(receipt,indent=2,sort_keys=True)+'\n')
