#!/usr/bin/env python3
"""Documented bincode framing adapter; compile exact original SeqCommit methods and conversion.
No original serde/bincode crate is installed. Do not claim that stack ran.
"""
from pathlib import Path
import hashlib,json,subprocess,os,sys,re
H=Path(__file__).resolve().parent;P,R,S,RC=(Path(x).resolve()for x in sys.argv[1:5]);S.mkdir()
sha=lambda b:hashlib.sha256(b).hexdigest()
assert subprocess.check_output(['git','-C',R,'rev-parse','HEAD'],text=True).strip()=='2607c4629fe3eddad4e957247c6955358fc96e04'
pins={n:z for z,n in (l.split('  ')for l in (H/'RUST-SHA256.txt').read_text().splitlines())}
def read(n):
 b=(R/n).read_bytes();assert sha(b)==pins[n],n;return b.decode()
def block(s,m):
 i=s.index(m);j=s.index('{',i)+1;d=1
 while d:d+=(s[j]=='{')-(s[j]=='}');j+=1
 return s[i:j]
v=read('consensus/src/model/stores/virtual_state.rs');g=read('consensus/src/model/stores/ghostdag.rs');mu=read('crypto/muhash/src/lib.rs');reward=read('consensus/core/src/coinbase.rs')
for n in pins:read(n)
live=block(v,'pub struct VirtualState {');legacy=block(v,'struct PreToccataVirtualState {')
def fields(t):return re.findall(r'^\s*(?:pub )?(\w+):\s*[^,\n]+,',t,re.M)
assert fields(live)==['parents','ghostdag_data','daa_score','bits','past_median_time','multiset','utxo_diff','seq_commit','mergeset_rewards','mergeset_non_daa']
assert fields(legacy)==fields(live)[:7]+['accepted_id_digests']+fields(live)[8:]
ghost=block(g,'pub struct GhostdagData {');assert fields(ghost)==['blue_score','blue_work','selected_parent','mergeset_blues','mergeset_reds','blues_anticone_sizes']
assert fields(block(mu,'pub struct MuHash {'))==['numerator','denominator']
assert fields(block(reward,'pub struct BlockRewardData {'))==['subsidy','total_fees','script_public_key']
assert 'serializer.serialize_tuple(Self::LIMBS)' in read('math/src/uint.rs')
assert 'construct_uint!(Uint192, 3,' in read('math/src/lib.rs') and 'construct_uint!(Uint3072, 48)' in read('math/src/lib.rs')
assert 'pub type ScriptPublicKeyVersion = u16;' in read('consensus/core/src/tx/script_public_key.rs')
assert 'pub const HASH_SIZE: usize = 32;' in read('crypto/hashes/src/lib.rs')
assert 'pub type KType = u16;' in read('consensus/core/src/lib.rs')
assert 'name = "bincode"\nversion = "1.3.3"' in read('Cargo.lock') and 'name = "serde"\nversion = "1.0.228"' in read('Cargo.lock')
assert 'Uint3072(self.limbs).serialize(serializer)' in read('crypto/muhash/src/u3072.rs')
assert 'serde_impl_ser_fixed_bytes_ref!(Hash, HASH_SIZE)' in read('crypto/hashes/src/lib.rs')
assert 'serialize_tuple(len)' in read('utils/src/serde_bytes_fixed_ref/ser.rs')
assert 'ScriptPublicKeyInternal { version: self.version, script: &self.script }.serialize(serializer)' in read('consensus/core/src/tx/script_public_key.rs')
seq='#[derive(Clone,Copy,Debug,Default,PartialEq,Eq)]\n'+v[v.index('pub struct SeqCommit('):v.index('#[derive(Clone, Serialize, Deserialize, Default)]\npub struct VirtualState')]
conv=block(v,'impl From<PreToccataVirtualState> for VirtualState')
structs='\n'.join('#[derive(Clone)]\n'+t for t in [live,legacy,ghost,block(mu,'pub struct MuHash {'),block(reward,'pub struct BlockRewardData {')])
for n,t in [('seq.rs',seq),('records.rs',structs),('conversion.rs',conv)]: (S/n).write_text(t)
(S/'reference.rs').write_bytes((H/'reference.rs').read_bytes())
o=json.loads((P/'utxo-diff-value/oracle.json').read_text())['cases']
rawold=bytes.fromhex(o[0]['ordered']);migrated=bytes.fromhex(o[0]['migrated']);rawcurrent=bytes.fromhex(o[1]['ordered'])
# Existing previous canonical migration reorders maps lexicographically;
# new ordered nested encoder preserves original row order. Recover exact
# legacy->current physical order by matching prior record vectors.
def le(n,w):return int(n).to_bytes(w,'little')
def hashv(n):return bytes([n])*32
def seqbytes(xs):return le(len(xs),8)+b''.join(xs)
def parse_legacy_ordered(raw):
 at=0;out=b'';adds=removes=0
 for side in range(2):
  n=int.from_bytes(raw[at:at+8],'little');out+=raw[at:at+8];at+=8
  for _ in range(n):
   key=raw[at:at+36];at+=36;size=int.from_bytes(raw[at+10:at+18],'little');end=at+27+size
   out+=key+raw[at:end]+b'\x00';at=end
 assert at==len(raw)
 return out
ordered_migrated=parse_legacy_ordered(rawold)
# Independently encode full original field hierarchy, explicit field widths.
def common(nondefault):
 if not nondefault:
  parents=[hashv(0x77)];ghost=le(0,8)+bytes(24)+bytes(32)+seqbytes([])*2+le(0,8);daa=999;bits=0x1f00ffff;median=1700000000;numerator=le(1,384);denom=le(1,384);rewards=le(0,8);nondaa=seqbytes([])
 else:
  parents=[hashv(0x99),hashv(0x7c)];ghost=le(123,8)+le(0x0102030405060708,8)+le(0xf0e0d0c0b0a09080,8)+le(17,8)+hashv(0x22)+seqbytes([hashv(0x31),hashv(0x30)])+seqbytes([hashv(0x44)])+le(2,8)+hashv(0x31)+le(9,2)+hashv(0x30)+le(65535,2)
  daa=1234;bits=0x1e00ffff;median=1710000000;numerator=le(0x12345678,8)+bytes(368)+le(3,8);denom=le(0xabcdef,8)+bytes(368)+le(4,8)
  rewards=le(2,8)+hashv(0x51)+le(123,8)+le(456,8)+le(0,2)+le(3,8)+b'\x51\x52\x53'+hashv(0x50)+le(0xffffffffffffffff,8)+le(1,8)+le(65535,2)+le(0,8)
  nondaa=seqbytes([hashv(0x44),hashv(0x22)])
 prefix=seqbytes(parents)+ghost+le(daa,8)+le(bits,4)+le(median,8)+numerator+denom
 return prefix,rewards+nondaa
cases=[]
for label,mode,non,seq in [('original-legacy',0,False,[hashv(0x88)]),('legacy-nondefault-empty',0,True,[]),('legacy-nondefault-multi',0,True,[hashv(0x11),hashv(0x22)]),('current-nondefault',1,True,[hashv(0x10)]),('current-empty-seq',1,False,[])]:
 prefix,suffix=common(non);diff=rawold if mode==0 else rawcurrent
 before=prefix+diff+seqbytes(seq)+suffix
 target=prefix+(ordered_migrated if mode==0 else diff)+seqbytes(seq if len(seq)==1 else [bytes(32)])+suffix
 cases.append(dict(name=label,legacy=mode==0,nondefault=non,digest_count=len(seq),seq_commit=(seq[0]if len(seq)==1 else bytes(32)).hex(),raw=before.hex(),projected=target.hex(),diff_offset=len(prefix),diff_bytes=len(diff),seq_offset=len(prefix)+len(diff),seq_bytes=8+32*len(seq)))
lines=[f'{int(c["legacy"])} {int(c["nondefault"])} {c["digest_count"]} '+(rawold if c['legacy'] else rawcurrent).hex()+' '+(ordered_migrated if c['legacy'] else rawcurrent).hex() for c in cases]
subprocess.run([RC,'--edition=2024','-C','opt-level=1',S/'reference.rs','-o',S/'reference'],env=dict(os.environ,RUSTC_BOOTSTRAP='1'),check=True)
out=subprocess.run([S/'reference'],input=('\n'.join(lines)+'\n').encode(),capture_output=True,check=True).stdout.decode()
expected=''.join(c['raw']+' '+c['projected']+'\n'for c in cases)+'SEQ_CONTROL_OK\n'
assert out==expected,(len(out),len(expected),next(((a[:100],b[:100])for a,b in zip(out.splitlines(),expected.splitlines())if a!=b),None))
receipt=dict(rust_commit='2607c4629fe3eddad4e957247c6955358fc96e04',source_pins=pins,compiled_exact_methods=['SeqCommit::from_legacy_digests','SeqCommit::serialize','SeqCommit::deserialize','From<PreToccataVirtualState> for VirtualState'],full_row_cases=len(cases),original_serde_bincode_crates_executed=False,documented_binary_adapter=True,source_order_checked=True,native_oracle_sha256=sha(out.encode()),cases=cases)
print(json.dumps(receipt,sort_keys=True,indent=2))
