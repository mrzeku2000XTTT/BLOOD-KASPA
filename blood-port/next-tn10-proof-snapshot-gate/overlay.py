#!/usr/bin/env python3
"""Install onto a disposable staged native node AFTER loopback transport.
No existing runtime or repository checkout is modified; caller owns stage.
No extra command turns a diagnostic into a request.
"""
import hashlib,json,re,shutil,sys
from pathlib import Path
H=Path(__file__).resolve().parent;P=H.parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def replace(p,a,b):
 s=p.read_text();assert s.count(a)==1,(p,a);p.write_text(s.replace(a,b))
def install(ws):
 for l in (H/'SOURCE-SHA256.txt').read_text().splitlines():
  h,n=l.split('  ');assert sha(P/n)==h,n
 # Reuse exact already compiled runtime primitives (manifest path annotations
 # may be normalized by the existing native source stage).
 aliases={'persist':'utxo-persistence','journal':'storage-journal','utxo':'utxo-state','key':'storage-codec','value':'storage-value',
  'commitment':'utxo-commitment','pruning-import':'pruning-utxo-import','wire-header':'peer-block-body-transport/deps/peer-header/transport',
  'header':'peer-block-body-transport/deps/peer-header/deps/header-parser','pruning-wire':'peer-pruning-wire-sync/core'}
 for dest,src in aliases.items():
  for path in (ws/dest).glob('*.blood'):
   if path.name=='package.blood' or not (P/src/path.name).is_file():continue
   assert sha(path)==sha(P/src/path.name),path
 # Require the exact existing sealed loopback command and terminal source.
 # Do not let an unverified stage reinterpret our post-transfer report.
 ac=ws/'native-acquire'
 f=ac/'loopback_proof_progression.blood'
 assert sha(f)==sha(P/'next-tn10-native-loopback-proof-client/loopback_progression.blood'),f
 assert sha(ac/'proof_terminal.blood')==sha(P/'next-tn10-authority-integration/terminal.blood')
 new=ws/'pruning-stage';new.mkdir()
 for n in ('staging.blood','package.blood'):shutil.copyfile(P/'next-tn10-pruning-snapshot-staging'/n,new/n)
 new=ws/'proof-snapshot';new.mkdir()
 for n in ('binding.blood','package.blood'):shutil.copyfile(H/n,new/n)
 shutil.copyfile(H/'runtime_hook.blood',ac/'proof_snapshot_content.blood')
 replace(ac/'package.blood','deps:[','deps:[Dep{name:"kaspa_tn10_proof_snapshot_gate",caps:[.Fs]},')
 replace(f,' let match_current=t.proof_point==t.declared_point',
 ''' let .Some(snap)=snapshot_content_after_loopback(aa,t,vv,p) else{return err("Proof snapshot content binding refused")}
 let match_current=t.proof_point==t.declared_point''')
 # Append only receipt fields; old transport command and all negative
 # flags retain their precise meaning. No request payload or write path.
 needle=r'\"currentProofAuthenticated\":false,'
 assert needle in f.read_text()
 fields=r'\"snapshotProofDigest\":${quote(snap.proof_digest)},\"snapshotCommitment\":${quote(snap.root)},\"snapshotHeaderCanonicalPin\":${quote(snap.canonical_header_pin)},\"snapshotScopePin\":${quote(snap.scope_pin)},\"snapshotContentSourceMatched\":${jb(snap.source_header_content_matched)},\"snapshotRequestBlocker\":\"${snapshot_blocker(snap.barrier)}\",\"snapshotRequestEligible\":false,'
 replace(f,needle,fields+needle)
 w=ws/'workspace.blood';q=re.search(r'members:\s*(\[[^\]]*\])\s*,\s*toolchain:',w.read_text());assert q
 members=json.loads(q[1]);assert not {'pruning-stage','proof-snapshot'}&set(members)
 members+=['pruning-stage','proof-snapshot'];w.write_text('Workspace { members: '+json.dumps(sorted(members))+', toolchain: "0.0.22" }\n')
if __name__=='__main__':install(Path(sys.argv[1]).resolve())
