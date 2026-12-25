"""Independent exact original source context/replay oracle, 1053 rows incl genesis.
Reuse audited independent Python arithmetic/real-signature oracle; no Blood output as expected values.
"""
from pathlib import Path
import hashlib,json,runpy,sys,re
HERE=Path(__file__).resolve().parent;PORT=HERE.parent;ROOT=PORT.parent
# Verified earlier source reused by exact pinned transformation at staging time.
engine=runpy.run_path(str(HERE/'engine.py'),run_name='pinned_shared_engine')
engine_digests=engine['digests']()
p=PORT/'archive-context-windows/generate.py';s=p.read_text();start=s.split('stats=dict')[0];assert start.count('range(321)')==1
# Execute only pure original independent context-generation prefix, with
# explicitly extended original fixed source count. No source writes.
original_pruning=json.loads((PORT/'archive-pruning-finality-authority/source-receipt.json').read_text())
assert [x[:2] for x in original_pruning['pruning_changes'][:3]]==[[657,206],[855,402],[1052,602]]
assert start.count('assert h["pruningPoint"]==H[0]["hash"]')==1
g={'__file__':str(p)};exec(compile(start.replace('range(321)','range(1053)').replace('assert h["pruningPoint"]==H[0]["hash"]','assert h["pruningPoint"]==H[602 if i>=1052 else 402 if i>=855 else 206 if i>=657 else 0]["hash"]'),str(p),'exec'),g)
C=g['C'];W=g['W'];B=g['data'];H=g['H'];ids=g['ids'];source=g['source'];assert len(C)==1052
q=runpy.run_path(str(PORT/'historical-transaction-replay-later/generate_vectors.py'),run_name='independent_continuous_oracle')
# Reuse genuinely independent full signature and complete root replay.
steps,states,order,stats=q['replay']('Custom450',B,1052,321,{316,402,602,641,645,657,855,1052},None)
assert set(steps)==set(range(321,1053)) and stats['declined_source_evaluations']==0
arr=lambda a:'['+','.join(map(str,a))+']';le=lambda i:i.to_bytes(8,'little');sha=lambda b:hashlib.sha256(b).digest();rv=lambda v:le(len(v))+b''.join(le(i) for i in v)
assert all(len(states[i])==steps[i]['row_count'] for i in (402,602,641,645,657,855,1052))
# Exact pinned roster only: actual one seed316 and every known source
# potentially included in child321..1052. No caller-defined arbitrary child.
roster=['namespace kaspa.laterprune_transactions','priv fn expected_hash(c:Corpus,row:u64)->Option<[u8;32]>{',' if c!=Corpus.Custom450{return .None}']
for i in range(316,1053):roster.append(f' if row=={i}{{return .Some({arr(ids[i])})}}')
roster+=[' .None','}','priv fn expected_merges(c:Corpus,selected:u64,child:u64)->Option<Vec<u64>>{',' if c!=Corpus.Custom450{return .None}']
for i in range(321,1053):
 assert steps[i]['merges']==C[i-1]['window']['ordered_mergeset'];r=steps[i];roster.append(f' if selected=={r["selected"]}&&child=={i}{{return .Some({arr(r["merges"][1:])})}}')
roster+=[' .None','}'];roster='\n'.join(roster)+'\n'
ids_source='namespace kaspa.laterprune_context\npriv fn archive_hashes()->Vec<Vec<u8>>{['+','.join(arr(h) for h in ids[1:])+']}\n'
# Exact independent frame and context digests. Original source header roots
# are independently checked by prior signature/state oracle; compare all rows.
fd=[];cd=[];frames=[]
for i in range(321,1053):
 r=steps[i];c=C[i-1];h=H[i];w=c['window'];assert r['root'].hex()==h['utxoCommitment'] and r['declined']==0
 d=ids[i]+le(i)+le(r['selected'])+rv(r['merges'])+r['root']+bytes.fromhex(h['acceptedIdMerkleRoot'])+le(r['row_count'])+le(r['accepted'])+le(r['declined'])+le(len(r['own']))+le(r['fees'])+b''.join(le(x) for x in r['masses'])
 fd.append(sha(d));cd.append(sha(ids[i]+le(i)+le(c['bits'])+le(w['daa_score'])+le(w['pmt'])+rv(w['difficulty_samples'])+rv(w['pmt_samples'])+le(c['block_level'])+c['evaluated_pow_le']))
 frames.append(dict(row=i,id=ids[i].hex(),selected=r['selected'],merges=r['merges'],root=r['root'].hex(),sequence=h['acceptedIdMerkleRoot'],count=r['row_count'],accepted=r['accepted'],declined=r['declined'],own=len(r['own']),fees=r['fees'],masses=r['masses'],bits=c['bits'],daa=w['daa_score'],pmt=w['pmt'],daa_samples=w['difficulty_samples'],pmt_samples=w['pmt_samples'],level=c['block_level']))
# actual typed state independent sorted full consensus UTXO preimage digest.
state_receipts={}
for row,v in states.items():
 raw=sorted((q['rb'](r) for r in v),key=lambda b:b[:36]);d=sha(le(len(raw))+b''.join(le(len(x))+x for x in raw));state_receipts[str(row)]={'count':len(v),'root':H[row]['utxoCommitment'],'state_digest':d.hex()}
prior=json.loads((PORT/'archive-continuous-pruning-advance/source-receipt.json').read_text())
assert sha(b''.join(fd[:337])).hex()==prior['frame_digest'] and sha(b''.join(cd[:337])).hex()==prior['context_digest']
assert all(state_receipts[str(i)]==prior['states'][str(i)] for i in (316,402,602,641,645,657))
assert steps[641]['own'][0]['storage']==2 and steps[645]['accepted']==4 and steps[645]['masses']==[8,8144,5056]
assert steps[645]['fees']==6
e641=q['conv'](steps[641]['own'][0])
mass_witness={k:e641[k] for k in ('row','ordinal','id','full_hash','fee','storage','compute','transient','digest') if k in e641}
child645=dict(row=645,source_rows=steps[645]['merges'],accepted=steps[645]['accepted'],fees=steps[645]['fees'],masses=steps[645]['masses'],state=state_receipts['645'])
advances=[]
for row,old,point,history in [(657,0,206,[0,206]),(855,206,402,[0,206,402]),(1052,402,602,[0,206,402,602])]:
    sp=steps[row]['selected'];assert H[sp]['pruningPoint']==H[old]['hash'] and H[row]['pruningPoint']==H[point]['hash']
    advances.append(dict(row=row,id=ids[row].hex(),selected=sp,old_point=old,new_point=point,pointed_history=history,state=state_receipts[str(row)],sequence=H[row]['acceptedIdMerkleRoot']))
assert advances[0]==prior['advance']
new_mass_nonzero=sum(x['own'][0]['storage']>0 for i,x in steps.items() if i>=658)
later_sums=dict(own=sum(len(x['own']) for i,x in steps.items() if i>=658),accepted=sum(x['accepted'] for i,x in steps.items() if i>=658),declined=sum(x['declined'] for i,x in steps.items() if i>=658),nonzero_storage_own=new_mass_nonzero)

files={'archive_roster.blood':roster,'archive_ids.blood':ids_source}
receipt=dict(scope='Original exact Custom450 skip-PoW complete body/accepted-state continuation 321..1052',source_sha256=hashlib.sha256(g['P'].read_bytes()).hexdigest(),source_rows=1052,start=321,end=1052,
 seed=316,prior_independent_stats=stats,frame_digest=sha(b''.join(fd)).hex(),context_digest=sha(b''.join(cd)).hex(),states=state_receipts,frames=frames,prior_frame_digest=prior['frame_digest'],prior_context_digest=prior['context_digest'],mass_witness=mass_witness,child645=child645,advances=advances,later_sums=later_sums,engine_digests=engine_digests,engine_prerequisite_pins=engine["PINS"],
 sources={f:sha((PORT/f).read_bytes()).hex() for f in ['historical-indexed-state-replay/index.blood','historical-indexed-state-replay/replay.blood','ghostdag-bounded-archive/coloring.blood','archive-context-windows/archive.blood','archive-context-windows/windows.blood','archive-ordinary-replay-later/replay.blood','archive-pruning-finality-authority/authority.blood']})
files['source-receipt.json']=json.dumps(receipt,indent=2)+'\n'
for n,data in files.items():
 p=HERE/n
 if '--check' in sys.argv:assert p.read_text()==data,n
 else:p.write_text(data)
# Optional exact source fixture generation into caller's temporary workspace,
# avoids duplicating 1052 source records in public checkpoint.
if '--fixture' in sys.argv:
 dest=Path(sys.argv[sys.argv.index('--fixture')+1]);parts=['namespace kaspa.archive_later_pruning']
 for i,x in enumerate(source,1):
  parts.append(f'fn src{i}()->kaspa.archive_context.SourceBlock{{kaspa.archive_context.SourceBlock{{id:bytes({arr(x["id"])}),header_preimage:unhex(b"{x["header_preimage"].hex()}"),body_wire:unhex(b"{x["body_wire"].hex()}")}}}}')
 parts.append('fn fixture()->Vec<kaspa.archive_context.SourceBlock>{let out:Vec<kaspa.archive_context.SourceBlock>=[];'+''.join(f'out.push(src{i}())\n' for i in range(1,1053))+'out}')
 dest.write_text('\n'.join(parts)+'\n')
print('actual advances',advances,'later sums',later_sums,'mass witness',mass_witness,'child645',child645,flush=True)
print('exact original frame digest',receipt['frame_digest'],'context digest',receipt['context_digest'],'state counts',state_receipts,flush=True)
