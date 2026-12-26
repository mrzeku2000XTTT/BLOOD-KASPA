#!/usr/bin/env python3
"""Unified pure native receiver+archival durability, no network implementation
or raw response fixture copied. Reuse exact prior component projections."""
from base_stage import *
def stage(root):
 base(root)
 N=P/'archive-pruning-bundle-loopback';D=P/'archive-pruning-bundle-durable'
 # Pure native proof/UTXO observer from tested network overlay.
 copy(root,'peer-handshake','handshake',['package.blood','wire.blood','exchange.blood','policy.blood'])
 copy(root,'p2p-codec','keepalive',['package.blood','keepalive.blood'])
 copy(root,'pruning-utxo-import','utxo-chunk',['chunk.blood'])
 (root/'utxo-chunk/package.blood').write_text('Package{name:"kaspa_pruning_utxo_import",src:".",caps:[],deps:[Dep{name:"kaspa_utxo_state"}]}\n')
 W=P/'peer-pruning-wire-sync/core/wire.blood';wire=exact(W,'59bab72c94077cc5b4f715946320df5571f41d40a03f0adff70fa8695a06eecc').read_text()
 start='// Snapshot stream of actual protobuf UTXO rows.';end='pub fn utxo_import_allowed(r:UtxoReview)->bool{false}'
 assert wire.count(start)==wire.count(end)==1
 current=wire[:wire.index(start)]+wire[wire.index(start):wire.index(end)+len(end)]+'\n'
 dep='deps:[Dep{name:"kaspa_peer_header_transport"},Dep{name:"kaspa_peer_message_stream"},Dep{name:"kaspa_pruning_utxo_import"},Dep{name:"kaspa_utxo_key_codec"},Dep{name:"kaspa_utxo_state"},Dep{name:"kaspa_utxo_commitment"}]'
 for n,ns,src in [('current-observer','kaspa_peer_pruning_wire_sync',current),('archive-observer','kaspa_archive_proof_wire_observers',current.replace('namespace kaspa.pruningwire','namespace kaspa.archive_pruningwire').replace('LEVELS:u64=251','LEVELS:u64=255'))]:
  dst=root/n;dst.mkdir();(dst/'package.blood').write_text(f'Package{{name:"{ns}",src:".",caps:[],{dep}}}\n');(dst/'wire.blood').write_text(src)
 # Match exact prior network-generated archive-only proof projection.
 mls=exact(P/'current-mls-state-gate/mls_gate.blood','357cdf0230866d55455cf658cbfb818ff359d6b2f763c24072676b12845b2fc3').read_text()
 gate=next(x for x in mls.splitlines() if x.startswith('@derive(Copy,Eq) pub enum GateError'))
 row=mls[mls.index('priv fn row_by_id('):mls.index('priv fn basic_same(')]
 projection=mls[mls.index('// Archive-only bridge for previously decoded genuine original canonical'):]
 (root/'scaled/archive_projection.blood').write_text('namespace kaspa.scalable_proof\n'+gate+'\n'+row+projection)
 cc=exact(P/'archive-compact-pruning-proof-wire/compact.blood','af7842c9cb447130a39225341ed0cccabea2da441bdc53dd39ca2233f1827dfd').read_text();marker='// Existing actual point602 snapshot was verified';assert cc.count(marker)==1
 (root/'scaled/compact.blood').write_text(cc.split(marker,1)[0])
 pkg=root/'scaled/package.blood';s=pkg.read_text().strip();assert s.endswith(']}');pkg.write_text(s[:-2]+',Dep{name:"kaspa_peer_pruning_wire_sync"},Dep{name:"kaspa_archive_proof_wire_observers"}]}\n')
 copy(root,'archive-trusted-witness-loopback/common','trusted-common',['package.blood','pins.blood','wire.blood'])
 copy(root,'archive-pruning-bundle-loopback/common','bundle',['package.blood','pins.blood','bundle.blood'])
 copy(root,'archive-pruning-bundle-durable','bundle-durable',['package.blood','authority.blood','codec.blood','disk.blood'])
 # Verified exact source projection vs network agent's sealed native staging
 # ledger; compare only source files (no platform-specific compiled inputs).
 exact(N/'STAGED-SHA256.txt','133a366ef4dad67dfe6ee3ca096bd86f404f69fbe7593a92dff2f85b4bbe1349')
 exact(D/'STAGED-SHA256.txt','0d24a6643cf02f23aae9d2e899460ba4338ade6f68dab43d90257d64f1214825')
 ds={n:d for d,n in (line.split('  ')for line in (D/'STAGED-SHA256.txt').read_text().splitlines())}
 for f in ('package.blood','authority.blood','codec.blood','disk.blood'):exact(root/'bundle-durable'/f,ds['bundle-durable/'+f])
 ns={n:d for d,n in (line.split('  ')for line in (N/'STAGED-SHA256.txt').read_text().splitlines())}
 for local,remote in [('scaled/archive_projection.blood','adapter/archive_projection.blood'),('scaled/compact.blood','adapter/compact.blood'),('archive-observer/wire.blood','archive-observer/wire.blood'),('current-observer/wire.blood','current-observer/wire.blood'),('utxo-chunk/chunk.blood','utxo-chunk/chunk.blood'),('bundle/pins.blood','common/pins.blood'),('bundle/bundle.blood','common/bundle.blood'),('trusted-common/pins.blood','trusted-common/pins.blood'),('trusted-common/wire.blood','trusted-common/wire.blood')]:
  exact(root/local,ns[remote])
 g=root/'complete';g.mkdir()
 for p in (H/'app').glob('*.blood'):shutil.copyfile(p,g/p.name)
 workspace(root)
 pins=ledger(root)
 if (H/'STAGED-SHA256.txt').exists():assert pins==(H/'STAGED-SHA256.txt').read_text()
 return pins
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--stage',type=Path,required=True);p.add_argument('--record',action='store_true');a=p.parse_args();a.stage.mkdir(parents=True,exist_ok=True);s=stage(a.stage)
 if a.record:(H/'STAGED-SHA256.txt').write_text(s)
 print(f'Unified archive proof/trusted/UTXO durable stage + body/retained gate + scoped state journal: {len(s.splitlines())} sources.',flush=True)
