#!/usr/bin/env python3
"""Actual complete archived wires and independent 99 later checkpoints."""
import json,hashlib,argparse
from pathlib import Path
H=Path(__file__).resolve().parent
c=json.loads((H.parent/'archive-context-windows/source-receipt.json').read_text())
t=json.loads((H.parent/'historical-transaction-replay-later/source-receipt.json').read_text())['Custom450']
s=json.loads((H.parent/'active-sequence-state/fixture-manifest.json').read_text())
assert c['source_sha256']==t['archive_sha256']==s['archive_sha256']
def arr(a):return '['+','.join(map(str,a))+']'
def hx(s):return arr(bytes.fromhex(s))
txt='// Original public source bytes and independent actual checkpoint receipts.\nnamespace kaspa.archive_ordinary_later\n'
for i,r in enumerate(c['source_rows'][:320],1):
 txt+=f'fn source{i}()->kaspa.archive_context.SourceBlock{{kaspa.archive_context.SourceBlock{{'+','.join(k+':'+hx(v) for k,v in r.items())+'}}\n'
txt+='fn fixture()->Vec<kaspa.archive_context.SourceBlock>{['+','.join('source'+str(i)+'()' for i in range(1,321))+']}\n'
out=[]
for row in range(222,321):
 cc=c['frames'][row-1];tc=t['steps'][str(row)];sc=s['actual'][row-1]['receipt']
 assert tc['root']==cc['declared_utxo_root'] and sc['sequence']==cc['declared_sequence_root']
 assert tc['header']==cc['id'] and tc['merges']==cc['window']['ordered_mergeset']
 fees=[r['fees'] for r in tc['sources']]
 rewards=[r['subsidy']+f for r,f in zip(cc['merge_reward_basis'],fees,strict=True)]
 w=dict(row=row,selected=tc['selected'],members=tc['merges'],daa=tc['pov'],root=tc['root'],utxo_count=tc['row_count'],
   accepted=tc['accepted'],declined=tc['declined'],own=len(tc['own']),fees=fees,rewards=rewards,sequence=sc)
 out.append(w)
 vals=[f'f.row=={row}',f'f.selected=={w["selected"]}',f'f.sources=={arr(w["members"])}',f'f.daa=={w["daa"]}',
   f'f.after_root=={hx(w["root"])}',f'f.utxo_count=={w["utxo_count"]}',f'f.accepted=={w["accepted"]}',f'f.declined=={w["declined"]}',
   f'f.own=={w["own"]}',f'f.fees=={arr(w["fees"])}',f'f.rewards=={arr(w["rewards"])}',
   f'f.sequence.sequence=={hx(sc["sequence"])}',f'f.sequence.lanes_root=={hx(sc["lanes_root"])}',
   f'f.sequence.payload_root=={hx(sc["payload_root"])}',f'f.sequence.shortcut.sequence=={hx(sc["shortcut"][2])}']
 txt+=f'fn check{row}(f:Frame)->bool{{'+'&&'.join(vals)+'}\n'
txt+='fn check_frame(row:u64,f:Frame)->bool{\n'
for row in range(222,321):txt+=f' if row=={row}{{return check{row}(f)}}\n'
txt+=' false}\n'
m=dict(archive_sha256=c['source_sha256'],scope='original Custom450 skipped-PoW archive',total_accepted=sum(x['accepted'] for x in out),
 total_declined=sum(x['declined'] for x in out),total_own=sum(x['own'] for x in out),actual=out)
p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');args=p.parse_args()
for n,data in [('fixtures_tests.blood',txt),('fixture-manifest.json',json.dumps(m,indent=2)+'\n')]:
 path=H/n
 if args.check:assert path.read_text()==data,n
 else:path.write_text(data)
print('99 exact original state/fee/reward and sequence checkpoint receipts:',m['total_accepted'],m['total_own'])
