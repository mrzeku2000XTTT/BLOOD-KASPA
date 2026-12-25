#!/usr/bin/env python3
"""Pin exact native acquisition relay + lifecycle; change only witness decoder."""
import hashlib
H=lambda b:hashlib.sha256(b).hexdigest()
CAP='1bb6d744bfcec3b456e5c237bec6d978d3165d72c3faf57ebc0e754302ada7b5'
LIFE='6a31788ae92372d89c79f7d4322289c099c2cd6f52a88936610fe6bb6e3a7c02'
BRIDGE='bcf60b5bbb79b9a9fd34175cd532a7e9ff0403ee662e82720873e7cdaa94ffee'
TEST='7caaaa3062166d0bf8e6c474620b31d0f66f267ba8684a06a1e1014e8b78eedb'
VECTORS='b4fac91c4dd0177b70f9e95ff7440b6a653ce0fe5393df4b403ab6bba853fbfa'
def make(capture:bytes,lifecycle:bytes,wire_bridge:bytes):
 assert H(capture)==CAP and H(lifecycle)==LIFE and H(wire_bridge)==BRIDGE
 c=capture.decode().replace('namespace kaspa.txrelaycapture','namespace kaspa.tn10_v1_txrelaycapture',1)
 c=c.replace('kaspa.peerblockbody.TxWitness','kaspa.tn10_covenant_wire.TxWitness')
 old='''  let .Some(t)=kaspa.peerblockbody.decode_transaction(m.payload) else{poison(mut c,.Malformed);return .Err(.Malformed)}
  if t.id!=expected{poison(mut c,.Identity);return .Err(.Identity)}
  Response{id:t.id.clone(),kind:.Transaction,transaction:.Some(move t)}'''
 new='''  let .Some(t)=kaspa.tn10_covenant_wire.decode_transaction(m.payload) else{poison(mut c,.Malformed);return .Err(.Malformed)}
  let report=kaspa.tn10_covenant_wire.report(t)
  // The wire request commits only to the transaction ID; v1 excludes
  // witness/compute/storage commitments. Preserve the exact observed full
  // hash in the opaque wire witness, never invent stronger peer authority.
  if report.live_admission||report.id!=expected{poison(mut c,.Identity);return .Err(.Identity)}
  Response{id:report.id.clone(),kind:.Transaction,transaction:.Some(move t)}'''
 assert c.count(old)==1;c=c.replace(old,new,1)
 l=lifecycle.decode().replace('namespace kaspa.txrequestlife','namespace kaspa.tn10_v1_txrequestlife',1).replace('kaspa.txrelaycapture.','kaspa.tn10_v1_txrelaycapture.')
 # Use the exact previously tested core wire report/normalize API, without
 # loading the unrelated content-only body/script acceptance bridge.
 # Relay is structural; nothing is promoted to consensus/mempool authority.
 b=wire_bridge.decode()
 split='@derive(Copy,Eq)\npub enum ReviewError'
 assert b.count(split)==1
 b=b[:b.index(split)]
 return c,l,b
def regress(tests:bytes,vectors:bytes):
 assert H(tests)==TEST and H(vectors)==VECTORS
 t=tests.decode().replace('namespace kaspa.txrequestlife','namespace kaspa.tn10_v1_txrequestlife',1).replace('kaspa.txrelaycapture.','kaspa.tn10_v1_txrelaycapture.')
 old='let .Some(t)=e[0].transaction else{assert false;return}\n assert t.id'
 new='let .Some(w)=e[0].transaction else{assert false;return}\n let t=kaspa.tn10_covenant_wire.report(w)\n assert t.id'
 assert t.count(old)==1;t=t.replace(old,new,1)
 v=vectors.decode().replace('namespace kaspa.txrequestlife','namespace kaspa.tn10_v1_txrequestlife',1)
 return t,v
