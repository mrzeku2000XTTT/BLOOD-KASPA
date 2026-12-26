#!/usr/bin/env python3
"""Reproducible literal bounded Blood vectors from independent oracle."""
from fixture import *
def gold():
 br=['Sync','Proof','Catchup','UnknownPoint','LaggingUnstable','FinalityConflict','RecentFinality','RecentDaa','Insufficient']
 b=lambda x:'true' if x else 'false'
 code=['namespace kaspa.tn10_pruning_predecessor']
 for c in cases:
  e=predict(c);i=c['id'];known=c['known']!=UNKNOWN;flags=c['flags']
  if i%10==0:code.append('test "compiled original IBD conditional trace group '+str(i)+'"{')
  fields=dict(known=b(known),known_in_future=b(known and anc(c['local'],c['known'])),aligned=b(c['local']==c['peer']),leading=b(anc(c['local'],c['peer'])),prior_four=b(c['peer']in c['history'][-4:]),local=c['local'],peer=c['peer'],flags=str(flags),body=c['body'],target=c['target'],v11=b(c['v11']),relay_score=n(c['relay'],'blueScore'),hst_score=n(c['hst'],'blueScore'),relay_work=str(list(n(c['relay'],'blueWork').to_bytes(24,'big'))),hst_work=str(list(n(c['hst'],'blueWork').to_bytes(24,'big'))),now=c['now'],created=c['created'],pruning=c['p'],duration=c['f'],block_time=c['t'],fp_time=n(c['fp'],'timestamp'),fp_daa=n(c['fp'],'daaScore'),sink_daa=n(c['sink'],'daaScore'),fail=c['fail'],orphan_fail=b(c['orphan']),wrong_stage_point=b(c['wrong']))
  code.append(f' // {i}: {c["label"]}')
  code.append(f' let c{i}=ResumeCase{{'+','.join(f'{k}:{v}'for k,v in fields.items())+'}')
  code.append(f' let .Ok(r{i})=conditional_resume(c{i}) else{{assert false;return}}')
  code.append(f' assert r{i}.branch==.{br[e["branch"]]}&&r{i}.transitional=={b(e["transitional"])}&&r{i}.success=={b(e["success"])}&&r{i}.point=={e["point"]}&&r{i}.flags=={e["flags"]}&&r{i}.events=={e["events"]}')
  coherent=flags[0]==0 or flags[1]!=0
  code.append(f' assert r{i}.coherent_initial_flags=={b(coherent)}')
  code.append(f' assert checked_resume(c{i}) is .'+('Ok(_)'if coherent else 'Err(.IncoherentFlags)'))
  if i%10==9 or i==len(cases)-1:code.append('}')
 return '\n'.join(code)+'\n'
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--check',action='store_true');x=a.parse_args();out=gold()
 if x.check:assert out==(H/'gold.blood').read_text();print('exact Blood vectors',len(cases))
 else:(H/'gold.blood').write_text(out)
