#!/usr/bin/env python3
"""Read-only verification against prior actual preserved scope7 stores.
No sockets, copied stores, capture input, or state mutation."""
from pathlib import Path
import argparse,hashlib,json,os,subprocess
D=Path(__file__).resolve().parent;P=D.parent
sha=lambda b:hashlib.sha256(b).hexdigest()
def tree(prefix):return {p.name:sha(p.read_bytes())for p in sorted(prefix.parent.glob(prefix.name+'-*'))if p.is_file()}
def verify(o):
 assert os.getpid()==1 and os.readlink('/proc/self/ns/net')!=o.outer_namespace and sorted(x.split(':')[0].strip()for x in Path('/proc/net/dev').read_text().splitlines()[2:]if ':' in x)==['lo']
 def no_listeners():
  assert not any(x.split()[3]=='0A'for n in ('tcp','tcp6')for x in Path('/proc/net/'+n).read_text().splitlines()[1:]if len(x.split())>3)
 no_listeners()
 z=json.loads(o.prior_receipt.read_text());f=P/'archive-dynamic-admission/FIXTURES.json';assert sha(f.read_bytes())=='0d51443ba0eaa2a32331ad4dfaccafa26c15dbc2318a16d0c45d2e3a37f43507';a=json.loads(f.read_text());b=z['mixed_archive_joint']['binding'];q=z['cold_inverse']
 assert z['actual_sigkills']==3 and q['original_high_untouched'] and q['source_receipts_untouched'] and q['cold_network_listeners_zero'] and q['same_scope7_identity']==b['mixed_identity']
 assert not z['current_admission'] and not z['active_current_write'] and q['events']==158 and q['old_sparse']==b['recorded_pin']
 assert sha(o.local.read_bytes())==a['local_prefix_pin'] and sha(o.complement.read_bytes())==a['supplement_sha256']
 tree_old=tree(o.old);tree_fresh=tree(o.fresh);tree_high=tree(o.high);tree_inverse=tree(o.inverse)
 assert len(tree_old)==len(tree_fresh)==2 and len(tree_high)==108 and len(tree_inverse)==156
 assert tree_old[o.old.name+'-sparse-object-'+q['old_sparse']]==q['old_sparse'] and tree_fresh[o.fresh.name+'-cold-object-'+q['fresh_receipt']]==q['fresh_receipt']
 orig={k:tree(v)for k,v in (('old',o.old),('fresh',o.fresh),('high',o.high),('inverse',o.inverse))}
 def unchanged():assert all(tree(v)==orig[k]for k,v in (('old',o.old),('fresh',o.fresh),('high',o.high),('inverse',o.inverse))) and sha(o.local.read_bytes())==a['local_prefix_pin'] and sha(o.complement.read_bytes())==a['supplement_sha256'];no_listeners()
 cases=[];rev_high=z['mixed_archive_joint']['high'];rev_inverse=q['active_low']
 def expected(rev):
  return sha(b'KBDPRV01'+b''.join(bytes.fromhex(x)for x in (q['old_sparse'],q['fresh_receipt'],b['mixed_identity'],b['original_identity'],b['source_receipt'],b['route_pin'],a['local_prefix_pin'],a['supplement_sha256'],a['graph_pin'],a['body_pin'],a['point']['id'],rev['id'],rev['root'],rev['sequence'],rev['checkpointPin'],rev['jointGeneration'],rev['digest'],rev['jointPrevious'],rev['pathPin']))+b''.join(n.to_bytes(8,'little')for n in (7,rev['revision'],rev['row'],rev['count'],rev['highest'],61,158,11,97)))
 def arg(rev,path):
  return ['7','recorded',str(rev['revision']),str(o.old),q['old_sparse'],str(o.fresh),q['fresh_receipt'],str(o.local),str(path),rev['jointGeneration'],b['mixed_identity'],b['source_receipt'],str(o.complement),'--archive-recorded-read-only']
 def run(args,name,rc,want):
  no_listeners();r=subprocess.run([str(o.binary)]+args,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=180)
  assert r.returncode==rc and r.stderr==b''and r.stdout.decode().splitlines()==[want],(name,r.returncode,r.stdout[-2000:],r.stderr)
  unchanged();cases.append(dict(case=name,code=rc,result=want,files_unchanged=268,no_redial=True))
 for rev,path,name in ((rev_high,o.high,'verified-high'),(rev_inverse,o.inverse,'verified-inverse')):
  pin=expected(rev);assert tree(path)[path.name+'-active.manifest']==rev['jointGeneration'];want=f"SCOPE7 PROVENANCE pin={pin} origin=RecordedMixedArchive scope=7 revision={rev['revision']} row={rev['row']} root={rev['root']} sequence={rev['sequence']} utxos={rev['count']} height={rev['highest']} active={rev['jointGeneration']} state={rev['digest']} old={q['old_sparse']} fresh={q['fresh_receipt']} identity={b['mixed_identity']} source={b['source_receipt']} oldObservations=61 freshObservations=158 fromRecorded=11 newRecorded=97 noRedial=true allLive=false currentAdmission=false activeCurrentWrite=false"
  run(arg(rev,path),name,0,want)
 for name,index,val,reason in (('wrong-scope',0,'6','Scope'),('live-origin',1,'live','Origin'),('current-origin',1,'current','Origin'),('wrong-revision',2,'0','Revision'),('stale-high-active',9,rev_inverse['jointGeneration'],'Stale'),('wrong-old-pin',4,'01'*32,'Source'),('wrong-fresh-pin',6,'02'*32,'Source'),('wrong-mixed-identity',10,'03'*32,'Anchor'),('wrong-source-receipt',11,'04'*32,'Anchor')):
  x=arg(rev_high,o.high);x[index]=val;run(x,name,2,'COORDINATOR REFUSED '+reason)
 # Use stale old high pin against isolated inverse: no copy or pointer writes.
 run(arg(rev_high,o.inverse),'retired-high-on-inverse',2,'COORDINATOR REFUSED Stale')
 out=dict(provenance_scope='Scope7 recorded mixed archival read-only coordinator view',prior_actual_receipt_sha256=sha(o.prior_receipt.read_bytes()),old_pin=q['old_sparse'],fresh_pin=q['fresh_receipt'],identity=b['mixed_identity'],source_receipt=b['source_receipt'],high_provenance=expected(rev_high),inverse_provenance=expected(rev_inverse),cases=cases,all_actual_files_unchanged=True,original_high_files=108,inverse_files=156,receipt_files=4,current_admission=False,active_current_write=False,public_network=False,no_redial=True,original_capture_not_required=True)
 o.receipt.write_text(json.dumps(out,indent=2)+'\n');print(len(cases),'actual read-only coordinator checks, 268 physical receipt + joint files unchanged')
if __name__=='__main__':
 ap=argparse.ArgumentParser()
 for n in ('binary','prior-receipt','old','fresh','high','inverse','local','complement','receipt'):ap.add_argument('--'+n,type=Path,required=True)
 ap.add_argument('--outer-namespace',required=True);verify(ap.parse_args())
