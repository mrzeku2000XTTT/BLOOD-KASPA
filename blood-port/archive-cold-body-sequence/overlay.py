"""Stage-only minimal private receipt retention in the already checked body preflight."""
from pathlib import Path
def extend(ws):
 p=ws/'virtual/preflight.blood';s=p.read_text()
 def rep(a,b):
  nonlocal s
  assert s.count(a)==1,a;s=s.replace(a,b)
 rep('priv fee:u64,priv reward:u64}', 'priv fee:u64,priv reward:u64,priv activity:kaspa.active_sequence.Source,priv timestamp:u64,priv daa:u64,priv blue:u64}')
 rep('priv fn cold_body_reward(p:BodyFacts,b:BodyFacts,h:kaspa.header.Header,source:[u8],proof:kaspa.sibling_transactions.ChildProof)->Option<u64>{','priv fn cold_body_reward(p:BodyFacts,b:BodyFacts,ph:kaspa.header.Header,h:kaspa.header.Header,source:[u8],proof:kaspa.sibling_transactions.ChildProof)->Option<(u64,kaspa.active_sequence.Source)>{')
 rep('for j in 0..q.accepted.len(){let x=q.accepted[j];if x.ordinal!=j+1||x.id!=p.ids[j+1]||x.full_hash!=p.full[j+1]{return .None}}',
     'let accepted:Vec<kaspa.active_sequence.Accepted>=[acc(p,0)];for j in 0..q.accepted.len(){let x=q.accepted[j];if x.ordinal!=j+1||x.id!=p.ids[j+1]||x.full_hash!=p.full[j+1]{return .None};accepted.push(acc(p,j+1))}')
 rep('return .None};.Some(v.amount)','return .None};.Some((v.amount,kaspa.active_sequence.Source{id:cp(source),blue_work_be:ph.blue_work_be.clone(),miner_payload:p.txs[0].payload.clone(),accepted:move accepted}))')
 rep('let .Some(reward)=cold_body_reward(pb,cb,ch,joined.active_id,proof)','let .Some((reward,activity))=cold_body_reward(pb,cb,ph,ch,joined.active_id,proof)')
 rep('fee:kaspa.sibling_transactions.fees(proof),reward:reward})','fee:kaspa.sibling_transactions.fees(proof),reward:reward,activity:move activity,timestamp:ch.timestamp,daa:ch.daa_score,blue:ch.blue_score})')
 p.write_text(s)
