#!/usr/bin/env python3
"""Keep the exact previous body validator logic, replace only its legacy codec."""
import hashlib
BASE='2fd647279aa5bd6a57407e3cc6036756b1b38d9885123fc9f10d2b80f18b22fc'
def apply(raw):
 assert hashlib.sha256(raw).hexdigest()==BASE
 s=raw.decode().replace('namespace kaspa.block_body_validation','namespace kaspa.tn10_covenant_body',1)
 start=s.index('fn as_validation(');end=s.index('fn coinbase(',start)
 s=s[:start]+s[end:]
 old='''        let .Some(parsed)=kaspa.body.parse_full(raw) else { return .MalformedOrUnsupported }
        let .Some(roundtrip)=kaspa.txlab.preimage(parsed,0) else { return .MalformedOrUnsupported }
        if roundtrip!=raw { return .MalformedOrUnsupported }
        if parsed.inputs.len()>4096-total_inputs { return .MalformedOrUnsupported }
        total_inputs+=parsed.inputs.len()
        let .Some(digest)=kaspa.txhash.full_hash(parsed) else { return .MalformedOrUnsupported }
        for b in digest { leaves.push(b) }
        let id_opt=if parsed.version==0 { kaspa.txhash.txid_v0(parsed) } else { kaspa.txhash3.txid_v1(parsed) }
        let .Some(raw_id)=id_opt else { return .MalformedOrUnsupported }
        let .Some(id)=bytes32(raw_id) else { return .MalformedOrUnsupported }
        let .Some(tx)=as_validation(parsed) else { return .MalformedOrUnsupported }'''
 new='''        let .Some(parsed)=kaspa.tn10_covenant_codec.decode(raw) else { return .MalformedOrUnsupported }
        let tx=kaspa.tn10_covenant_codec.transaction(parsed)
        if tx.inputs.len()>4096-total_inputs { return .MalformedOrUnsupported }
        total_inputs+=tx.inputs.len()
        let digest=kaspa.tn10_covenant_codec.full_hash(parsed)
        for b in digest { leaves.push(b) }
        let .Some(id)=bytes32(kaspa.tn10_covenant_codec.id(parsed)) else { return .MalformedOrUnsupported }'''
 assert s.count(old)==1
 return s.replace(old,new,1)
