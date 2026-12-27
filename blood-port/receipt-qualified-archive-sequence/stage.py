"""Source-only overlay on the original archive runtime and prior bound join."""
import argparse,hashlib,pathlib as P,runpy,shutil,re
H=P.Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def once(s,a,b):
 assert s.count(a)==1,(a,s.count(a))
 return s.replace(a,b)
def stage(root,join,d,prefix=224):
 # Package join owner has its own pinned staged manifests. Check its exact
 # source package before reuse; no duplicate transaction/header/hash modules.
 expected=dict(x.split('  ')[::-1] for x in (H/'JOIN-SHA256.txt').read_text().splitlines())
 for name,pin in expected.items():assert sha(join/name)==pin,name
 runpy.run_path(str(join/'stage.py'),run_name='prior_join')['stage'](root,d)
 # Verify exact same original source and normalize only manifest package-name
 # aliases: the prior typed parser and archive runtime share namespaces.
 for a,b,files in [('core-workspace/header','archive-pruning-finality-authority','header hash parse'),('core-workspace/txcodec','transaction-codec','tx blake2 blake3'),
   ('core-workspace/header','pow-validation','header'),('block-work','archive-pruning-finality-authority','work'),('coinbase-context-validation','coinbase-reward','coinbase params genesis subsidies')]:
  for f in files.split():assert (root/a/(f+'.blood')).read_bytes()==(root/b/(f+'.blood')).read_bytes(),(a,b,f)
 maps={
  'body':('core-workspace/body','package parse'),
  'blockbody':('block-body-validation','package body_isolation'),
  'utxo':('utxo-state','package state'),
  'commitment':('utxo-commitment','package commitment'),
  'wirebody':('peer-block-body-transport/body','package wire'),
  'wireheader':('peer-block-body-transport/deps/peer-header/transport','package wire'),
  'coinbase':('coinbase-context-validation','package coinbase context genesis params subsidies'),
  'bootstrap':('genesis-bootstrap','package bootstrap'),
  
  'pow':('pow-validation','package pow target'),
  'ghostdag':('ghostdag-bounded-archive','package coloring'),
  'archive':('genesis-coinbase-archive-extended','package archive_ids replay'),
  'history':('historical-transaction-acceptance','package archive_roster history'),
  'boundary':('archive-ordinary-boundary','package orchestrator'),
  'windows':('archive-context-windows','package archive archive_ids windows'),
  'extended':('historical-transaction-replay-extended','package archive_roster extended'),
  'replay':('archive-ordinary-replay-extended','package replay'),
  'later':('historical-transaction-replay-later','package archive_roster later'),
  'integrated':('archive-ordinary-replay-later','package replay')}
 # The prior join stage already owns "work" in the archive authority package:
 # assert duplicate namespace exposure is not introduced by the staged source.
 source_pins=dict(x.split('  ')[::-1] for x in (H/'ARCHIVE-SOURCE-SHA256.txt').read_text().splitlines())
 for folder,(sub,files) in maps.items():
  out=d/folder;out.mkdir()
  for name in files.split():
   rel=f'{sub}/{name}.blood';p=root/rel
   assert sha(p)==source_pins[rel],rel
   shutil.copyfile(p,out/p.name)
  pkg=out/'package.blood';s=pkg.read_text()
  s=re.sub(r', source: \.Path \{ path: "[^"]+" \}','',s)
  s=s.replace('kaspa_header_parser','kaspa_archive_pruning_finality_authority').replace('kaspa_txcodec','blood_kaspa_tx_hash_lab').replace('kaspa_block_work','kaspa_archive_pruning_finality_authority')
  if s.count('name:"kaspa_archive_pruning_finality_authority"')>1:
   s=re.sub(r',\s*Dep\s*\{\s*name:\s*"kaspa_archive_pruning_finality_authority"\s*\}(?=[,\s\]])','',s,count=1)
  if folder=='bootstrap':s=s.replace('kaspa_coinbase_reward','kaspa_coinbase_context_validation')
  if folder=='pow':
   s=once(s,'caps: []','caps: []\n    deps:[Dep{name:"kaspa_archive_pruning_finality_authority"}]')
  if folder=='integrated':
   s=once(s,'deps:[','deps:[Dep{name:"kaspa_header_bound_lane_context"},')
  pkg.write_text(s)
 out=d/'integrated'
 raw=out/'replay.blood';s=raw.read_text()
 s=once(s,'sequence:kaspa.active_sequence.Receipt\n}', 'sequence:kaspa.active_sequence.Receipt,\n qualified_sources:u64,qualified_accepted:u64,qualified_declined:u64\n}')
 s=once(s,'''  let .Some(sources)=checked_sources(c,ctx,p) else{return .Err(.Source(row))}
  let .Some(t)=checked_branch(engine,branches,c,sources) else{return .Err(.Sequence(row))}
  let .Some((fees,values))=reward(c,p) else{return .Err(.Reward(row))}
  let .Ok(branch)=kaspa.active_sequence.require_commit(t,c.declared_sequence_root) else{return .Err(.Sequence(row))}''',
 '''  let .Some(joined)=qualified_sequence(engine,branches,c,ctx,p,source) else{return .Err(.Sequence(row))}
  let .Some((fees,values))=reward(c,p) else{return .Err(.Reward(row))}
  let branch=joined.branch.clone()''')
 s=once(s,'own:own.len(),fees:move fees,rewards:move values,sequence:kaspa.active_sequence.receipt(t)}',
   'own:own.len(),fees:move fees,rewards:move values,sequence:joined.receipt.clone(),\n   qualified_sources:joined.sources,qualified_accepted:joined.accepted_ordinary,qualified_declined:joined.declined_ordinary}')
 raw.write_text(s)
 shutil.copyfile(H/'accepted_join.blood',out/'accepted_join.blood')
 # Original pinned Fixture functions, truncated by row range to keep the
 # independent build smaller; original check_frame comparisons retained.
 fixture=root/'archive-ordinary-replay-later/fixtures_tests.blood'
 assert sha(fixture)==source_pins[str(fixture.relative_to(root))]
 lines=fixture.read_text().splitlines()
 kept=[]
 for line in lines:
  m=re.match(r'fn source(\d+)\(',line)
  if m and int(m[1])>prefix:continue
  if line.startswith('fn fixture()'):
   line='fn fixture()->Vec<kaspa.archive_context.SourceBlock>{['+','.join(f'source{i}()' for i in range(1,prefix+1))+']}'
  kept.append(line)
 (out/'fixtures.blood').write_text('\n'.join(kept)+'\n')
 shutil.copyfile(H/'accepted_tests.blood',out/'accepted_tests.blood')
 (out/'test_limit.blood').write_text('namespace kaspa.archive_ordinary_later\npriv const JOIN_PREFIX:u64='+str(prefix)+'\n')
 w=d/'workspace.blood';s=w.read_text()
 w.write_text(once(s,'members:[','members:['+','.join('"'+x+'"' for x in maps)+','))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('dest',type=P.Path);p.add_argument('--blood-port',required=True,type=P.Path);p.add_argument('--join-package',required=True,type=P.Path);p.add_argument('--prefix',default=224,type=int);a=p.parse_args()
 assert 223<=a.prefix<=320;stage(a.blood_port.resolve(),a.join_package.resolve(),a.dest.resolve(),a.prefix)
