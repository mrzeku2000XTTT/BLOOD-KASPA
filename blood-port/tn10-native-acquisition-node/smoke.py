#!/usr/bin/env python3
"""Run genuine offline native subprocesses, each reads external bytes and pins.
Independent expected progress digest oracle from prior exact source fixture."""
import hashlib,json,subprocess,sys,time
from pathlib import Path
exe,fixture,scratch=map(Path,sys.argv[1:]);m=json.loads((fixture/'manifest.json').read_text());p=scratch/'native-intake-state';f=scratch/'native-fork-state'
sha=lambda x:hashlib.sha256(x).hexdigest()
pin=lambda name:m['files'][name]['sha256']
src=m['source_pins'];target=m['target'];count=0
def files(prefix):return {str(x):sha(x.read_bytes())for x in prefix.parent.glob(prefix.name+'-*')if x.is_file()}
def call(prefix,roster,*args,success=True,expected=None,roster_pin=None):
 global count
 before=files(prefix)
 z=subprocess.run([str(exe),'--offline-acquire',str(prefix),str(fixture/roster),roster_pin or pin(roster),*map(str,args)],capture_output=True,text=True,timeout=180)
 count+=1
 if success:
  assert z.returncode==0,(args,z.returncode,z.stderr,z.stdout)
  x=json.loads(z.stdout)
  assert x['genesis']==m['configured_genesis'] and x['localKnownStatusRows']==1 and x['genesisVerified']
  assert not any(x[k]for k in ['synced','currentAdmissionAllowed','currentActiveUtxo','networkStarted'])
  assert x['historicalRoutesReplayOnly'] and x['cleanShutdown']
  if x['progress']:
   assert not x['progress']['currentHistoryAuthenticated'] and not x['progress']['currentAdmissionAllowed']
   assert all(not y['transmissionAllowed']for y in x['progress']['routes'])
   a=x['dependencyContext'];assert a and not a['transmissionAllowed'] and a['currentHistoricalActivationBridgeRequired'] and not a['targetContextTokenAvailable'] and not a['completeRootedTarget'] and len(a['rootedRows'])==0
   assert not a['predecessorBodyStatusAuthenticated'] and not a['acceptedPastUtxoAuthenticated']
   report=next(v for v in m['context_reports'].values()if v['source_pin']==x['progress']['sourcePin'])
   assert a['closurePin']==report['closure_pin'] and a['configuredRootContextPin']==m['full_window_root_context_pin']
   assert a['missingDirect']==report['missing_direct'] and a['missingHigher']==report['missing_higher'] and a['declaredNonGenesisPruning']==report['declared_non_genesis_pruning']
  if args[0]=='status':assert files(prefix)==before
  if expected is not None:
   e=m['generations'][expected];q=x['progress']
   assert q['generationRevision']==expected and q['generationDigest']==e['generation'] and q['catalogDigest']==e['catalog'] and q['checkpointPin']==e['checkpoint_pin'],(q,e)
   assert q['highWater']==e['high_water']
   assert sorted([(r['route'],r['id'],r['state']=='Staged')for r in q['routes']])==sorted([(r['route'],r['id'],r['staged'])for r in e['routes']]),(q,e)
  print('PASS',prefix.name,roster,args[0],x.get('epoch'),flush=True)
  return x
 assert z.returncode==2,(args,z.returncode,z.stdout,z.stderr)
 assert files(prefix)==before,(args,'rejection mutated durable files')
 print('PASS refused unchanged',prefix.name,args[0],z.stderr.strip(),flush=True)
def filearg(name):return str(fixture/name),pin(name)
# roster is explicitly changed (new independently pinned sources delivered)
assert call(p,'initial.roster','init')['progress'] is None
call(p,'initial.roster','init',success=False)
call(p,'initial.roster','status',success=False,roster_pin='00'*32)
call(p,'initial.roster','receive',*filearg('reply7.wire'),success=False)
call(p,'initial.roster','seed',src['initial8'],target,1,400,expected=0)
call(p,'initial.roster','retire',400,success=False)
call(p,'initial.roster','body',target,*filearg('body8.bin'),expected=1)
call(p,'initial.roster','receive',*filearg('reply6.wire'),success=False)
call(p,'initial.roster','receive',*filearg('reply7.wire'),expected=2)
call(p,'initial.roster','receive',*filearg('reply7.wire'),success=False)
call(p,'initial.roster','expand',src['expanded78'],401,success=False)
call(p,'pair.roster','expand',src['expanded78'],400,success=False)
call(p,'pair.roster','expand',src['expanded78'],401,expected=3)
call(p,'initial.roster','status',success=False)
call(p,'pair.roster','status',expected=3)
call(p,'pair.roster','retire',402,expected=4)
call(p,'all.roster','receive',*filearg('reply6.wire'),expected=5)
x=call(p,'all.roster','expand',src['expanded678'],403,expected=6)
assert x['progress']['visibleHeaders']==3 and x['progress']['isolatedBodies']==3 and x['progress']['conditionalLinks']==2
call(p,'all.roster','status',expected=6)
call(p,'all.roster','recover','--prior-process-stopped',success=False)
# Valid second branch target not hard-coded in former native executable.
t=m['fork_target'];call(f,'fork.roster','init')
x=call(f,'fork.roster','seed',src['initial2'],t,2,600);assert x['progress']['highWater']==600 and len(x['progress']['routes'])==2
# Original two outstanding replies have strict same-route order.
call(f,'fork.roster','receive',*filearg('reply0.wire'),success=False)
x=call(f,'fork.roster','receive',*filearg('reply1.wire'))
assert x['dependencyContext']['nextAction']=='AwaitRoutedResponse'
call(f,'fork.roster','expand',src['expanded012'],601,success=False)
x=call(f,'fork.roster','receive',*filearg('reply0.wire'))
assert x['progress']['stagedCount']==2 and x['dependencyContext']['nextAction']=='CommitIndependentExpansion'
x=call(f,'fork.roster','expand',src['expanded012'],601)
assert x['progress']['checkpointPin']==m['fork_checkpoint'] and x['progress']['target']==t and x['progress']['visibleHeaders']==3
assert x['progress']['isolatedBodies']==2 and x['progress']['conditionalLinks']==0
assert call(f,'fork.roster','status')['progress']==x['progress']
# Corrupt independently SHA-matching outer bytes cannot bypass inner hash.
corrupt=bytearray((fixture/'initial.roster').read_bytes());corrupt[-1]^=1
(fixture/'bad.roster').write_bytes(corrupt)
call(p,'bad.roster','status',success=False,roster_pin=sha(corrupt))
wrong=(fixture/'reply7.wire').read_bytes();(fixture/'wrong.wire').write_bytes(wrong)
call(p,'all.roster','receive',str(fixture/'wrong.wire'),'00'*32,success=False)
# Interrupt a genuine new seed after the durable startup marker opens.
# No file tampering to simulate an unclean exit. Actual process can be
# killed at any durable evidence boundary; explicit recovery must bind
# either the original genesis-only or exact initial admitted-evidence generation.
k=scratch/'native-interrupted-state'
call(k,'initial.roster','init')
command=[str(exe),'--offline-acquire',str(k),str(fixture/'initial.roster'),pin('initial.roster'),'seed',src['initial8'],target,'1','400']
proc=subprocess.Popen(command,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
marker=Path(str(k)+'-lifecycle')
deadline=time.monotonic()+180;interrupted=False
try:
 while time.monotonic()<deadline and proc.poll() is None:
  try:raw=marker.read_bytes()
  except FileNotFoundError:raw=b''
  if len(raw)==388 and raw[:8]==b'KBNODE01' and raw[9]==0:
   proc.kill();interrupted=True;break
  time.sleep(.001)
 out,err=proc.communicate(timeout=10)
finally:
 if proc.poll() is None:proc.kill();proc.wait()
assert interrupted and proc.returncode==-9,(proc.returncode,out,err)
print('PASS real acquisition process SIGKILL at open lifecycle marker',flush=True);count+=1
call(k,'initial.roster','seed',src['initial8'],target,1,400,success=False)
r=call(k,'initial.roster','recover','--prior-process-stopped')
if r['progress']:assert r['progress']['generationDigest']==m['generations'][0]['generation']
else:assert call(k,'initial.roster','seed',src['initial8'],target,1,400,expected=0)['progress']['generationRevision']==0
call(k,'initial.roster','status',expected=0)
print(f'PASS {count} real native subprocess checks, both original current captures preserved, no admission')
