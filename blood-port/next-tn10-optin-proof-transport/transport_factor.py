"""Preserve verified literal-loopback behavior while binding actual selected IP.

The old wrapper still uses its literal 127.0.0.1. The opt-in path supplies
the exact sealed numeric endpoint's canonical bytes to the existing
peerhandshake.gate. No changed handshake predicates, proof receiver
algorithms or protocol messages.
"""
import hashlib
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def factor(client):
 h=client/'helpers.blood';c=client/'client.blood'
 assert sha(c)=='da8d442370625435e025ac4b282e52bb9004a01aa551486d93bfc4e806026a17'
 s=h.read_text()
 n='priv fn budget_handshake(mut ch:grpc.Channel,tx:grpc.CallSender,rx:grpc.CallReceiver,p:u32,replay:bool)'
 assert s.count(n)==1
 s=s.replace(n,'priv fn budget_handshake_at(mut ch:grpc.Channel,tx:grpc.CallSender,rx:grpc.CallReceiver,p:u32,replay:bool,connection_ip:[u8])')
 n='kaspa.peerhandshake.gate(info,peer_id(p.to_u8()),[127,0,0,1],[])'
 assert s.count(n)==1;s=s.replace(n,'kaspa.peerhandshake.gate(info,peer_id(p.to_u8()),connection_ip,[])')
 h.write_text(s)
 t=c.read_text();n='priv fn proof_client_exchange(mut ch:grpc.Channel,point:[u8],max_ms:u64,cap:u64,replay:bool)'
 assert t.count(n)==1;t=t.replace(n,'priv fn proof_client_exchange_at(mut ch:grpc.Channel,point:[u8],max_ms:u64,cap:u64,replay:bool,connection_ip:[u8])')
 n='budget_handshake(mut ch,tx,rx,11,replay)'
 assert t.count(n)==1;t=t.replace(n,'budget_handshake_at(mut ch,tx,rx,11,replay,connection_ip)')
 n='pub fn retrieve_budgeted_result('
 assert t.count(n)==1;t=t.replace(n,'''priv fn proof_client_exchange(mut ch:grpc.Channel,point:[u8],max_ms:u64,cap:u64,replay:bool)->Result<kaspa.pruningwire.ProofReview,RetrievalError> needs {std.sys.Net,std.sys.Poll,std.sys.Clock}{
 proof_client_exchange_at(mut ch,point,max_ms,cap,replay,[127,0,0,1])
}
'''+n)
 c.write_text(t)
