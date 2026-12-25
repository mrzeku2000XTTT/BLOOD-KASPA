"""Independent exact original source context/replay oracle, 603 rows incl genesis.
Reuse audited independent Python arithmetic/real-signature oracle; no Blood output as expected values.
"""
from pathlib import Path
import hashlib,json,runpy,sys,re
HERE=Path(__file__).resolve().parent;PORT=HERE.parent;ROOT=PORT.parent
# Source reuse is exact except the stated namespace and resource-bound changes.
copy_specs=[('historical-indexed-state-replay/index.blood','indexed.blood', [('kaspa.historical_indexed','kaspa.continuous_transactions')]),
 ('historical-indexed-state-replay/replay.blood','transactions.blood',[('kaspa.historical_indexed','kaspa.continuous_transactions')]),
 ('ghostdag-bounded-archive/coloring.blood','coloring.blood',[('kaspa.ghostdag_archive','kaspa.continuous_ghostdag'),('MAX_VERTICES:u64=512','MAX_VERTICES:u64=603')]),
 ('archive-context-windows/windows.blood','windows.blood',[('kaspa.archive_windows','kaspa.continuous_windows'),('kaspa.ghostdag_archive','kaspa.continuous_ghostdag'),('m.len()>512','m.len()>603')]),
 ('archive-context-windows/archive.blood','context.blood',[('kaspa.archive_context','kaspa.continuous_context'),('kaspa.archive_windows','kaspa.continuous_windows'),('source.len()>320','source.len()>602')])]
for prior,name,changes in copy_specs:
 text=(PORT/prior).read_text()
 for a,b in changes:text=text.replace(a,b)
 assert (HERE/name).read_text()==text,(name,'unexpected source change')
p=PORT/'archive-context-windows/generate.py';s=p.read_text();start=s.split('stats=dict')[0];assert start.count('range(321)')==1
# Execute only pure original independent context-generation prefix, with
# explicitly extended original fixed source count. No source writes.
g={'__file__':str(p)};exec(compile(start.replace('range(321)','range(603)'),str(p),'exec'),g)
C=g['C'];W=g['W'];B=g['data'];H=g['H'];ids=g['ids'];source=g['source'];assert len(C)==602
q=runpy.run_path(str(PORT/'historical-transaction-replay-later/generate_vectors.py'),run_name='independent_continuous_oracle')
# Reuse genuinely independent full signature and complete root replay.
steps,states,order,stats=q['replay']('Custom450',B,602,321,{316,402,602},None)
assert set(steps)==set(range(321,603)) and stats['declined_source_evaluations']==0
arr=lambda a:'['+','.join(map(str,a))+']';le=lambda i:i.to_bytes(8,'little');sha=lambda b:hashlib.sha256(b).digest();rv=lambda v:le(len(v))+b''.join(le(i) for i in v)
assert len(states[402])==steps[402]['row_count'] and len(states[602])==steps[602]['row_count']
# Exact pinned roster only: actual one seed316 and every known source
# potentially included in child321..602. No caller-defined arbitrary child.
roster=['namespace kaspa.continuous_transactions','priv fn expected_hash(c:Corpus,row:u64)->Option<[u8;32]>{',' if c!=Corpus.Custom450{return .None}']
for i in range(316,603):roster.append(f' if row=={i}{{return .Some({arr(ids[i])})}}')
roster+=[' .None','}','priv fn expected_merges(c:Corpus,selected:u64,child:u64)->Option<Vec<u64>>{',' if c!=Corpus.Custom450{return .None}']
for i in range(321,603):
 assert steps[i]['merges']==C[i-1]['window']['ordered_mergeset'];r=steps[i];roster.append(f' if selected=={r["selected"]}&&child=={i}{{return .Some({arr(r["merges"][1:])})}}')
roster+=[' .None','}'];roster='\n'.join(roster)+'\n'
ids_source='namespace kaspa.continuous_context\npriv fn archive_hashes()->Vec<Vec<u8>>{['+','.join(arr(h) for h in ids[1:])+']}\n'
# Exact independent frame and context digests. Original source header roots
# are independently checked by prior signature/state oracle; compare all rows.
fd=[];cd=[];frames=[]
for i in range(321,603):
 r=steps[i];c=C[i-1];h=H[i];w=c['window'];assert r['root'].hex()==h['utxoCommitment'] and r['declined']==0
 d=ids[i]+le(i)+le(r['selected'])+rv(r['merges'])+r['root']+bytes.fromhex(h['acceptedIdMerkleRoot'])+le(r['row_count'])+le(r['accepted'])+le(r['declined'])+le(len(r['own']))+le(r['fees'])+b''.join(le(x) for x in r['masses'])
 fd.append(sha(d));cd.append(sha(ids[i]+le(i)+le(c['bits'])+le(w['daa_score'])+le(w['pmt'])+rv(w['difficulty_samples'])+rv(w['pmt_samples'])+le(c['block_level'])+c['evaluated_pow_le']))
 frames.append(dict(row=i,id=ids[i].hex(),selected=r['selected'],merges=r['merges'],root=r['root'].hex(),sequence=h['acceptedIdMerkleRoot'],count=r['row_count'],accepted=r['accepted'],declined=r['declined'],own=len(r['own']),fees=r['fees'],masses=r['masses'],bits=c['bits'],daa=w['daa_score'],pmt=w['pmt'],daa_samples=w['difficulty_samples'],pmt_samples=w['pmt_samples'],level=c['block_level']))
# actual typed state independent sorted full consensus UTXO preimage digest.
state_receipts={}
for row,v in states.items():
 raw=sorted((q['rb'](r) for r in v),key=lambda b:b[:36]);d=sha(le(len(raw))+b''.join(le(len(x))+x for x in raw));state_receipts[str(row)]={'count':len(v),'root':H[row]['utxoCommitment'],'state_digest':d.hex()}
files={'archive_roster.blood':roster,'archive_ids.blood':ids_source}
receipt=dict(scope='Original exact Custom450 skip-PoW complete body/accepted-state continuation 321..602',source_sha256=hashlib.sha256(g['P'].read_bytes()).hexdigest(),source_rows=602,start=321,end=602,
 seed=316,prior_independent_stats=stats,frame_digest=sha(b''.join(fd)).hex(),context_digest=sha(b''.join(cd)).hex(),states=state_receipts,frames=frames,
 sources={f:sha((PORT/f).read_bytes()).hex() for f in ['historical-indexed-state-replay/index.blood','historical-indexed-state-replay/replay.blood','ghostdag-bounded-archive/coloring.blood','archive-context-windows/archive.blood','archive-context-windows/windows.blood','archive-ordinary-replay-later/replay.blood','archive-pruning-finality-authority/authority.blood']})
files['source-receipt.json']=json.dumps(receipt,indent=2)+'\n'
for n,data in files.items():
 p=HERE/n
 if '--check' in sys.argv:assert p.read_text()==data,n
 else:p.write_text(data)
# Optional exact source fixture generation into caller's temporary workspace,
# avoids duplicating 602 source records in public checkpoint.
if '--fixture' in sys.argv:
 dest=Path(sys.argv[sys.argv.index('--fixture')+1]);parts=['namespace kaspa.archive_continuous']
 for i,x in enumerate(source,1):
  parts.append(f'fn src{i}()->kaspa.archive_context.SourceBlock{{kaspa.archive_context.SourceBlock{{id:bytes({arr(x["id"])}),header_preimage:unhex(b"{x["header_preimage"].hex()}"),body_wire:unhex(b"{x["body_wire"].hex()}")}}}}')
 parts.append('fn fixture()->Vec<kaspa.archive_context.SourceBlock>{let out:Vec<kaspa.archive_context.SourceBlock>=[];'+''.join(f'out.push(src{i}())\n' for i in range(1,603))+'out}')
 dest.write_text('\n'.join(parts)+'\n')
print('exact original frame digest',receipt['frame_digest'],'context digest',receipt['context_digest'],'state counts',state_receipts,flush=True)
