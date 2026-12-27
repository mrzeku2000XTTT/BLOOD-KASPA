#!/usr/bin/env python3
"""Source-only exact late-stage overlay. No compile/run/state operations.

Apply after the preceding archive-live-contextual-depth exact staged
source check and independent GdReview row211/Complete overlay. This
script changes only two specified files in NEW private stage.
"""
from pathlib import Path
import hashlib,sys
H=Path(__file__).resolve().parent
sha=lambda s:hashlib.sha256(s.encode()).hexdigest()
def replace(s,a,b):
 assert s.count(a)==1,a
 return s.replace(a,b)
def depth(s):
 assert sha(s)=='dff1b3c61adb55f7f7b3f421bceffb9ca322363831cdec8f7c7debb34029c453'
 s=replace(s,'pub struct RangeDepthReview{priv report:RangeDepthReport,priv history:DepthHistory,priv order:Vec<u64>}', '''// Retain only the actual row211 read observation, no physical status.
pub struct RetainedDepthRowReport{
 pub source:Vec<u8>,pub original_context:Vec<u8>,pub header_pin:Vec<u8>,pub trusted_pin:Vec<u8>,pub range_digest:Vec<u8>,pub row_pin:Vec<u8>,
 pub row:u64,pub point:u64,pub high:u64,pub id:Vec<u8>,pub point_id:Vec<u8>,pub high_id:Vec<u8>,pub selected:Vec<u8>,pub declared_point:Vec<u8>,
 pub direct_parents:Vec<Vec<u8>>,pub known_future_parents:u64,pub selected_contains_point:bool,
 pub merge_origin:bool,pub finality_origin:bool,pub merge_root:Option<Vec<u8>>,pub finality:Option<Vec<u8>>,
 pub reference_merge_root:Vec<u8>,pub reference_finality:Vec<u8>,
 pub archive_only:bool,pub actual_valid_status:bool,pub current_allowed:bool
}
pub struct RetainedDepthRow211{priv report:RetainedDepthRowReport}
priv struct Depth211Raw{
 id:Vec<u8>,selected:Vec<u8>,declared_point:Vec<u8>,parents:Vec<Vec<u8>>,
 known:u64,selected_contains_point:bool,merge_origin:bool,finality_origin:bool,
 merge_root:Option<Vec<u8>>,finality:Option<Vec<u8>>,reference_merge_root:Vec<u8>,reference_finality:Vec<u8>
}
pub struct RangeDepthReview{priv report:RangeDepthReport,priv history:DepthHistory,priv order:Vec<u64>,priv row211:RetainedDepthRow211}''')
 s=replace(s,' let digest=bytes(b"KBRDP001");', ' let row211:Option<Depth211Raw>=.None\n let digest=bytes(b"KBRDP001");')
 needle='  le(mut digest,j);append(mut digest,r.id);le(mut digest,r.selected);digest.push(if old{1u8}else{0u8})'
 s=replace(s,needle,'''  // Preserve the exact local processing-point roots from the verified
  // loop, not DepthRow's different complete-history processing roots.
  // ORIGIN is a sentinel, represented separately (no invented hash).
  if j==211{
   if row211.is_some()||old||known!=1||!selected||r.selected!=point||mr!=n||fp!=n||
      r.declared_point!=0||r.merge_root!=81||r.finality!=6{return .Err(.Binding)}
   let ps:Vec<Vec<u8>>=[];for q in r.direct{if q>=n{return .Err(.Graph)};ps.push(h.rows[q].id.clone())}
   row211=.Some(Depth211Raw{id:r.id.clone(),selected:h.rows[r.selected].id.clone(),declared_point:h.rows[r.declared_point].id.clone(),parents:move ps,
    known,selected_contains_point:selected,merge_origin:true,finality_origin:true,merge_root:.None,finality:.None,
    reference_merge_root:h.rows[r.merge_root].id.clone(),reference_finality:h.rows[r.finality].id.clone()})
  }
'''+needle)
 needle=' .Ok(RangeDepthReview{report:RangeDepthReport{source:bytes(expected_source),original_context:h.report.digest.clone(),header_pin:header_pin,'
 s=replace(s,needle,''' let .Some(row)=row211 else{return .Err(.Binding)}
 let range_digest=sha(digest)
 // A dedicated diagnostic pin includes the unchanged original source,
 // actual captured headers/trusted bytes, completed old range digest,
 // explicit processing point and exact row-211 read result.
 let row_pin=bytes(b"KBRD2111");append(mut row_pin,expected_source);append(mut row_pin,h.report.digest);append(mut row_pin,header_pin);append(mut row_pin,trusted_pin);append(mut row_pin,range_digest)
 for q in [211u64,point,high]{le(mut row_pin,q)}
 append(mut row_pin,row.id);append(mut row_pin,h.rows[point].id);append(mut row_pin,h.rows[high].id);append(mut row_pin,row.selected);append(mut row_pin,row.declared_point)
 le(mut row_pin,row.parents.len());for q in row.parents{append(mut row_pin,q)}
 le(mut row_pin,row.known);row_pin.push(if row.selected_contains_point{1u8}else{0u8});row_pin.push(if row.merge_origin{1u8}else{0u8});row_pin.push(if row.finality_origin{1u8}else{0u8})
 append(mut row_pin,row.reference_merge_root);append(mut row_pin,row.reference_finality)
 let projected=RetainedDepthRow211{report:RetainedDepthRowReport{source:bytes(expected_source),original_context:h.report.digest.clone(),header_pin:header_pin.clone(),trusted_pin:trusted_pin.clone(),range_digest:range_digest.clone(),row_pin:sha(row_pin),
  row:211,point,high,id:row.id.clone(),point_id:h.rows[point].id.clone(),high_id:h.rows[high].id.clone(),selected:row.selected.clone(),declared_point:row.declared_point.clone(),direct_parents:row.parents.clone(),
  known_future_parents:row.known,selected_contains_point:row.selected_contains_point,merge_origin:row.merge_origin,finality_origin:row.finality_origin,merge_root:row.merge_root.clone(),finality:row.finality.clone(),
  reference_merge_root:row.reference_merge_root.clone(),reference_finality:row.reference_finality.clone(),archive_only:true,actual_valid_status:false,current_allowed:false}}
 .Ok(RangeDepthReview{report:RangeDepthReport{source:bytes(expected_source),original_context:h.report.digest.clone(),header_pin:header_pin,''')
 s=replace(s,'trusted_pin:trusted_pin,digest:sha(digest),point:point,high:high,received:derived.len(),trusted_overlap:move overlap,selected_path:move path,','trusted_pin:trusted_pin,digest:move range_digest,point:point,high:high,received:derived.len(),trusted_overlap:move overlap,selected_path:move path,')
 s=replace(s,'actual_valid_status:false,current_allowed:false},history:move h,order:move derived})','actual_valid_status:false,current_allowed:false},history:move h,order:move derived,row211:move projected})')
 s=replace(s,'pub fn range_depth_report(r:RangeDepthReview)->RangeDepthReport{r.report.clone()}','''pub fn range_depth_report(r:RangeDepthReview)->RangeDepthReport{r.report.clone()}
// No authority token: this can only be reached through the existing
// opaque same-source range review; it serves a read-only observation.
pub fn depth_row211(r:RangeDepthReview)->Result<RetainedDepthRow211,RangeDepthError>{
 let p=r.row211.report
 if r.report.source!=p.source||r.report.digest!=p.range_digest||r.report.original_context!=p.original_context||
    r.report.header_pin!=p.header_pin||r.report.trusted_pin!=p.trusted_pin||r.report.point!=p.point||r.report.high!=p.high||
    !r.report.reference_original||r.report.actual_valid_status||r.report.current_allowed||p.row!=211||!p.archive_only||p.actual_valid_status||p.current_allowed{return .Err(.Binding)}
 .Ok(r.row211.clone())
}
pub fn depth_row211_report(r:RetainedDepthRow211)->RetainedDepthRowReport{r.report.clone()}''')
 return s
def coordinator(s):
 assert sha(s)=='826e5f25bca9950a767d595e77689e46866264b882189ac60f22a61afba71b34'
 s=replace(s,'priv fn depth_live_join(c:Complete,whole:Whole,v:kaspa.archive_bundle_durable.View,r:kaspa.archive_complete_ibd.Review,source:[u8])->Result<str,Error>{','priv fn depth_live_checked(c:Complete,whole:Whole,v:kaspa.archive_bundle_durable.View,r:kaspa.archive_complete_ibd.Review,source:[u8])->Result<kaspa.scalable_proof.RangeDepthReview,Error>{')
 s=replace(s,' let id=cp(b"KBLDEP01");id.push_bytes(z.identity);id.push_bytes(w.transcript_pin);id.push_bytes(d.digest)', ''' .Ok(move k)
}
// The old same-running writer path still calls this wrapper. Original
// return JSON and identity calculation remain exact.
priv fn depth_live_join(c:Complete,whole:Whole,v:kaspa.archive_bundle_durable.View,r:kaspa.archive_complete_ibd.Review,source:[u8])->Result<str,Error>{
 let z=report(c);let w=kaspa.archive_complete_ibd.report(r)
 let k=depth_live_checked(c,whole,v,r,source)?;let d=kaspa.scalable_proof.range_depth_report(k)
 let id=cp(b"KBLDEP01");id.push_bytes(z.identity);id.push_bytes(w.transcript_pin);id.push_bytes(d.digest)''')
 return s+(H/'join.part').read_text()
def main():
 assert len(sys.argv)==2,'overlay.py NEW_PRIVATE_STAGED_ROOT'
 S=Path(sys.argv[1]).resolve()
 assert S.is_dir()
 targets=[(S/'scaled/depth_range.blood',depth),(S/'complete/depth_live_gate.blood',coordinator)]
 out=[]
 # Validate both old source hashes before changing either target.
 for p,f in targets:
  assert p.is_file()and not p.is_symlink()
  content=f(p.read_text());out.append((p,content))
 for p,content in out:p.write_text(content)
 print('source-only two-file row211 depth/readonly join overlay',[(str(p.relative_to(S)),sha(x))for p,x in out])
if __name__=='__main__':main()
