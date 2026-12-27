#!/usr/bin/env python3
"""Source-only corrective transforms, no workspace write unless --out explicitly new."""
from pathlib import Path
import argparse,hashlib,json
p=argparse.ArgumentParser();p.add_argument('preview',type=Path);p.add_argument('strict',type=Path);p.add_argument('--out',type=Path);a=p.parse_args()
h=lambda x:hashlib.sha256(x.encode()).hexdigest()
P=a.preview.read_text();S=a.strict.read_text()
assert h(P)=='7b85eca9e2dcd3d0e89ff947ac446ab94682e1e5c38717261143c1b9103409d8'
assert h(S)=='626d3b64f2dfe8bae3bf8fc2cbb261952c8c954960899651f182b2f2953b23ef'
def one(x,old,new):
 assert x.count(old)==1,old
 return x.replace(old,new)
P=one(P,' total+=ps.len();if total>522240{return .Err(.Metadata)}',''' // Exact same bounded historical inspection profile as the decoder;
  // this MUST NOT replace original generic max-uncompressed-parents.
  if i==0&&ps.contains(Vec.filled(32,254u8)){return .Err(.Metadata)}
  total+=ps.len();if total>384{return .Err(.Metadata)}''')
P=one(P,'priv fn h211_bitlen(x:[u8])->u64{','''// Source-derived ordinary regular Custom450 GHOSTDAG shape. The original
// new_with_selected_parent inserts its entry. Each accepted later blue
// insertion adds itself and at most K=20 affected existing blue peers.
// Therefore the sparse map can hold older blue IDs, but is bounded by
// 1+(blue_count-1)*(K+1), NOT an arbitrary generic 256 entries.
// This is an ordinary-scope rule guard, not a generic bincode rule or a
// proof that all older sparse members are genuine DAG peers.
priv fn h211_regular_gd_shape(g:OriginalGhostFields)->bool{
 let nb=g.blues.len();let nr=g.reds.len()
 if nb==0||nb>21||nr>64||nb+nr>64||g.score<nb||g.selected.len()!=32||g.work_le.len()!=24||
    !h211_ids_valid(g.blues,21)||!h211_ids_valid(g.reds,64)||g.blues[0]!=g.selected{return false}
 if g.sparse_by_hash.len()>1+(nb-1)*21{return false}
 let keys:Vec<Vec<u8>>=[]
 for q in g.sparse_by_hash{
  if q.id.len()!=32||q.size>20||keys.contains(q.id){return false};keys.push(q.id.clone())
 }
 for b in g.blues{if !keys.contains(b){return false}}
 for r in g.reds{if g.blues.contains(r)||keys.contains(r){return false}}
 true
}
priv fn h211_bitlen(x:[u8])->u64{''')
P=one(P,'!h211_ids_valid(g.reds,256)','!h211_ids_valid(g.reds,64)')
P=one(P,'!g.direct_parents.contains(g.selected)||g.sparse.len()>256','!g.direct_parents.contains(g.selected)||g.blues.len()+g.reds.len()>64||g.sparse.len()>1+(g.blues.len()-1)*21')
P=one(P,' let hv=h211_header_layout(hdr);',' if !h211_regular_gd_shape(gd){return .Err(.Metadata)}\n let hv=h211_header_layout(hdr);')
S=one(S,' let n=f211_uint(data,mut c,8)?;if n>cap{return .None};let ids:Vec<Vec<u8>>=[]',''' let n=f211_uint(data,mut c,8)?
 if c.at>data.len()||n>cap||n>(data.len()-c.at)/32{return .None};let ids:Vec<Vec<u8>>=[]''')
# Bound total expanded canonical length before allocation; validate fixed
# typed fields too, since this private helper may have future callers.
beg=S.index(' if h.parents.len()==0||h.parents.len()>255');end=S.index('\n .Some(move b)\n}',beg)
old=S[beg:end];S=one(S,old,''' if h.parents.len()==0||h.parents.len()>255||h.hash.len()!=32||h.work_le.len()!=24||
    h.hash_merkle_root.len()!=32||h.accepted_id_merkle_root.len()!=32||h.utxo_commitment.len()!=32||h.pruning.len()!=32{return .None}
 let total=h.parents[h.parents.len()-1].cumulative.to_u64()
 let prev:u64=0;let refs:u64=0;let old:Vec<Vec<u8>>=[]
 for r in h.parents{
  let n=r.cumulative.to_u64()
  if n<=prev||r.parents.len()==0||!h211_ids_valid(r.parents,81)||(prev>0&&old==r.parents){return .None}
  if prev==0&&r.parents.contains(Vec.filled(32,254u8)){return .None}
  refs+=(n-prev)*r.parents.len();if refs>384{return .None}
  prev=n;old=r.parents.clone()
 }
 let work=h211_rev(h.work_le);let at:u64=0
 while at<work.len()&&work[at]==0{at+=1}
 let plen=182+8*total+32*refs+(work.len()-at)
 if plen>16384{return .None}
 let b:Vec<u8>=[];h211_width(mut b,h.version.to_u64(),2);h211_width(mut b,total,8)
 let last:u64=0
 for r in h.parents{
  let n=r.cumulative.to_u64()
  for _ in last..n{h211_hash_vec(mut b,r.parents)};last=n
 }
 b.push_bytes(h.hash_merkle_root);b.push_bytes(h.accepted_id_merkle_root);b.push_bytes(h.utxo_commitment)
 h211_width(mut b,h.timestamp,8);h211_width(mut b,h.bits.to_u64(),4);h211_width(mut b,h.nonce,8)
 h211_width(mut b,h.daa,8);h211_width(mut b,h.score,8)
 h211_width(mut b,work.len()-at,8);b.push_bytes(work[at..work.len()]);b.push_bytes(h.pruning)
 if b.len()!=plen{return .None}''')
S=one(S,'if level<=prev||ps.len()==0||(prev>0&&ps==prior){return .None};refs+=(level-prev)*ps.len();','if level<=prev||ps.len()==0||(prev>0&&ps==prior)||(prev==0&&ps.contains(Vec.filled(32,254u8))){return .None};refs+=(level-prev)*ps.len();')
S=one(S,' let pre=f211_header_preimage(h)?;if !kaspa.header.matches_preimage_hash(pre,id){return .None}',' let pre=f211_header_preimage(h)?;if !kaspa.header.matches_preimage_hash(pre,id)||h211_header_layout(h)!=raw{return .None}')
S=one(S,'let reds=f211_ids(raw,mut c,256)?','let reds=f211_ids(raw,mut c,64)?')
S=one(S,'if blues.len()==0||blues[0]!=selected{return .None}','if blues.len()==0||blues[0]!=selected||blues.len()+reds.len()>64{return .None}')
S=one(S,' let n=f211_uint(raw,mut c,8)?;if n>256{return .None}',''' let n=f211_uint(raw,mut c,8)?
 // Original Custom450 regular merge shape and exact bincode map width.
 // No unbounded map count or surplus bytes, with full-ID duplicate checks.
 if n>1+(blues.len()-1)*21||c.at>raw.len()||n!=(raw.len()-c.at)/34||(raw.len()-c.at)%34!=0{return .None}''')
S=one(S,' .Some(OriginalGhostFields{score,work_le:move work,selected:move selected,blues:move blues,reds:move reds,sparse_by_hash:move sizes})',''' let g=OriginalGhostFields{score,work_le:move work,selected:move selected,blues:move blues,reds:move reds,sparse_by_hash:move sizes}
 if !h211_regular_gd_shape(g){return .None};.Some(move g)''')
S=one(S,' let .Some(h)=f211_header_decode(hb)else{return .Err(.Metadata)}',''' // Same sealed exact layout size is known before any caller decoding.
 // A legal sparse iteration permutation cannot alter fixed map length.
 let want_gd=88+32*(a.ghost.blues.len()+a.ghost.reds.len())+34*a.ghost.sparse_by_hash.len()
 if hb.len()!=a.predicted_header_layout_length||gb.len()!=want_gd||a.normalized_ghost_length!=want_gd+8{return .Err(.Binding)}
 let .Some(h)=f211_header_decode(hb)else{return .Err(.Metadata)}''')
S=one(S,' if h.hash!=a.candidate||sha(pre)!=a.preimage_sha||h.block_level!=a.header.block_level||',''' if h.hash!=a.candidate||sha(pre)!=a.preimage_sha||h.block_level!=a.header.block_level||
    h.score!=g.score||h.work_le!=g.work_le||h.parents.len()==0||!h.parents[0].parents.contains(g.selected)||
    h211_header_layout(h)!=hb||''')
out={'full_header_gd_preview.blood':P,'strict_full_records.blood':S}
if a.out:
 a.out.mkdir(mode=0o700);assert a.out.is_dir()
 for n,v in out.items():(a.out/n).write_text(v)
print(json.dumps({n:h(v)for n,v in out.items()},sort_keys=True,indent=2))
