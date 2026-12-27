"""Retain the actual native branch and receipt in staged sequence proof, no new public setter."""
def extend(ws):
 p=ws/'virtual/sequence.blood';s=p.read_text()
 def rep(a,b):
  nonlocal s
  assert s.count(a)==1,a;s=s.replace(a,b)
 rep('priv activities:u64,priv updates:u64}', 'priv activities:u64,priv updates:u64,priv branch:kaspa.active_sequence.Branch,priv receipt:kaspa.active_sequence.Receipt}')
 rep('activities:r.accepted_count,updates:r.updates.len()})','activities:r.accepted_count,updates:r.updates.len(),branch:branch.clone(),receipt:r.clone()})')
 p.write_text(s)
