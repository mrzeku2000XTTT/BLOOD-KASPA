#!/usr/bin/env python3
"""Original source archive reorg26 reference; compile pinned Rust subscriber filter, path/index, branch and notify methods."""
import argparse,hashlib,importlib.util,sys,tempfile,subprocess
from pathlib import Path
H=Path(__file__).resolve().parent;Q=H.parent/'next-tn10-historical-consensus-qualification'
def module(path,name):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
q=module(Q/'reference.py','q_previous_ref');m=q.m;b=m.b;r=m.r;s=m.s;p=m.p;sha=p.sha;hx=p.hx;le=p.le;blob=p.blob;hashes=p.hashes
QD='0d0f1c9162ea64f62fc45c9d9370fea026ca4450a0b40b1244ea2badd9a08007'
D='d49888f4ddeb7496afee79e514254cb676cb3c89400bbb8dd58977852c4e8b4b'
J='4bc7c17def498f7e71113ced01e7f861e3961489ea4f8dd17a53a4c3d1ee151b'
S='c58d779cc5a2aef0cb7ba08d21542beb7fa56191074b2401335fde55b305f9a4'
L='8409dbbd2034e7c82ffcb7edf1859358fa6db06208e1d0ee74d3b8e876a40a37'
B='03e8934b170fb88b5509358bba9d6a95b5bcc0a03eb818c4ffc920be963636b4'
A='1cf2dc55f86fe90b15e86eb7be9cb651888196d870befc709f8170cd4904fb5e'
DIFF='b424b776d191c3aa9cd88168e8cc45bdafcf040c7122d856a8093310bf35b1f3'
NET=r.NP
def view_bytes(added,removed,records):
 if added is None:return b'KBRGSV26\0'
 out=b'KBRGSV26\1'+hashes(added)+hashes(removed)+le(len(records))
 for bid,src in records:
  out+=blob(bid)+le(len(src))
  for sid,ts in src:out+=blob(sid)+le(len(ts))+b''.join(blob(tid)+le(i)for i,tid in ts)
 return out
def state_pin(source,qpin,tip,common,utxo,seq,lanes,branch,index):
 return sha(b'KBRGST26'+b''.join(blob(x)for x in (source,qpin,tip,common,utxo,seq,lanes,branch,index,tip))+le(233)+le(691)+le(1164)+le(2)+le(6))
def subscriber(root,rustc,tmp,record):
 raw=p.pin(root/'consensus/notify/src/notification.rs',s.NO).decode()
 a=raw.index('pub struct VirtualChainChangedNotification');z=raw.index('#[derive(Debug, Clone, Default)]',a)
 method=q.extract(raw,'apply_virtual_chain_changed_subscription')
 code=(H/'subscriber-oracle.template.rs').read_text().replace('/*NOTIFY*/',raw[a:z]).replace('/*FILTER*/',method)
 f=tmp/'subscriber.rs';f.write_text(code);exe=tmp/'subscriber';subprocess.run([rustc,'--edition=2024','-A','warnings',f,'-o',exe],check=True)
 added,removed,recs,sub=record;assert sub and len(added)==len(removed)==len(recs)==1
 bid,src=recs[0];assert bid==added[0]
 row=[bid.hex(),removed[0].hex(),str(len(src))]
 for sid,ts in src:
  row.extend((sid.hex(),str(len(ts))))
  for i,tid in ts:row.extend((tid.hex(),str(i)))
 got=subprocess.run([exe],input=' '.join(row)+'\n',text=True,capture_output=True,check=True).stdout.splitlines()
 prefix=bid.hex()+'|'+removed[0].hex()+'|'
 full=prefix+';'.join(sid.hex()+':'+','.join(tid.hex()+'@'+str(i)for i,tid in ts)for sid,ts in src)
 exp=[]
 for exists in (1,0):
  for active in (0,1):
   for incl in (0,1):exp.append(f'{exists} {active} {incl} '+('none'if not active else full if exists and incl else prefix))
 exp+=['other 0 none','other 1 other'];assert got==exp,(got,exp)
 print('compiled exact upstream apply_virtual_chain_changed_subscription and constructor: 10 cases; actual sibling remove/add and acceptance, active/include IDs and empty payload controls',flush=True)
 return [sha(view_bytes(added,removed,recs)),sha(view_bytes(added,removed,[])),sha(view_bytes(None,None,None))]
def reference(repo,root,rustc):
 with tempfile.TemporaryDirectory(prefix='archive-reorg26-ref-')as f:
  t=Path(f);ref=q.ref(repo,root,rustc);g=ref['g'];assert ref['expected']==hx(QD)
  ids,parents=r.archive_ids(root,repo);cx=r.oracle(root,rustc,t,ids,parents)[0]
  assert cx['before'][-1]==ids[692]and cx['after'][-1]==ids[691]and cx['common']==ids[688]and len(cx['ops'])==5
  notify=s.oracle_notify(root,rustc,t,g);full=notify[0];nop=notify[1]
  fullpin=s.notify_pin(*full);nopin=s.notify_pin(*nop);views=subscriber(root,rustc,t,full)
  bg,_=s.seq_fixture(root,repo,rustc,t);cases=b.real_cases(bg);exe=b.compiler(root,rustc,t,bg);branch,pr=b.parse(exe,cases,490)
  fp=[x['pin']for x in branch];assert len(branch[2]['branch'])==len(branch[3]['branch'])==6 and fp[2]!=fp[3]
  assert branch[2]['branch']==branch[3]['branch'] and branch[2]['lp']==branch[3]['lp']
  assert sum(len(x[1]) for x in full[2][0][1])==5
  a=ref['archive'];src=sha(ref['data']);root_hash=hx(a[691]['header']['utxoCommitment']);seq=hx(a[691]['header']['acceptedIdMerkleRoot']);lanes=g['q']['lr']
  assert a[691]['header']['utxoCommitment']==a[692]['header']['utxoCommitment']and a[691]['header']['acceptedIdMerkleRoot']==a[692]['header']['acceptedIdMerkleRoot']
  oldindex=r.index_pin(cx['before']);newindex=r.index_pin(cx['after']);old=state_pin(src,ref['expected'],ids[692],ids[688],root_hash,seq,lanes,fp[2],oldindex);new=state_pin(src,ref['expected'],ids[691],ids[688],root_hash,seq,lanes,fp[3],newindex)
  # Both separately identified old/new archive states, exact upstream
  # map operations, full acceptance/filtered payload, no current write.
  d=b'KBRGJN26'+b''.join(blob(x)for x in (ref['expected'],src,old,new,*[hx(x)for x in (D,J,S,L,B,A,DIFF,DIFF,NET)],cx['pin'],fullpin,nopin,*views,hx(r.TR),hx(r.SC),hx(s.PR),hx(s.NO)))
  d+=hashes(cx['removed'])+hashes(cx['added'])+blob(bytes(range(4)))+le(len(cx['ops']))+b''.join(bytes([k])+le(i)+blob(h)for k,i,h in cx['ops'])+le(4)+le(10)+le(0)+le(0)+le(5)+le(1)+le(490)
  digest=sha(d)
  print('archive old/new selected row692/691 IDs',ids[692].hex(),ids[691].hex(),'common',ids[688].hex(),'same UTXO root',root_hash.hex(),'same sequence',seq.hex(),'same lane root',lanes.hex(),flush=True)
  print('exact old/new root-bound state pins',old.hex(),new.hex(),'index plan',cx['pin'].hex(),'old/new branch flush pins',fp[2].hex(),fp[3].hex(),flush=True)
  print('root notification full/no subscription pins',fullpin.hex(),nopin.hex(),'subscriber full/stripped/inactive pins',*(v.hex()for v in views),flush=True)
  print('combined archive sibling reorg26 pin',digest.hex(),'net 0/0, reverse 10 removed/4 added, forward 4 removed/10 added, 5 accepted, 1 lookup, cutoff490; no current authority',flush=True)
  # Separate old own transaction source proof pin. Derive original
  # own input's value from the true source body, not a fixture assumption.
  oldb=a[692];own=[];raw=g['body'](oldb)
  for i,tx in enumerate(oldb['transactions']):
   tid=g['txid'](tx);fh=g['hashd'](raw[i],b'TransactionHash');fee=0
   if i:
    for x in tx['inputs']:
     out=x['previousOutpoint'];matches=[z for b0 in a[:692] for z in b0['transactions']if g['txid'](z).hex()==out['transactionId']]
     assert len(matches)>=1 and all(y['outputs'][out['index']]==matches[0]['outputs'][out['index']] for y in matches)
     fee+=matches[0]['outputs'][out['index']]['value']
    fee-=sum(o['value']for o in tx['outputs']);assert fee==1
   own.append((i,tid,fh,fee))
  payouts=[o['value']for o in oldb['transactions'][0]['outputs']];subsidy=int.from_bytes(hx(oldb['transactions'][0]['payload'])[8:16],'little');assert subsidy==44000000000
  prior_root=hx(a[688]['header']['utxoCommitment']);ownfee=sum(x[3]for x in own)
  d=b'KBRAOD26'+b''.join(blob(x)for x in (src,hx(A),ids[692],ids[688],prior_root,root_hash,own[0][2]))+le(692)+le(1158)+le(1164)+le(5)+le(ownfee)+le(5)+le(0)+le(3)+le(sum(payouts))+le(subsidy)+le(len(payouts))+b''.join(le(x)for x in payouts)+le(len(own))
  for i,tid,fh,fee in own:d+=le(692)+le(i)+blob(tid)+blob(fh)+le(fee)
  op=sha(d);qualified=sha(b'KBRGVA26'+b''.join(blob(x)for x in (digest,op,ids[692],root_hash,old,new)))
  print('actual old sibling separate own source identities and fee',[(i,tid.hex(),fh.hex(),fee)for i,tid,fh,fee in own],flush=True)
  print('expected old admission evidence pin',op.hex(),'combined old/new historical admission and reorg26 pin',qualified.hex(),flush=True)
  return dict(q=ref,old=old,new=new,digest=digest,views=views,fp=fp,fullpin=fullpin,nopin=nopin,oldadmission=op,qualified=qualified)
if __name__=='__main__':
 p0=argparse.ArgumentParser();p0.add_argument('--repo',type=Path,required=True);p0.add_argument('--reference',type=Path,required=True);p0.add_argument('--rustc',default='rustc');a=p0.parse_args();reference(a.repo,a.reference,a.rustc)
