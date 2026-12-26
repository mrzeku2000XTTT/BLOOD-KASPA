"""Stage previous exact generic ordinary state machine with new pinned range."""
from pathlib import Path
import hashlib
H=Path(__file__).resolve().parent;P=H.parent
sha=lambda x:hashlib.sha256(x.read_bytes()).hexdigest()
def build():
 p=P/'archive-ibd-witness-loopback/common/wire.blood';assert sha(p)=='f4bbed4c24d37be1e783995d9d1875671d6ba23319d1678ce29550154d19a3bb'
 s=p.read_text()
 def sub(a,b):
  nonlocal s
  assert s.count(a)==1,a
  s=s.replace(a,b)
 sub('namespace kaspa.archive_ibd_wire','namespace kaspa.archive_p602_ordinary')
 for a,b in [('LOW:u64=206','LOW:u64=602'),('HIGH:u64=320','HIGH:u64=657'),('COUNT:u64=115','COUNT:u64=55'),('CHAIN:u64=42','CHAIN:u64=20'),('HEADER_CHUNKS:u64=5','HEADER_CHUNKS:u64=3'),('LOCATORS:u64=5','LOCATORS:u64=3'),('ROUTE:u32=77','ROUTE:u32=78')]:sub(a,b)
 sub('validate_history(a,LOW,HISTORY_SINK,[0,LOW])','validate_history(a,LOW,HISTORY_SINK,[0,206,402,LOW])')
 sub('if hh!=[0,LOW]','if hh!=[0,206,402,LOW]')
 sub('priv locators:Vec<LocatorStep>}','priv locators:Vec<LocatorStep>,priv authority:kaspa.archive_pruning.Authority,priv input:Vec<kaspa.archive_pruning.Input>}')
 sub('expected:move expected,locators:move loc})','expected:move expected,locators:move loc,authority:a.clone(),input:input.clone()})')
 sub('priv batches:u64,priv last:u64}','priv batches:u64,priv last:u64,priv raw_bodies:Vec<Vec<u8>>}')
 sub('priv bodies:u64,priv batches:u64}','priv bodies:u64,priv batches:u64,priv gate:kaspa.ibd.Session,priv clock:u64,priv raw_bodies:Vec<Vec<u8>>}')
 sub('body:0,batches:0,last:now},request','body:0,batches:0,last:now,raw_bodies:[]},request')
 sub('    s.body+=1','    let .Some(raw)=encode(m) else{return bad(mut s,.Body)};s.raw_bodies.push(raw)\n    s.body+=1')
 sub('s.batches!=2||s.chunks!=5','s.batches!=1||s.chunks!=3||s.raw_bodies.len()!=COUNT')
 sub('bodies:s.body,batches:s.batches})','bodies:s.body,batches:s.batches,gate:s.session.clone(),clock:s.last,raw_bodies:s.raw_bodies.clone()})')
 return s
