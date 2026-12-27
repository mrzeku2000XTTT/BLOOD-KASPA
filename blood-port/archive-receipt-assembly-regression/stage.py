import argparse,hashlib,pathlib as P,re,runpy,shutil
H=P.Path(__file__).resolve().parent
def check(p,d):assert hashlib.sha256(p.read_bytes()).hexdigest()==d,p.name
def stage(root,accepted,join,partition,d):
 for line in (H/'PARTITION-SHA256.txt').read_text().splitlines():
  pin,n=line.split('  ');check(partition/n,pin)
 runpy.run_path(str(partition/'stage.py'),run_name='partition_stage')['stage'](root,accepted,join,d)
 # Restore only the exact original source prefix (context and header/body
 # checks); this test does not run archive_ordinary_later.replay.
 f=root/'archive-ordinary-replay-later/fixtures_tests.blood'
 check(f,'2ccda1c1b5bb0aa77022fa390e794a462a8bad59a46ae977d2176588e3c2646d')
 sources=[]
 for line in f.read_text().splitlines():
  m=re.match(r'fn source(\d+)\(',line)
  if m and 1<=int(m[1])<=222:sources.append(line)
 assert len(sources)==222
 target=d/'integrated'
 (target/'fixtures.blood').write_text('namespace kaspa.archive_ordinary_later\n'+'\n'.join(sources)+'\nfn fixture()->Vec<kaspa.archive_context.SourceBlock>{['+','.join(f'source{i}()' for i in range(1,223))+']}\n')
 (target/'decline_tests.blood').write_text('namespace kaspa.archive_ordinary_later\n')
 (target/'decline_vectors.blood').write_text('namespace kaspa.archive_ordinary_later\n')
 for name in ('assembly_tests.blood','assembly_vectors.blood'):shutil.copyfile(H/name,target/name)
 # Take the exact independently verified earlier sequence cases and
 # reference-check expressions, not serialized lane-tip assertions.
 prior=root/'active-sequence-state/fixtures_tests.blood'
 check(prior,'eb44abf8522a75a11441745fa2e0b775d5eadc410f4fbec430cfef70761d3de2')
 lines=[]
 for line in prior.read_text().splitlines():
  m=re.match(r'fn (actual|check_actual)(\d+)\(',line)
  if line.startswith('struct Case{') or line.startswith('fn genesis(') or (m and 1<=int(m[2])<=220):lines.append(line)
 assert len(lines)==442,len(lines)
 data='namespace kaspa.active_sequence\n'+'\n'.join(lines)+'\n'
 data+='fn fixture_prior_cases()->Vec<Case>{['+','.join('actual'+str(i)+'()' for i in range(1,221))+']}\n'
 data+='fn fixture_check_prior(row:u64,r:Receipt)->bool{\n'+''.join(f'if row=={i}{{return check_actual{i}(r)}}\n' for i in range(1,221))+'false}\n'
 (d/'state/actual-prior.blood').write_text(data)
 shutil.copyfile(H/'prefix_branch.blood',d/'state/prefix_branch.blood')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('dest',type=P.Path);p.add_argument('--blood-port',type=P.Path,required=True);p.add_argument('--accepted',type=P.Path,required=True);p.add_argument('--join',type=P.Path,required=True);p.add_argument('--partition',type=P.Path,required=True);a=p.parse_args()
 stage(a.blood_port.resolve(),a.accepted.resolve(),a.join.resolve(),a.partition.resolve(),a.dest.resolve())
