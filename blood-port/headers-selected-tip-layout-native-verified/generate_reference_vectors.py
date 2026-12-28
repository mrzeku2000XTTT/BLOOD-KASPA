"""Derive Bincode-1.3.3 fixed-int layout expectations from pinned original
SortableBlock/Hash/Uint192 serde declarations. No Rust/Blood execution and
no physical 07 row asserted. Inputs synthetic serialization shape only.
"""
from pathlib import Path
import hashlib,json
D=Path(__file__).resolve().parent
mx=2**64-1
ascending=bytes(range(32))
mixed=(0x0123456789abcdef,0xfedcba9876543210,0x1122334455667788)
cases=[
 ('all_zero_shape',bytes(32),(0,0,0)),
 ('origin_zero_shape',bytes([254])*32,(0,0,0)),
 ('mixed_limb_byte_order',ascending,mixed),
 ('same_hash_changed_high_limb',ascending,(mixed[0],mixed[1],mixed[2]+1)),
 ('high_limb_one',bytes(32),(0,0,1)),
 ('lower_limbs_full',bytes([255])*32,(mx,mx,0)),
 ('raw_hash_first_byte',bytes([1])+bytes(31),(7,0,0)),
 ('raw_hash_last_byte',bytes(31)+bytes([255]),(7,0,0)),
 ('max_work_shape',bytes(range(31,-1,-1)),(mx,mx,mx)),
 ('exact_duplicate',ascending,mixed),
]
def ser(w):return b''.join(i.to_bytes(8,'little')for i in w)
def rank(h,w):return (int.from_bytes(ser(w),'little'),h)
def compare(a,b):return int(a>b)-int(a<b)
vectors=[]
for n,h,w in cases:
 raw=h+ser(w);assert len(raw)==56
 vectors.append(dict(label=n,hash_hex=h.hex(),limbs_low_first=[f'{l:016x}'for l in w],blue_work_le_hex=ser(w).hex(),value_hex=raw.hex(),value_sha256=hashlib.sha256(raw).hexdigest()))
comparisons=[]
for i,(_,h,w)in enumerate(cases):
 for j,(_,h2,w2)in enumerate(cases):
  comparisons.append(dict(a=i,b=j,rank=compare(rank(h,w),rank(h2,w2)),original_partial_eq_hash_only=h==h2,exact_fields_equal=h==h2 and w==w2))
o=dict(scope='source-derived serializer expectations only; all supplied shape inputs are synthetic, not actual current/archival HST records; no original Rust execution or new Blood runtime',rust_ref='2607c4629fe3eddad4e957247c6955358fc96e04',key_hex='07',exact_value_bytes=56,raw_hash_first_bytes=32,work_limb_count=3,work_limb_encoding='little-endian u64 each, low first',trailing_byte_policy='strict observation refuses; original bincode::deserialize default allows trailing',vectors=vectors,comparisons=comparisons)
ref=json.dumps(o,indent=2)+'\n'
(D/'SOURCE-DERIVED-BINCODE-VECTORS.json').write_text(ref)
v='\n'.join('    out.push(hst_fixture_hex(b"'+x['value_hex']+'"))'for x in vectors)
h='\n'.join('    out.push(hst_fixture_hex(b"'+x['hash_hex']+'"))'for x in vectors)
w='\n'.join('    out.push(hst_fixture_hex(b"'+x['blue_work_le_hex']+'"))'for x in vectors)
cmp=','.join(str(x['rank'])for x in comparisons)
eq=','.join('true'if x['original_partial_eq_hash_only']else'false'for x in comparisons)
exact=','.join('true'if x['exact_fields_equal']else'false'for x in comparisons)
text='''// Source-derived Bincode expectations. All supplied values synthetic shape
// examples, not physical HST evidence, and no writer/authority exists.
namespace kaspa.order
priv fn hst_fixture_hex(v:[u8])->Vec<u8>{
    let out:Vec<u8>=[]
    for j in 0..v.len()/2{
        let a=v[2*j];let b=v[2*j+1]
        out.push((if a<=57{a-48}else{a-87})*16+(if b<=57{b-48}else{b-87}))
    };move out
}
priv fn hst_fixture_values()->Vec<Vec<u8>>{
    let out:Vec<Vec<u8>>=[]
'''+v+'''
    move out
}
priv fn hst_fixture_hashes()->Vec<Vec<u8>>{
    let out:Vec<Vec<u8>>=[]
'''+h+'''
    move out
}
priv fn hst_fixture_works()->Vec<Vec<u8>>{
    let out:Vec<Vec<u8>>=[]
'''+w+'''
    move out
}
test "source-derived exact 07 layout decodes ten supplied modeled values without asserting a physical row"{
    let vals=hst_fixture_values();let hashes=hst_fixture_hashes();let works=hst_fixture_works()
    assert vals.len()==10&&hashes.len()==10&&works.len()==10
    for i in 0..vals.len(){
        let .Some(r)=decode_supplied_headers_selected_tip([7u8],vals[i]) else{assert false;return}
        let f=supplied_headers_selected_tip_fields(r)
        assert f.hash==hashes[i]&&f.blue_work_le==works[i]
    }
}
test "source-derived original sortable block rank and hash-only equality distinct from exact record equality"{
    let vals=hst_fixture_values();let decoded:Vec<SuppliedHeadersSelectedTip>=[]
    for v in vals{
        let .Some(r)=decode_supplied_headers_selected_tip([7u8],v) else{assert false;return}
        decoded.push(move r)
    }
    let rank:Vec<i64>=['''+cmp+''']
    let same_hash:Vec<bool>=['''+eq+''']
    let exact:Vec<bool>=['''+exact+''']
    assert decoded.len()==10&&rank.len()==100&&same_hash.len()==100&&exact.len()==100
    for i in 0..10{
        for j in 0..10{
            let k=i*10+j
            assert compare_supplied_headers_selected_tips(decoded[i],decoded[j])==.Some(rank[k])
            assert supplied_headers_selected_tip_same_hash(decoded[i],decoded[j])==same_hash[k]
            assert supplied_headers_selected_tip_exact_fields(decoded[i],decoded[j])==exact[k]
        }
    }
}
test "strict 07 singleton refuses truncation trailing bytes and alternate key shapes"{
    let vals=hst_fixture_values();let v=vals[2]
    for n in 0..56{assert decode_supplied_headers_selected_tip([7u8],v[0..n]).is_none()}
    let trailing=v.clone();trailing.push(0)
    assert decode_supplied_headers_selected_tip([7u8],trailing).is_none()
    trailing.push(255)
    assert decode_supplied_headers_selected_tip([7u8],trailing).is_none()
    assert decode_supplied_headers_selected_tip([],v).is_none()
    assert decode_supplied_headers_selected_tip([6u8],v).is_none()
    assert decode_supplied_headers_selected_tip([8u8],v).is_none()
    assert decode_supplied_headers_selected_tip([7u8,0u8],v).is_none()
    assert decode_supplied_headers_selected_tip([7u8,1u8],v).is_none()
    assert decode_supplied_headers_selected_tip([61u8],v).is_none()
    assert decode_supplied_headers_selected_tip([23u8],v).is_none()
    let keyed:Vec<u8>=[7u8];for _ in 0..32{keyed.push(0)}
    assert decode_supplied_headers_selected_tip(keyed,v).is_none()
}
'''
(D/'headers_selected_tip_layout_tests.blood').write_text(text)
