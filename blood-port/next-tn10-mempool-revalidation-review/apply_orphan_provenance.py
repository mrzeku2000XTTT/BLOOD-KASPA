"""Immutable base SHA, minimal deterministic provenance overlay. No authority granted."""
from pathlib import Path
import hashlib,sys
P=Path(sys.argv[1]);out=Path(sys.argv[2])
raw=P.read_bytes()
assert hashlib.sha256(raw).hexdigest()=='fc91a1f168f7c5799e88ddaafb22d19d4fea8cc1ec1b4cdec9d0cc304521972f',P
s=raw.decode()
def sub(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a))
 s=s.replace(a,b)
sub('priv rows:Vec<Row>,priv applied:Vec<Applied>,priv used_bytes:u64,priv last_ms:u64','priv rows:Vec<Row>,priv applied:Vec<Applied>,priv used_bytes:u64,priv last_ms:u64,priv ready_order:Vec<Vec<u8>>')
sub('priv producer:Vec<u8>,priv full:Vec<u8>,priv fills:Vec<Fill>,priv scheduled:Vec<Scheduled>,priv repeated:bool','priv producer:Vec<u8>,priv full:Vec<u8>,priv fills:Vec<Fill>,priv scheduled:Vec<Scheduled>,priv repeated:bool,\n priv local:kaspa.tn10_local_authority.LocalSummary,priv base:kaspa.txrelaycapture.Scope')
sub('pub fn reviewed_local(r:Roster)->kaspa.tn10_local_authority.LocalSummary{r.local.clone()}','''pub fn reviewed_local(r:Roster)->kaspa.tn10_local_authority.LocalSummary{r.local.clone()}
pub fn reviewed_scope(r:Roster)->kaspa.txrelaycapture.Scope{r.base.clone()}
pub fn reviewed_ready_order(r:Roster)->Vec<Vec<u8>>{r.ready_order.clone()}
pub fn event_local(r:ResultEvidence)->kaspa.tn10_local_authority.LocalSummary{r.local.clone()}
pub fn event_scope(r:ResultEvidence)->kaspa.txrelaycapture.Scope{r.base.clone()}''')
sub('rows:move rows,applied:[],used_bytes:bytes,last_ms:now','rows:move rows,applied:[],used_bytes:bytes,last_ms:now,ready_order:[]')
sub('!same_local(l,r.local)||!scope_ok(s)||!same_base(r.base,s)','!same_local(l,r.local)||!scope_ok(s)||!same_base(r.base,s)||r.base.owner!=s.owner')
sub('fills:[],scheduled:[],repeated:true','fills:[],scheduled:[],repeated:true,local:r.local.clone(),base:r.base.clone()')
sub('r.rows[i].phase=.AwaitingRevalidation\n       scheduled.push','r.rows[i].phase=.AwaitingRevalidation\n       r.ready_order.push(r.rows[i].witness.id.clone())\n       scheduled.push')
sub('fills:move fills,scheduled:move scheduled,repeated:false','fills:move fills,scheduled:move scheduled,repeated:false,local:r.local.clone(),base:r.base.clone()')
out.write_text(s)
print('orphan provenance overlay',hashlib.sha256(out.read_bytes()).hexdigest())
