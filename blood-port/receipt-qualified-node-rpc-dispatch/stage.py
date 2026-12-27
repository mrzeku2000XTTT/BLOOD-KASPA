"""Integrate exact current genesis parity and archive serialization into
one local scoped dispatcher. Source and authority remain separately pinned."""
import argparse,hashlib,pathlib as P,runpy,shutil,json,re
H=P.Path(__file__).resolve().parent
MAP={
 'grpc-record':('grpc-record','package record'),
 'peer-handshake':('peer-message-stream/deps/peer-handshake','package exchange policy wire'),
 'keepalive':('peer-message-stream/deps/p2p-codec','package keepalive'),
 'stream':('peer-message-stream/stream','package envelope stream'),
 'ibd':('peer-ibd-session/session','package session'),
 'checkpoint':('peer-sync-checkpoint/session','package session'),
 'current-ghostdag':('core-workspace/ghostdag','package coloring'),
 'block-validation':('block-validation','package isolation'),
 'header-context':('contextual-header-validation','package context'),
 'reachability':('reachability','package reachability'),
 'order':('selected-parent-order','package order'),
 'daa':('daa-consensus-check','package check daa candidate'),
 'header-pipeline':('header-consensus-pipeline','package pipeline'),
 'admission':('block-admission-pipeline','package admission'),
 'queue':('block-admission-queue','package queue'),
 'delivery':('peer-block-delivery-driver/driver','package driver'),
 'rpc-lab':('node-grpc-readonly-loopback/app','package protocol'),
 'rpc-parity':('node-rpc-genesis-parity/app','package parity parity_tests vectors entry')
}
ALIASES={
 'kaspa_header_parser':'kaspa_archive_pruning_finality_authority',
 'kaspa_block_work':'kaspa_archive_pruning_finality_authority',
 'kaspa_coinbase_reward':'kaspa_coinbase_context_validation',
 'kaspa_pow':'kaspa_public_pow_validation',
 'kaspa_txcodec':'blood_kaspa_tx_hash_lab'
}
# These original current dependency source files are identical to the
# already staged admitted archive owner. No second implementation needed.
IDENTICAL={
 'core-workspace/header/header.blood':'authority/header.blood',
 'core-workspace/header/hash.blood':'authority/hash.blood',
 'core-workspace/header/parse.blood':'authority/parse.blood',
 'block-work/work.blood':'authority/work.blood',
 'core-workspace/pow/pow.blood':'pow/pow.blood',
 'core-workspace/pow/target.blood':'pow/target.blood',
 'daa-consensus-check/target.blood':'pow/target.blood',
 'core-workspace/body/parse.blood':'body/parse.blood',
 'transaction-validation/validation.blood':'isolation/validation.blood',
 'block-body-validation/body_isolation.blood':'blockbody/body_isolation.blood',
 'coinbase-reward/coinbase.blood':'coinbase/coinbase.blood',
 'coinbase-reward/genesis.blood':'coinbase/genesis.blood',
 'coinbase-reward/params.blood':'coinbase/params.blood',
 'coinbase-reward/subsidies.blood':'coinbase/subsidies.blood',
 'genesis-bootstrap/bootstrap.blood':'bootstrap/bootstrap.blood',
 'peer-ibd-session/deps/block-transport/body/wire.blood':'wirebody/wire.blood',
 'peer-ibd-session/deps/block-transport/deps/peer-header/transport/wire.blood':'wireheader/wire.blood',
 'peer-message-stream/deps/grpc-record/record.blood':'grpc-record/record.blood',
}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pinned(root,ledger):
 for line in (H/ledger).read_text().splitlines():
  pin,name=line.split('  ');assert sha(root/name)==pin,name
def files():
 return sorted(set([f'{loc}/{n}.blood' for loc,names in MAP.values() for n in names.split()]+list(IDENTICAL)+['node-rpc-genesis-parity/FIXTURES.json','node-rpc-genesis-parity/SOURCE-SHA256.txt']))
def stage(root,accepted,join,partition,prior,crash,query,rpc,d,cli=True):
 pinned(root,'CURRENT-SOURCE-SHA256.txt');pinned(rpc,'RPC-PRIOR-SHA256.txt')
 runpy.run_path(str(rpc/'stage.py'),run_name='prior_rpc')['stage'](root,accepted,join,partition,prior,crash,query,d,False)
 members=[]
 for dest,(loc,names) in MAP.items():
  out=d/dest;out.mkdir();members.append(dest)
  for n in names.split():
   # Old network service entry is excluded. Only its exact lab initializer
   # is extracted for this private native current-source test.
   if dest=='rpc-parity' and n=='entry':continue
   shutil.copyfile(root/loc/(n+'.blood'),out/(n+'.blood'))
 for src,dst in IDENTICAL.items():assert (root/src).read_bytes()==(d/dst).read_bytes(),(src,dst)
 # Explicit manifest/capability adaptations only; all production algorithm
 # source bytes in the preceding copied packages remain unchanged.
 for dest in MAP:
  p=d/dest/'package.blood';s=p.read_text()
  for a,b in ALIASES.items():s=s.replace('"'+a+'"','"'+b+'"')
  s=re.sub(r', source: \.Path \{ path: "[^"]+" \}', '',s)
  if dest in ('queue','admission','header-context'):
   if 'test_deps:' in s:s=s.split('test_deps:',1)[0]+'}\n'
  if dest=='header-pipeline':s=s.replace('Dep {name:"kaspa_archive_pruning_finality_authority"}, Dep {name:"kaspa_tn10_daa_consensus_check"}','Dep {name:"kaspa_tn10_daa_consensus_check"}')
  if dest=='reachability':s=s.replace('  toolchain: "0.0.22"\n','')
  if dest=='checkpoint':s=s.replace(' caps: [.Fs]',' caps: []').replace(' test_caps: [.Fs,.Env]\n','')
  if dest=='daa':s=s.replace('    caps: []','    caps: []\n    deps: [Dep {name:"kaspa_public_pow_validation"}]',1)
  if dest=='rpc-lab':s='''Package{name:"kaspa_node_grpc_readonly_loopback",src:".",caps:[],deps:[
 Dep{name:"kaspa_peer_block_delivery_driver"},Dep{name:"kaspa_peer_sync_checkpoint"},
 Dep{name:"kaspa_peer_message_stream"},Dep{name:"kaspa_peer_block_body_transport"},
 Dep{name:"kaspa_block_admission_queue"},Dep{name:"kaspa_genesis_bootstrap"},
 Dep{name:"kaspa_archive_pruning_finality_authority"},Dep{name:"blood_kaspa_tx_hash_lab"}]}
'''
  if dest=='rpc-parity':s='''Package{name:"kaspa_node_rpc_genesis_parity",src:".",caps:'''+('[.Fs,.Env,.Stdio]' if cli else '[.Fs]')+''',test_caps:[.Fs],deps:[
 Dep{name:"kaspa_node_grpc_readonly_loopback"},Dep{name:"kaspa_peer_sync_checkpoint"},
 Dep{name:"kaspa_peer_message_stream"},Dep{name:"kaspa_peer_block_body_transport"},
 Dep{name:"kaspa_genesis_bootstrap"},Dep{name:"kaspa_public_pow_validation"},
 Dep{name:"kaspa_coinbase_context_validation"},Dep{name:"kaspa_grpc_record"},
 Dep{name:"kaspa_archive_persistent_chain_index",caps:[.Fs]}]}
'''
  p.write_text(s)
 # Preserve the current operation/Reply source exactly; add scoped dispatch
 # within its existing owner. Original original vector functions are pure.
 entry=(root/'node-rpc-genesis-parity/app/entry.blood').read_text()
 (d/'rpc-parity/lab_fixture.blood').write_text('namespace kaspa.rpc_parity\n'+entry[entry.index('priv fn lab('):entry.index('struct Handler')])
 shutil.copyfile(H/'scoped_dispatch.blood',d/'rpc-parity/scoped_dispatch.blood')
 shutil.copyfile(H/'scoped_tests.blood',d/'rpc-parity/scoped_tests.blood')
 if cli:
  (d/'index/local_fixture_read.blood').write_text((H/'fixture_read.blood.entry').read_text())
  (d/'rpc-parity/local_dispatch.blood').write_text((H/'local_dispatch.blood.entry').read_text())
  # Prior generated test-only sources must not enter native build, old
  # owner vectors.blood remain intentionally used by exact lab initializer.
  for pkg,names in {'budget':['legacy','vectors'],'exec':['legacy','vectors'],'guard':['vectors'],'headerbound':['join_vectors','vectors'],'lane':['legacy','vectors']}.items():
   for n in names:
    p=d/pkg/(n+'.blood');p.rename(p.with_name(n+'_tests.blood'))
 w=d/'workspace.blood';s=w.read_text();assert s.count('members:[')==1;w.write_text(s.replace('members:[','members:['+','.join(json.dumps(x)for x in members)+',',1))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('dest',type=P.Path,nargs='?')
 for n in ('blood-port','accepted','join','partition','prior','crash','query','rpc'):p.add_argument('--'+n,type=P.Path,required=n=='blood-port')
 p.add_argument('--owner-only',action='store_true');p.add_argument('--write-pins',action='store_true');a=p.parse_args()
 if a.write_pins:
  (H/'CURRENT-SOURCE-SHA256.txt').write_text(''.join(sha(a.blood_port/f)+'  '+f+'\n' for f in files()))
 else:stage(*(getattr(a,n).resolve() for n in ('blood_port','accepted','join','partition','prior','crash','query','rpc','dest')),not a.owner_only)
