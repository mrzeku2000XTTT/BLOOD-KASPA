#!/usr/bin/env python3
"""Re-run the pinned actual independent curl/protoc ingress RPC harness with verbose oracle."""
from pathlib import Path
import hashlib
H=Path(__file__).resolve().parent;P=H.parent
prior=P/'archive-relay-mempool-rpc/verify_live.py'
assert hashlib.sha256(prior.read_bytes()).hexdigest()=="e59364abe46d04cca2fed573712a3f089f8ad3fb82be0a5588860034ea73d365"
s=prior.read_text()
a="if archive:assert b'historical_only: true'in text and b'current_membership:'not in text and b'verbose_omitted: true'in text"
b="""if archive:
   assert b'historical_only: true'in text and b'current_membership:'not in text and b'verbose_omitted:'not in text and b'converter_verbose_verified: true'in text and b'network_profile: "devnet"'in text
   if b'transaction {'in text:assert b'transactionId:'in text and b'computeMass:'in text and b'blockHash: "'+b'0'*64+b'"'in text and b'kaspadev:'in text and b'utxoEntry:'not in text
"""
assert s.count(a)==1
s=s.replace(a,b.rstrip())
# Wait for the actual server connection-closed marker before starting
# the next distinct curl client. This avoids racing a prior gRPC error
# trailer/connection close while the reader still owns its socket.
old="check();events.append(query(port,case,qdir,qe,proto,schema,c.pid));assert files(cdir)==baseline and files(sdir)==producer"
new=old+"\n    rprefix+=read_until(c, f'ARCHIVE MEMPOOL RPC CONNECTION {len(events)} CLOSED PID {c.pid}\\n'.encode(),45)"
assert s.count(old)==1
s=s.replace(old,new)
exec(compile(s,str(prior),'exec'),{'__name__':'__main__','__file__':str(H/'verify_live.py')})
