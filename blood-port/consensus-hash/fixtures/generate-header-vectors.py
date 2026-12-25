#!/usr/bin/env python3
"""Independent CPython stdlib oracle: keyed BLAKE2b verifies extracted genesis against official hash."""
import hashlib, json, re, struct, pathlib, subprocess
from sys import argv
ROOT=pathlib.Path(argv[1] if len(argv)>1 else pathlib.Path(__file__).resolve().parents[2]/'kaspa-blood-port-reference').resolve()
COMMIT='2607c4629fe3eddad4e957247c6955358fc96e04'
assert subprocess.check_output(['git','-C',str(ROOT),'rev-parse','v2.3.0^{commit}'],text=True).strip() == COMMIT
def source(path): return subprocess.check_output(['git','-C',str(ROOT),'show',COMMIT+':'+path],text=True)
p=source('consensus/core/src/config/genesis.rs')
m=source('crypto/muhash/src/lib.rs')
def arr(s):
    s=re.sub(r'//[^\n]*','',s)
    return bytes(int(n,16) for n in re.findall(r'0x[0-9a-fA-F]+',s))
def b(v): return bytes.fromhex(v)
z=bytes(32)
empty=arr(re.search(r'EMPTY_MUHASH: Hash = Hash::from_bytes\(\[(.*?)\]\)',m,re.S)[1])
def preimage(h,ts=None,nonce=None):
    le=lambda x: struct.pack('<Q',x)
    work=h['blue_work_be'].lstrip(b'\0')
    return (struct.pack('<H',h['version'])+le(len(h['levels']))+
        b''.join(le(len(level))+b''.join(level) for level in h['levels'])+
        h['hash_merkle_root']+h['accepted_id_merkle_root']+h['utxo_commitment']+
        le(h['timestamp'] if ts is None else ts)+struct.pack('<I',h['bits'])+
        le(h['nonce'] if nonce is None else nonce)+le(h['daa_score'])+le(h['blue_score'])+
        le(len(work))+work+h['pruning_point'])
def hsh(data): return hashlib.blake2b(data,digest_size=32,key=b'BlockHash').hexdigest()
rows=[]
for name in ['GENESIS','TESTNET_GENESIS','SIMNET_GENESIS','DEVNET_GENESIS']:
    data=re.search(r'pub const '+name+r': GenesisBlock = GenesisBlock \{(.*?)#\[rustfmt::skip\]',p,re.S)[1]
    clean=re.sub(r'//[^\n]*','',data)
    get=lambda field: int(re.search(r'\b'+field+r':\s*(0x[0-9a-fA-F]+|[0-9]+)',clean)[1],0)
    getarr=lambda field: arr(re.search(r'\b'+field+r':\s*Hash::from_bytes\(\[(.*?)\]\)',clean,re.S)[1])
    h=dict(version=get('version'), levels=[], hash_merkle_root=getarr('hash_merkle_root'),
      accepted_id_merkle_root=z,utxo_commitment=getarr('utxo_commitment') if name=='GENESIS' else empty,
      timestamp=get('timestamp'),bits=get('bits'),nonce=get('nonce'),daa_score=get('daa_score'),blue_score=0,blue_work_be=bytes(24),pruning_point=z)
    d=preimage(h)
    expected=getarr('hash').hex()
    assert hsh(d)==expected, (name,hsh(d),expected)
    rows.append((name.lower(),h,d,expected,None,None,'published genesis hash from pinned source'))
# upstream header_hashing fixture uses Hash::from_u64_word(1), see crypto/hashes.
one=bytes(24)+struct.pack('<Q',1)
h=dict(version=1, levels=[[one]], hash_merkle_root=z,accepted_id_merkle_root=z,utxo_commitment=z,
       timestamp=234,bits=23,nonce=567,daa_score=0,blue_score=0,blue_work_be=bytes(24),pruning_point=z)
rows.append(('official_header_test',h,preimage(h),hsh(preimage(h)),None,None,'source unit test fields; hash derived by independent Python oracle'))
h2=h|dict(levels=[[one,z],[one,z],[],[bytes(range(32))]],blue_work_be=(123456).to_bytes(24,'big'),timestamp=2**64-1,nonce=2**64-1,daa_score=2**64-1,blue_score=2**64-1,bits=2**32-1,version=2**16-1,hash_merkle_root=bytes(range(32)),accepted_id_merkle_root=bytes(reversed(range(32))),utxo_commitment=bytes([127])*32,pruning_point=bytes([255])*32)
rows.append(('expanded_parents_and_blue_work',h2,preimage(h2),hsh(preimage(h2)),None,None,'synthetic boundary fixture using source blue-work 123456 vector'))
h3=h2|dict(blue_work_be=bytes([255])*24)
rows.append(('override_nonce_time_and_full_blue_work',h3,preimage(h3,0,0),hsh(preimage(h3,0,0)),0,0,'synthetic full-width work + zero nonce/time override'))
def blist(data):
    return '['+','.join(map(str,data))+']'
def header(h):
    parts=[f'{k}: '+(blist(v) if isinstance(v,bytes) else str(v)) for k,v in h.items() if k!='levels']
    parts+= ['level_counts: '+blist([len(l) for l in h['levels']]),'parents: '+blist(b''.join(x for l in h['levels'] for x in l))]
    return 'Header {'+', '.join(parts)+'}'
src=['namespace kaspa.header','']
receipt=[]
for name,h,d,hh,ts,nonce,origin in rows:
    header_obj={k:(v.hex() if isinstance(v,bytes) else [[x.hex() for x in l] for l in v] if k=='levels' else v) for k,v in h.items()}
    receipt.append(dict(name=name,origin=origin,header=header_obj,preimage_hex=d.hex(),blake2b_hash=hh,override_timestamp=ts,override_nonce=nonce))
    src += [f'test "{name}" {{',f'    let h = {header(h)}',f'    let .Some(actual) = '+('preimage(h)' if ts is None else f'preimage_override(h, {ts}, {nonce})')+' else { assert false; return }',f'    let expected: Vec<u8> = {blist(d)}','    assert actual == expected','}','']
# reject malformed dimensions and counts. Use verified known fixture header to generate standalone tests.
g=rows[1][1]
for name,change in [
    ('wrong_hash_length',{'hash_merkle_root':bytes(31)}),
    ('wrong_blue_work_width',{'blue_work_be':bytes(23)}),
    ('count_parent_mismatch',{'levels':[[z]]}),
    ('excess_parent_levels',{'levels':[[] for i in range(256)]}),
]:
    hh=header(g|change)
    if name=='count_parent_mismatch':
        hh=hh.replace('parents: '+blist(z), 'parents: []')
    src += [f'test "{name}" {{',f'    let h = {hh}','    assert preimage(h).is_none()','}','']
here=pathlib.Path(__file__).parent
(here/'header-vectors.json').write_text(json.dumps(receipt,indent=2)+'\n')
(here.parent/'header_tests.blood').write_text('\n'.join(src)+'\n')
print('Published genesis hash matches:',4)
print('Generated',len(rows),'positive byte fixtures and 4 malformed fixtures')
