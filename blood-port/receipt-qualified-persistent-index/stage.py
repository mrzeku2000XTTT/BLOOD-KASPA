"""Extend existing index owner only for one sealed qualified archive row.
Prior codec, journal and archived acceptance owners are reused."""
import argparse,hashlib,pathlib as P,re,runpy,shutil
H=P.Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def once(s,a,b):
 assert s.count(a)==1,(a,s.count(a));return s.replace(a,b)
def stage(root,accepted,join,partition,d):
 for line in (H/'PARTITION-SHA256.txt').read_text().splitlines():
  pin,name=line.split('  ');assert sha(partition/name)==pin,name
 runpy.run_path(str(partition/'stage.py'),run_name='prior_partition')['stage'](root,accepted,join,d)
 pins=dict(x.split('  ')[::-1] for x in (H/'STORAGE-SOURCE-SHA256.txt').read_text().splitlines())
 maps={
  'key':('storage-codec','package key'),'value':('storage-value','package value'),
  'persist':('utxo-persistence','package codec fs'),'revision':('storage-revision-replay','package replay'),
  'journal':('storage-journal','package journal disk'),'journalstate':('journal-state-replay','package adapter'),
  'index':('archive-persistent-chain-index','package index build active')}
 for dest,(pkg,files) in maps.items():
  out=d/dest;out.mkdir()
  for n in files.split():
   rel=f'{pkg}/{n}.blood';p=root/rel;assert sha(p)==pins[rel],rel
   shutil.copyfile(p,out/p.name)
 out=d/'index';p=out/'package.blood';s=p.read_text()
 s=once(s,'Dep {name:"kaspa_archive_ordinary_replay_extended"},','Dep {name:"kaspa_archive_ordinary_replay_extended"},Dep {name:"kaspa_archive_ordinary_replay_later"},')
 s=once(s,'kaspa_header_parser','kaspa_archive_pruning_finality_authority')
 p.write_text(s)
 # Distinct immutable catalogue/metadata scope. Exact old layout and journal
 # codec unchanged. The original owner source is never overwritten.
 p=out/'index.blood';s=p.read_text();s=once(s,'LAST:u64=221','LAST:u64=222');s=once(s,'STATES:u64=11','STATES:u64=12');s=once(s,'mask>2047','mask>4095')
 s=once(s,'cp(b"KBAIDX01");out.push(1)','cp(b"KBAIDX02");out.push(2)')
 s=once(s,'data[0..8]!=b"KBAIDX01"||data[8]!=1','data[0..8]!=b"KBAIDX02"||data[8]!=2')
 p.write_text(s)
 p=out/'active.blood';s=p.read_text();assert s.count('KBAMRK01')==2;s=s.replace('KBAMRK01','KBAMRK02');p.write_text(s)
 p=out/'build.blood';s=p.read_text()
 s=once(s,'kaspa.archive_ordinary_extended.replay(seed,source)','kaspa.archive_ordinary_later.replay(seed,source)')
 s=once(s,'kaspa.archive_ordinary_extended.proof_scope(proof)','kaspa.archive_ordinary_later.proof_scope(proof)')
 s=once(s,'    let states:Vec<Vec<kaspa.utxostate.Record>>=[]', '''    // Only the real receipt-qualified archival proof can enter this scope.
    let .Some(final)=kaspa.archive_ordinary_later.at(proof,LAST) else{return .Err(.Archive)}
    let exact=rows[LAST-1]
    if final.row!=LAST||final.id!=exact.id||final.after_root!=exact.declared_utxo_root||
       final.sequence.sequence!=exact.declared_sequence_root||final.qualified_sources!=final.sources.len()||
       final.qualified_sources==0||final.qualified_accepted!=final.accepted||final.qualified_declined!=final.declined{return .Err(.Archive)}
    let earlier=kaspa.archive_ordinary_later.earlier(proof)
    let states:Vec<Vec<kaspa.utxostate.Record>>=[]''')
 s=once(s,'        let .Some(s)=kaspa.archive_ordinary_extended.state_rows(proof,row) else{return .Err(.Archive)}','''        let state=if row<220{kaspa.archive_ordinary_extended.state_rows(earlier,row)}else{kaspa.archive_ordinary_later.state_rows(proof,row)}
        let .Some(s)=state else{return .Err(.Archive)}''')
 s=once(s,'cp(b"KBASRC01")','cp(b"KBASRC02")');p.write_text(s)
 # Original complete source prefix from exact pinned fixture, no data
 # regenerated from Blood. Only namespace and 222-row range change.
 fixture=root/'archive-ordinary-replay-later/fixtures_tests.blood'
 assert sha(fixture)=='2ccda1c1b5bb0aa77022fa390e794a462a8bad59a46ae977d2176588e3c2646d'
 lines=[]
 for l in fixture.read_text().splitlines():
  m=re.match(r'fn source(\d+)\(',l)
  if m and 1<=int(m[1])<=222:lines.append(l)
 assert len(lines)==222
 (out/'fixtures.blood').write_text('namespace kaspa.archiveindex\n'+'\n'.join(lines)+'\nfn fixture()->Vec<kaspa.archive_context.SourceBlock>{['+','.join(f'source{i}()' for i in range(1,223))+']}\n')
 for n in ('host_tests.blood','index_vectors.blood'):shutil.copyfile(H/n,out/n)
 w=d/'workspace.blood';w.write_text(once(w.read_text(),'members:[','members:['+','.join('"'+k+'"' for k in maps)+','))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('dest',type=P.Path);p.add_argument('--blood-port',type=P.Path,required=True);p.add_argument('--accepted',type=P.Path,required=True);p.add_argument('--join',type=P.Path,required=True);p.add_argument('--partition',type=P.Path,required=True);a=p.parse_args();stage(a.blood_port.resolve(),a.accepted.resolve(),a.join.resolve(),a.partition.resolve(),a.dest.resolve())
