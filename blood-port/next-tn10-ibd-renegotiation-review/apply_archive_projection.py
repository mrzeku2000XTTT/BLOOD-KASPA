"""Append a read-only compact view accessor to immutable archived source."""
from pathlib import Path
import hashlib,sys
p=Path(sys.argv[1]);o=Path(sys.argv[2]);b=p.read_bytes()
assert hashlib.sha256(b).hexdigest()=='522972bef3b3c97b17a36a32c72d5124c3d1e10061b0688325644efffa650592'
s=b.decode()+'''
// Read-only projection of the already verified sealed archive.
// No additional row creation, selected-chain authority, or state writes.
pub struct CompactRow{pub id:Vec<u8>,pub score:u64,pub parent:Option<Vec<u8>>,pub root:Vec<u8>,pub body:bool}
pub fn compact_rows(a:Archive)->Vec<CompactRow>{
 let out:Vec<CompactRow>=[]
 for r in a.rows{
  let h=r.header
  let p:Option<Vec<u8>>=.None
  if h.header.level_counts.len()!=0&&h.header.level_counts[0]==1&&h.header.parents.len()>=32{p=.Some(cp(h.header.parents[0..32]))}
  out.push(CompactRow{id:h.hash.clone(),score:h.header.blue_score,parent:move p,root:h.header.utxo_commitment.clone(),body:r.block.is_some()})
 }
 move out
}
'''
o.write_text(s);print('sealed archive projection overlay',hashlib.sha256(o.read_bytes()).hexdigest())
