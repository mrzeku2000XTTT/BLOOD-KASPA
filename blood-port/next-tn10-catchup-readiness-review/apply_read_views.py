"""Minimal source-only compact header and end-time accessors."""
from pathlib import Path
import hashlib,sys
b=Path(sys.argv[1]);r=Path(sys.argv[2]);sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(b)=='faeb41199126a60eec26da40e8794f1c96862b05b235d2a2b93b2838b3631f2a'
assert sha(r)=='0a52ec3bb1a1f7b0b308b3e3fe27171269a13d091562a2256b1687d85ae604cc'
s=b.read_text()
a='pub root:Vec<u8>,pub body:bool}'
z='pub root:Vec<u8>,pub body:bool,pub canonical_pin:Vec<u8>,pub timestamp:u64,pub declared_pruning:Vec<u8>}'
assert s.count(a)==1;s=s.replace(a,z)
a='root:h.header.utxo_commitment.clone(),body:r.block.is_some()})'
z='root:h.header.utxo_commitment.clone(),body:r.block.is_some(),canonical_pin:cp(std.crypto.sha256(h.canonical)),timestamp:h.header.timestamp,declared_pruning:h.header.pruning_point.clone()})'
assert s.count(a)==1;b.write_text(s.replace(a,z))
r.write_text(r.read_text()+'''
// Read-only diagnostic content, never current scope/authority.
pub fn archive_rows(a:ArchiveContext)->Vec<kaspa.blockserving.CompactRow>{a.rows.clone()}
pub fn archive_source(a:ArchiveContext)->Vec<u8>{a.pin.clone()}
pub fn decision_end_ms(d:Decision)->u64{d.end_ms}
''')
print('compact archive extension',sha(b),'renegotiation read-view extension',sha(r))
