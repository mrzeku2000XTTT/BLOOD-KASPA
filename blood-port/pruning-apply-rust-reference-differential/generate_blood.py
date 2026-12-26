#!/usr/bin/env python3
from pathlib import Path
import argparse
from run_reference import compare
H=Path(__file__).resolve().parent
def hx(v):return f'unhex(b"{v}")'
def arr(v):return '['+','.join(f'{n}u64'for n in v)+']'
def gen(stage):
 q=compare(stage);s='''namespace kaspa.scalable_proof
test "actual compact archive apply structural Rust differential p206 and p602" {
 provide {std.sys.Host}{
  let .Ok(raw)=try std.sys.Fs.read_regular_bounded_nofollow("archive-source.bin",MAX_SOURCE) else{assert false;return}
  let pin=unhex(b"27a1673fe21f4bb2a01d1c04745a28d48737b0291a0ce3f47992eadd532c70a2")
  let .Ok(s)=open_archive(raw.view_of(),pin) else{assert false;return}
  let .Ok(a206)=build_archive_descriptor(s,206,657,.None) else{assert false;return}
  let .Ok(a402)=build_archive_descriptor(s,402,855,.Some(a206.clone())) else{assert false;return}
  let .Ok(a602)=build_archive_descriptor(s,602,1052,.Some(a402.clone())) else{assert false;return}
'''
 for x in q['cases']:
  p=x['point'];f=x['frontier'];s+=f'''  let .Ok(c{p})=derive_archive_cover(raw.view_of(),pin,{p},{f}) else{{assert false;return}}
  let .Ok(v{p})=review_archive_application_structure(s,a{p},c{p}) else{{assert false;return}}
  let r{p}=archive_structure_report(v{p})
  assert r{p}.digest=={hx(x['digest'])}
  assert r{p}.actual_level0_order=={arr(x['actual_level0_order'])}
  assert r{p}.modeled_body_markers&&!r{p}.status_authenticated&&!r{p}.current_import_allowed
  assert archive_structure_adoption(v{p}) is .Err(.Scope)
'''
  for k in ['point','frontier','reach','level0','trusted','tail','chain','overrides','fallbacks','overlap','equal_work_pairs','stable_order_diff']:s+=f'  assert r{p}.{k}=={x[k]}\n'
 s+='''  // Original cutoff membership must exist in trusted+tail even when
  // the exact same genesis header appears in the compact proof.
  let .Ok(proof)=reconstruct_archive_proof(s,a206) else{assert false;return}
  let c=cover_report(c206);let meta=cover_meta(c206);let tail=c.header_only_tail.clone();let owners=c.anticone.clone()
  let missing=tail.clone();let _=missing.pop()?
  assert apply_structure_parts(s,206,657,proof,meta,missing,owners) is .Err(.MissingChain)
  let extra=tail.clone();extra.push(657)
  assert apply_structure_parts(s,206,657,proof,meta,extra,owners) is .Err(.UnexpectedTail)
  let duplicate=tail.clone();duplicate.push(tail[0])
  assert apply_structure_parts(s,206,657,proof,meta,duplicate,owners) is .Err(.UnexpectedTail)
  let no_owner:Vec<u64>=[206]
  assert apply_structure_parts(s,206,657,proof,meta,tail,no_owner) is .Err(.MissingBody)
  assert apply_structure_parts(s,206,657,proof,meta,tail,[]) is .Err(.MissingBody)
  let repeat=meta.clone();repeat.push(meta[0].clone())
  assert apply_structure_parts(s,206,657,proof,repeat,tail,owners) is .Err(.Metadata)
  // Original actual canonical future header211 and its known original
  // pre-prune sparse GHOSTDAG. It must never enter the trusted anti-future.
  let pos:u64=16
  for _ in 0..211{let sz=uint(raw.view_of(),pos+33,4) ?? 0;pos+=37+sz}
  let sz=uint(raw.view_of(),pos+33,4) ?? 0;let canonical=bytes(raw.view_of()[pos+37..pos+37+sz])
  let future=meta.clone();let future_owners=owners.clone();future_owners.push(211)
  future.push(CoverMeta{row:211,id:s.rows[211].id.clone(),canonical:canonical,ghost:kaspa.trustedwire.Ghostdag{score:s.rows[211].score,work:s.rows[211].work.clone(),selected:s.rows[206].id.clone(),blues:[s.rows[206].id.clone(),s.rows[204].id.clone(),s.rows[205].id.clone()],reds:[],sizes:[kaspa.trustedwire.Anticone{hash:s.rows[203].id.clone(),size:5},kaspa.trustedwire.Anticone{hash:s.rows[204].id.clone(),size:3},kaspa.trustedwire.Anticone{hash:s.rows[205].id.clone(),size:2},kaspa.trustedwire.Anticone{hash:s.rows[206].id.clone(),size:2}]}})
  assert apply_structure_parts(s,206,657,proof,future,tail,future_owners) is .Err(.Future)
 }
}
'''
 return s
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--rust-stage',required=True,type=Path);a.add_argument('--check',action='store_true');x=a.parse_args();v=gen(x.rust_stage);p=H/'native_tests.blood'
 if x.check:assert p.read_text()==v
 else:p.write_text(v)
 print('original apply fixture unchanged' if x.check else 'generated original apply fixture')
