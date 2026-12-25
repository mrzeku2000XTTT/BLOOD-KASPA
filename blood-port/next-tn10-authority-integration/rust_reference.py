"""Compile the two exact upstream terminal refusals, with minimal async adapters."""
from pathlib import Path
import hashlib,subprocess,sys
src,work,rustc=map(Path,sys.argv[1:])
f=src/'protocol/flows/src/ibd/flow.rs';b=f.read_bytes();assert hashlib.sha256(b).hexdigest()=='c04e5ea78cb883f2b0b17ed9edf21a412efca6d161dfade41b7023001d0e7fc7'
s=b.decode()
start=s.index('        if proof_pruning_point == self.ctx.config.genesis.hash {')
end=s.index('        drop(consensus);',start)
guards=s[start:end]
assert 'validate_pruning_proof(&proof, &proof_metadata)' in s[:start]
assert 'RequestPruningPointAndItsAnticoneMessage {}' in s[end:]
guards=guards.replace('self.ctx.config.genesis.hash','genesis').replace('consensus.async_pruning_point().await','local')
text='#[derive(Debug,PartialEq)] enum ProtocolError { Other(&\'static str) }\nfn terminal(proof_pruning_point:u8,genesis:u8,local:u8)->Result<(),ProtocolError>{\n'+guards+'\nOk(())}\nfn main(){let g=1;assert!(terminal(g,g,g).is_err());assert!(terminal(2,g,2).is_err());assert!(terminal(3,g,2).is_ok());println!("3 exact upstream terminal guard cases; this is necessary, not consensus proof validation.");}\n'
rs=work/'terminal_oracle.rs';rs.write_text(text)
exe=work/'terminal_oracle';subprocess.run([str(rustc),str(rs),'-o',str(exe)],check=True);subprocess.run([str(exe)],check=True)
p=src/'protocol/p2p/proto/messages.proto';assert hashlib.sha256(p.read_bytes()).hexdigest()=='d75d4b0f4b3eb62412cca70aad33226e6d75a3cc5bb501bd3eca303a12a34eb3'
for fact in ('requestPruningPointAndItsAnticone = 40','requestPruningPointUTXOSet = 44','requestPruningPointProof = 48','requestPruningPointSmtState = 59','pruningPointProofChunk = 64','pruningPointProofChunksEnd = 65'):assert fact in p.read_text()
print('verified exact pinned v2.3.0 terminal guard and wire field identities')
