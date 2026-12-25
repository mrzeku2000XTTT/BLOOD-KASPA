#!/usr/bin/env python3
"""Independent original archive sequence + actual large transaction boundary.
Original all-candidate activity exactly matches original header commitments;
not a native accepted-state replay across rows321..644."""
from pathlib import Path
import argparse,json,gzip,hashlib,ast,re
H=Path(__file__).resolve().parent
A=H.parent/'active-sequence-state/generate.py'
e={'__file__':str(A)}
exec(compile(A.read_text().split('actual=[]')[0],str(A),'exec'),e)
p=e['P']/'generate.py'
g={'__file__':str(p)}
exec(compile(p.read_text().split('source=[fixture')[0],str(p),'exec'),g)
P=g['P']
with gzip.open(P,'rt') as f:conf=json.loads(next(f));blocks=[json.loads(next(f)) for _ in range(646)]
e['blocks']=blocks
sha=hashlib.sha256(P.read_bytes()).hexdigest()
large=H.parent/'historical-large-state-replay'
lr=json.loads((large/'source-receipt.json').read_text())
assert sha==lr['archive_sha256'] and conf==lr['config'] and lr['prefix_stats']['declined_source_evaluations']==0
assert lr['first_accepting_child']['merges']==[644,641,643,642]
C=H.parent/'consensus-replay-orchestrator/generate.py'
tree=ast.parse(C.read_text());funcs=[f for f in tree.body if isinstance(f,ast.FunctionDef) and f.name in {'var','f','b','wire'}]
we={};exec(compile(ast.Module(body=funcs,type_ignores=[]),str(C),'exec'),we)
env=g['env'];he,le=g['he'],g['le']
ids={b['header']['hash']:i for i,b in enumerate(blocks)}
headers=[b['header'] for b in blocks]
past=[{0}];gen=headers[0]
states={0:e['origin'](he(gen['hash']),gen['timestamp'],he(gen['acceptedIdMerkleRoot']))}
receipts=[]
def orderkey(i):return int(headers[i]['blueWork'],16),headers[i]['hash']
def work(bits):
 exp=bits>>24;man=bits&0xffffff
 target=man>>(8*(3-exp)) if exp<=3 else (man<<(8*(exp-3)))&((1<<256)-1)
 return (1<<256)//(target+1)
for row in range(1,646):
 h=headers[row];ps=[ids[x] for x in h['parentsByLevel'][0]];sp=max(ps,key=orderkey)
 assert sp==ps[0]
 anc={row}.union(*(past[i] for i in ps));past.append(anc)
 order=[sp]+sorted(anc-past[sp]-{row},key=orderkey)
 assert h['blueScore']==headers[sp]['blueScore']+len(order)
 assert int(h['blueWork'],16)==int(headers[sp]['blueWork'],16)+sum(work(headers[i]['bits'])for i in order)
 eligible=[i for i in order if i and headers[i]['blueScore']>=max(0,h['blueScore']-64)]
 assert h['daaScore']==headers[sp]['daaScore']+len(eligible)
 src=[e['raw_source'](i,([0] if i==sp else [])+list(range(1,len(blocks[i]['transactions'])))) for i in order]
 b=dict(id=he(h['hash']),selected=states[sp]['id'],timestamp=h['timestamp'],daa=h['daaScore'],blue=h['blueScore'])
 state,q=e['calc'](states[sp],b,src,200)
 assert q['sequence'].hex()==h['acceptedIdMerkleRoot']
 states[row]=state
 if row>=321:receipts.append(dict(row=row,id=h['hash'],selected=sp,order=order,pruning=ids[h['pruningPoint']],
   root=h['utxoCommitment'],sequence=q['sequence'].hex(),lanes_root=q['lanes_root'].hex(),
   payload_root=q['payload_root'].hex(),shortcut=q['shortcut'][0].hex(),accepted=q['accepted_count']))
def a(v):return '['+','.join(map(str,v))+']'
def hx(v):return a(he(v))
# Compact production roster pinned exactly, not expected supplied by caller.
idtxt='namespace kaspa.archive_mass_boundary\n'
for part,start in enumerate(range(1,646,64)):
 idtxt+=f'fn id_part{part}()->Vec<Vec<u8>>{{['+','.join(hx(headers[i]['hash']) for i in range(start,min(start+64,646)))+']}\n'
idtxt+='fn known_ids()->Vec<Vec<u8>>{let v:Vec<Vec<u8>>=[]\n'
for i in range(11):idtxt+=f'for h in id_part{i}(){{v.push(h.clone())}}\n'
idtxt+='move v}\n'
txt='namespace kaspa.archive_mass_boundary\n'
# Exact original raw source header preimage and protobuf body from archive.
for i in range(1,646):
 h=headers[i];raw=env['hbytes'](h)
 assert env['b2'](raw,b'BlockHash').hex()==h['hash']
 body=b''.join(env['blob'](1,we['wire'](t)) for t in blocks[i]['transactions'])
 txt+=f'fn src{i}()->kaspa.archive_context.SourceBlock{{kaspa.archive_context.SourceBlock{{id:{hx(h["hash"])},header_preimage:hex_bytes("{raw.hex()}"),body_wire:hex_bytes("{body.hex()}")}}}}\n'
for part,start in enumerate(range(1,646,32)):
 txt+=f'fn part{part}()->Vec<kaspa.archive_context.SourceBlock>{{['+','.join('src'+str(i)+'()' for i in range(start,min(start+32,646)))+']}\n'
txt+='fn fixture()->Vec<kaspa.archive_context.SourceBlock>{let v:Vec<kaspa.archive_context.SourceBlock>=[]\n'
for i in range(21):txt+=f'for s in part{i}(){{v.push(s.clone())}}\n'
txt+='move v}\n'
# Reuse exactly the independently generated actual complete row witness
# fixture serialization and decoder, not prior tests or expected verdicts.
basic=(large/'basic_tests.blood').read_text()
for name in ['hex_bytes','read_number','decode_seed']:
 txt+=re.search(r'^fn '+name+r'\(.*?^}',basic,re.M|re.S).group(0)+'\n'
native=(large/'native-full-tests.blood.native').read_text()
for name in ['seed_641','seed_644']:
 txt+=re.search(r'^fn '+name+r'\(.*?^}',native,re.M|re.S).group(0)+'\n'
for i in [321,450,500,600,641,642,643,644,645]:
 d=receipts[i-321]
 txt+=f'fn seq{i}()->Vec<u8>{{{hx(d["sequence"])}}}\n'
 txt+=f'fn ur{i}()->Vec<u8>{{{hx(d["root"])}}}\n'
txt+='fn final_receipt(f:Frame)->bool{f.ordered=='+a(lr['first_accepting_child']['merges'])+'&&f.sequence.sequence==seq645()&&f.declared_utxo==ur645()&&f.sequence.lanes_root=='+hx(receipts[-1]['lanes_root'])+'&&f.sequence.payload_root=='+hx(receipts[-1]['payload_root'])+'&&f.sequence.accepted_count==5}\n'
out=dict(archive_sha256=sha,scope='sequence-only original prefix after320; exact native rooted first nonzero mass boundary',actual=receipts,
 actual_tx_source=dict(row=641,root=lr['first_nonzero_source']['prestate_root'],count=len(lr['first_nonzero_source']['rows']),mass=2),
 actual_parent=dict(row=644,root=lr['selected_seed']['root'],count=len(lr['selected_seed']['rows'])),
 actual_child=dict(row=645,root=lr['first_accepting_child']['root'],count=lr['first_accepting_child']['row_count'],
    fees=lr['first_accepting_child']['fees'],masses=lr['first_accepting_child']['masses'],source_fees=[r['fees'] for r in lr['first_accepting_child']['sources']]))
q=argparse.ArgumentParser();q.add_argument('--check',action='store_true');args=q.parse_args()
for name,data in [('archive_ids.blood',idtxt),('fixtures_tests.blood',txt),('fixture-manifest.json',json.dumps(out,indent=2)+'\n')]:
 path=H/name
 if args.check:assert path.read_text()==data,name
 else:path.write_text(data)
print('645 original sequence headers, 325 sequence continuation receipts, exact first rooted mass source641 and child645')
