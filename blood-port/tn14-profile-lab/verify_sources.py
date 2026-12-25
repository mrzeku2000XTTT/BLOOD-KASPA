"""Offline fixture verifier. Point it at the four downloaded pinned sources (see README)."""
import hashlib, json, re, struct, sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
PIN="e14645cb9ff99d0d01ad10f3ac5833a7791ee2ff"
sources={
"genesis.rs":("consensus/core/src/config/genesis.rs","9f760979907dffc0d980a9c9037cf7fd15393c5719b8e99da4a905fee28d6499"),
"params.rs":("consensus/core/src/config/params.rs","c05c95f2634a741f168ae863b941a5a652fc86ce374e4657fd88d51cfb016e2b"),
"quhash.rs":("crypto/quhash/src/lib.rs","ef04fe926ea15f40194b46517a946ba0df110c94eae3241781c43dac9f436ca7"),
"network.rs":("consensus/core/src/network.rs","15b73f66d3c0eb29b0a7eb94839cf9179b159c71a7ad767cffa6b635cb88612e")
}
def digest(b): return hashlib.sha256(b).hexdigest()
def arr(s): return bytes(int(n,16) for n in re.findall(r'0x([a-fA-F0-9]{2})\b',s))
def section(txt,key): return txt.split(key,1)[1].split('};',1)[0]
def field(s,k): return arr(s.split(k+': Hash::from_bytes([',1)[1].split('])',1)[0])
def num(s,k): return int(re.search(r'^\s+'+k+r': ([0-9a-fxA-F_]+),',s,re.M)[1].replace('_',''),0)
def main():
    if not 2<=len(sys.argv)<=3: sys.exit('verify_sources.py SOURCE_DIR [--generate]')
    src=Path(sys.argv[1])
    t={}
    for name,(_,want) in sources.items():
        b=(src/name).read_bytes(); assert digest(b)==want, name; t[name]=b.decode()
    g=t['genesis.rs']; base=section(g,'pub const TESTNET_GENESIS:'); g14=section(g,'pub const TESTNET14_GENESIS:')
    assert '..TESTNET_GENESIS' in g14 and 'utxo_commitment: EMPTY_QUHASH' in g14
    merkle=field(g14,'hash_merkle_root'); tag=field(g14,'hash')
    commitment=arr(t['quhash.rs'].split('pub const EMPTY_QUHASH: Hash = Hash::from_bytes([',1)[1].split('])',1)[0])
    assert len(merkle)==len(tag)==len(commitment)==32
    version=num(base,'version'); time=num(g14,'timestamp'); bits=num(base,'bits'); nonce=num(g14,'nonce'); daa=num(base,'daa_score')
    raw=struct.pack('<HQ',version,0)+merkle+bytes(32)+commitment+struct.pack('<QIQQQQ',time,bits,nonce,daa,0,0)+bytes(32)
    assert len(raw)==182 and hashlib.blake2b(raw,key=b'BlockHash',digest_size=32).digest()==tag
    params=section(t['params.rs'],'pub const TESTNET14_PARAMS:')
    for key in ('n-testnet-14.kaspa.ws','NetworkType::Testnet, 14','genesis: TESTNET14_GENESIS','BlockrateParams::new::<10>','pq_activation: ForkActivation::always()'): assert key in params,key
    assert 'assert_eq!(TESTNET14_PARAMS.block_version(), 3)' in t['params.rs'] and 'Some(14) => 16811' in t['network.rs']
    fixture={'upstream':PIN,'sources':{path:sha for path,sha in sources.values()},'genesis':tag.hex(),'merkle':merkle.hex(),'empty_quhash':commitment.hex(),'preimage':raw.hex(),'version':version,'bits':bits,'nonce':nonce,'timestamp':time,'daa':daa}
    path=HERE/'reference.json'; fjson=json.dumps(fixture,sort_keys=True,indent=2)+'\n'
    bl=lambda b: '['+','.join(str(n) for n in b)+']'
    bsrc='// Generated from the three immutable genesis inputs by verify_sources.py.\nnamespace kaspa.tn14_profile\nfn fixture() -> Vec<u8> { '+bl(raw)+' }\nfn tn10_id() -> Vec<u8> { '+bl(field(base,'hash'))+' }\n'
    if sys.argv[2:]==['--generate']: path.write_text(fjson); (HERE/'fixture_tests.blood').write_text(bsrc)
    else: assert json.loads(path.read_text())==fixture and (HERE/'fixture_tests.blood').read_text()==bsrc
    print('source digests and 182-byte BLAKE2b-256 header identity OK:',tag.hex())
if __name__=='__main__': main()
