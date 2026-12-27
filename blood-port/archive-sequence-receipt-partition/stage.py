"""Reuse prior exact archive acceptance stage; replace inner projection only.
No repeated full archive replay is staged as a test."""
import argparse,hashlib,pathlib as P,re,runpy,shutil
H=P.Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def checked(p,expected):assert sha(p)==expected,p.name
def stage(root,prior,join,d,include_native=False):
 for line in (H/'PRIOR-SHA256.txt').read_text().splitlines():
  pin,n=line.split('  ');checked(prior/n,pin)
 runpy.run_path(str(prior/'stage.py'),run_name='prior_accepted')['stage'](root,join,d,224)
 out=d/'integrated'
 old=out/'replay.blood';s=old.read_text()
 start=s.index('  let s=all[row-1];let r=kaspa.historical_later.source_receipt(p,i)?')
 end=s.index('\n }\n if count!=',start)
 before=s[start:end]
 assert hashlib.sha256(before.encode()).hexdigest()=='250090d7da9e4151eaaa7fedcb9bab3b0c3e764a030a1ee557147e6f79b3ba0e'
 new='''  let s=all[row-1];let r=kaspa.historical_later.source_receipt(p,i)?
  let projected=receipt_partition(row,s.id,s.blue_work,s.current_coinbase,s.ordinary_unvalidated,r,i==0)?
  count+=r.accepted.len();declines+=r.declined.len()
  sources.push(move projected)'''
 old.write_text(s[:start]+new+s[end:])
 for n in ('receipt_partition.blood','decline_tests.blood','decline_vectors.blood'):shutil.copyfile(H/n,out/n)
 # Keep only actual three original source function rows for small test compile.
 # All original production source owners are still checked/compiled.
 f=out/'fixtures.blood';lines=f.read_text().splitlines()
 f.write_text('namespace kaspa.archive_ordinary_later\n'+'\n'.join(x for x in lines if re.match(r'fn source(216|217|218)\(',x))+'\n')
 (out/'accepted_tests.blood').write_text('namespace kaspa.archive_ordinary_later\n')
 shutil.copyfile(H/'diagnostic_batch.blood',d/'later/diagnostic_batch.blood')
 if include_native:shutil.copyfile(H/'native-mixed.blood.native',out/'native-mixed.blood')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('dest',type=P.Path);p.add_argument('--blood-port',type=P.Path,required=True);p.add_argument('--prior',type=P.Path,required=True);p.add_argument('--join',type=P.Path,required=True);p.add_argument('--include-native',action='store_true');a=p.parse_args();stage(a.blood_port.resolve(),a.prior.resolve(),a.join.resolve(),a.dest.resolve(),a.include_native)
