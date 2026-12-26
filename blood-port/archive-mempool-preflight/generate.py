#!/usr/bin/env python3
"""Exact original admission preflight and independent bounded fixture oracle."""
import argparse,copy,gzip,hashlib,itertools,json,os,re,runpy,struct,subprocess
from pathlib import Path
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent;OLD=P/'archive-orphan-population-policy';PROM=P/'archive-orphan-promotion'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for z,h in [(OLD,'8976966426e1e42c21fd8678cff768f6fabff06f8824dff2ad35bf1dd6a49088'),(PROM,'cc3a9b6650764b661e1fa659737efe3d855778d48ad8413bd60937c4857e863a')]:
 assert sha(z/'SOURCE-SHA256.txt')==h
 for l in(z/'SOURCE-SHA256.txt').read_text().splitlines():
  h,n=l.split('  ');assert sha(z/n)==h,n
prev=runpy.run_path(str(OLD/'generate.py'),run_name='preflight_original_population')
ref={**prev['ref'],
'consensus/src/consensus/mod.rs':'4ac6d5b83a335dec49071886130e4abc01b4558fd64ac71449a0262b0403814d',
'consensus/core/src/mass/mod.rs':'044a6922ac8b3638ef720e90228323c578cad3a7236537513da8a9a423452718',
'consensus/core/src/mass/units.rs':'5880e8edea9d193989cad7bb6d1497f05f504b8748713b2aefb78fc327e31098',
'consensus/core/src/tx.rs':'23a2a831a1670505927bf660ac12d8bd76d240903bce5605fb0dc8454237c695',
'crypto/txscript/src/opcodes/mod.rs':'d69e5a00dbc0a27f07c244bc986eeb22069492b6f8151aa2847447ad4ed00ad4',
'crypto/txscript/src/lib.rs':'365a6f05b7cfe747f6003774591f02c6dfeec9f91456931d2226edf04012ae41',
'mining/src/mempool/check_transaction_limits.rs':'bcad67ea88cc85a9559e6d9fb5775b44189084795adcc368b3d8128e662a9c7e',
'mining/src/mempool/check_transaction_standard.rs':'9de15e3df1d932520c3051712c0a0cbcd66fd734b4727e82f7722d996656e571',
'crypto/txscript/src/script_class.rs':'7199dfe439441e3c25cabc25b73d0afe065122828ea2bb864257a4cb49bd9b66',
}
hx=prev['hx'];out=prev['out'];slot=prev['slot'];enc=prev['enc'];provisional=prev['provisional'];hid=prev['hid'];ids=prev['ids'];pt=prev['pt'];bo=prev['bo'];bs=prev['bs'];bc=prev['bc']
pk=out(300,script='20'+'01'*32+'ac');ecdsa=out(301,script='21'+'02'*33+'ab');p2sh=out(302,script='aa20'+'03'*32+'87')
bits=lambda x:struct.unpack('<Q',struct.pack('<d',x))[0]
def tx(i,ins,outs=None,slots=None,coinbase=False,version=0,gas=0,payload=0,sizes=None,commits=None):
 c=prev['c'](i,ins,outs=outs,slots=slots,high=True)
 if outs is not None:c['outputs']=outs
 return dict(candidate=c,coinbase=coinbase,version=version,gas=gas,payload=payload,sizes=sizes if sizes is not None else[66]*len(ins),commits=commits if commits is not None else[('Sigops',1)]*len(ins))
def owner(i,ins,outs=None,fee=3,mass=100,slots=None):
 c=prev['c'](i,ins,outs=outs or [pk],slots=slots or[slot(pk)]*len(ins),high=True)
 return dict(producer=c,fee=fee,mass=mass)
def limits(inputs=1000,outputs=1000,gas=10**9,compute=500000,transient=1000000,strict=True):
 return dict(inputs=inputs,outputs=outputs,gas=gas,compute=compute,transient=transient,accept_non_standard=not strict)
def q(name,t,main=(),orphans=(),accepted=(),l=None,policy='Allowed',archive=None,raw=None):
 return dict(name=name,tx=t,main=list(main),orphans=list(orphans),accepted=list(accepted),limits=l or limits(),policy=policy,archive=archive,raw=raw)
def standard(o):
 s=bytes.fromhex(o['script'])
 return o['version']==0 and (len(s)==34 and s[0]==32 and s[-1]==0xac or len(s)==35 and (s[0]==33 and s[-1]==0xab or s[:2]==bytes([0xaa,32])and s[-1]==0x87))
def calc(t):
 c=t['candidate'];size=94+t['payload']+sum(52+n+(2 if t['version']>=1 else 0)for n in t['sizes'])+sum(18+len(bytes.fromhex(o['script']))+(34 if o['covenant']else 0)for o in c['outputs'])
 compute=size+10*sum(2+len(bytes.fromhex(o['script']))for o in c['outputs'])+sum(n*(1000 if k=='Sigops'else 100)for k,n in t['commits'])
 return [size,compute,size*4]
def oracle(q):
 t=q['tx'];c=copy.deepcopy(t['candidate']);l=q['limits'];id=c['id'];main={x['producer']['id']:x for x in q['main']}
 z=dict(status='Pass',bad_index=None,mass=None,threshold=None,failed_owner=None,conflicts=[],returned=None)
 def stop(s,i=None):z.update(status=s,bad_index=i);return z
 if t['coinbase']:return stop('Coinbase')
 if id in q['accepted']:return stop('AlreadyAccepted')
 if id in main:return stop('Duplicate')
 if len(c['inputs'])>l['inputs']:return stop('TooManyInputs')
 if len(c['outputs'])>l['outputs']:return stop('TooManyOutputs')
 for i,(k,n) in enumerate(t['commits']):
  if t['version']>=1 and k=='Sigops':return stop('SigopsInV1',i)
  if t['version']==0 and k=='Budget':return stop('BudgetInV0',i)
 z['mass']=calc(t)
 if t['gas']>l['gas']:return stop('GasLimit')
 if z['mass'][1]>l['compute']:return stop('ComputeLimit')
 if z['mass'][2]>l['transient']:return stop('TransientLimit')
 if not l['accept_non_standard']:
  for i,o in enumerate(c['outputs']):
   if o['version']>0:return stop('ScriptVersion',i)
   if not standard(o):return stop('ScriptClass',i)
 seen=set()
 for p in c['inputs']:
  for id,o in main.items():
   if id not in seen and tuple(p)in map(tuple,o['producer']['inputs']):
    seen.add(id);rate=None if o['fee']is None or o['mass']is None else bits(float(o['fee'])/float(o['mass']))
    z['conflicts'].append(dict(point=p,owner=id,rate=rate));break
 cf=z['conflicts'];pol=q['policy']
 if pol=='Forbidden'and cf:z['failed_owner']=cf[0]['owner'];return stop('RbfForbidden')
 if pol=='Mandatory':
  if not cf:return stop('RbfNoOwner')
  if len(cf)>1:return stop('RbfTooManyOwners')
 if cf:
  for f in cf:
   if f['rate']is None:z['failed_owner']=f['owner'];return stop('RbfMissingRate')
  z['threshold']=max(f['rate']for f in cf)
 for i,(k,ind)in enumerate(c['inputs']):
  if k in main:
   if ind>=len(main[k]['producer']['outputs']):return stop('ImpossibleOutpoint',i)
   c['slots'][i]=provisional(main[k]['producer']['outputs'][ind])
 z['returned']=c
 return z
def line(q,z):
 # Original Err loses population index and any prior computed threshold;
 # Blood exposes those as local diagnostics, not returned mutated tx.
 return '|'.join([q['name'],z['status'],''if z['bad_index']is None or z['status']=='ImpossibleOutpoint'else str(z['bad_index']),z['failed_owner']or'',(':'.join(map(str,z['mass']))if z['mass']else''),str(z['threshold'])if z['status']=='Pass'and z['threshold']is not None else'', ';'.join(enc(s)for s in z['returned']['slots'])if z['returned']is not None else''])
def extract(p,n):
 s=(R/p).read_text();m=re.search(r'^\s*(?:pub(?:\([^\n]*?\))? )?(?:const )?fn '+n+r'\(',s,re.M);assert m,(p,n)
 i=s.index('{',m.start())+1;depth=1
 while depth:depth+=(s[i]=='{')-(s[i]=='}');i+=1
 return s[m.start():i].strip().replace('pub(super) fn','pub(crate) fn',1)
def stage_ref(qs):
 files=prev['stage_ref']([]);m=files['main.rs']
 m=m.replace('struct Input{previous_outpoint:TransactionOutpoint}','struct Input{previous_outpoint:TransactionOutpoint,signature_script:SigScript,compute_commit:ComputeCommit}')
 m=m.replace('Input{previous_outpoint:TransactionOutpoint::new(id(h),j)}','Input{previous_outpoint:TransactionOutpoint::new(id(h),j),signature_script:SigScript(66),compute_commit:ComputeCommit::Sigops(1)}')
 m=m.replace('struct Tx{id:TransactionId,inputs:Vec<Input>,outputs:Vec<Output>}','struct Tx{id:TransactionId,inputs:Vec<Input>,outputs:Vec<Output>,version:u16,gas:u64,payload:SigScript,coinbase:bool}')
 m=m.replace('impl Tx{fn id(&self)->TransactionId{self.id}}','impl Tx{fn id(&self)->TransactionId{self.id}fn is_coinbase(&self)->bool{self.coinbase}}')
 m=m.replace('covenant:None};outputs]}),rate_present','covenant:None};outputs],version:0,gas:0,payload:SigScript(0),coinbase:false}),rate_present')
 m=m.replace('struct Mass(u64);','struct Mass{compute_mass:u64,transient_mass:u64}').replace('impl Mass{fn normalized_max(&self,_:&())->u64{self.0}}','impl Mass{fn new(compute_mass:u64,transient_mass:u64)->Self{Self{compute_mass,transient_mass}}fn normalized_max(&self,_:&())->u64{self.compute_mass.max(self.transient_mass/2+self.transient_mass%2)}}').replace('Some(Mass(mass))','Some(Mass::new(mass,0))')
 m=m.replace('RejectDoubleSpendInMempool(TransactionOutpoint,TransactionId)\n}','RejectDoubleSpendInMempool(TransactionOutpoint,TransactionId),RejectCoinbase(TransactionId),MassPrecheck(TxRuleError),RejectGas(TransactionId,u64,u64),RejectComputeMass(TransactionId,u64,u64),RejectTransientMass(TransactionId,u64,u64),NonStandard(NonStandardError),RejectImpossibleOutpoint\n}')
 m=m.replace('struct Config{','struct Config{block_lane_limits:BlockLaneLimits,mempool_block_mass_limits:BlockMassLimits,accept_non_standard:bool,',1).replace('->Config{Config{','->Config{Config{block_lane_limits:BlockLaneLimits{gas_per_lane:1000000000},mempool_block_mass_limits:BlockMassLimits{compute:500000,transient:1000000,storage:500000},accept_non_standard:false,',1)
 # Prior Eq bounds for fixture error enums.
 m=m.replace('#[derive(Debug,PartialEq)]\nenum RuleError','#[derive(Debug,PartialEq)]\nenum RuleError')
 files['main.rs']=m
 files['reference_population.rs']=files['reference_population.rs'].replace('include!("population_cases.rs");','include!("reference_preflight.rs");')
 files.pop('population_cases.rs',None)
 files['reference_preflight.rs']=(H/'reference_preflight.rs').read_text().replace('#[derive(Clone,Copy,Debug)]','#[derive(Clone,Copy,Debug,PartialEq)]')
 methods=[]
 for typ,p,ns in [
 ('Mempool','mining/src/mempool/validate_and_insert_transaction.rs',['pre_validate_and_populate_transaction','validate_transaction_std_in_isolation']),
 ('Mempool','mining/src/mempool/check_transaction_limits.rs',['validate_transaction_limits_in_isolation']),
 ('Mempool','mining/src/mempool/check_transaction_standard.rs',['check_transaction_standard_in_isolation']),
 ('ConsensusMass','consensus/src/consensus/mod.rs',['validate_transaction_for_non_contextual_masses','calculate_transaction_non_contextual_masses']),
 ('MassCalculator','consensus/core/src/mass/mod.rs',['calc_non_contextual_masses']),
 ('ScriptClass','crypto/txscript/src/script_class.rs',['from_script','is_pay_to_pubkey','is_pay_to_pubkey_ecdsa','is_pay_to_script_hash'])]:
  methods.append('impl '+typ+'{\n'+'\n'.join(extract(p,n)for n in ns)+'\n}')
 methods += [extract('consensus/core/src/mass/mod.rs',n)for n in ('transaction_estimated_serialized_size','transaction_input_estimated_serialized_size','outpoint_estimated_serialized_size','transaction_output_estimated_serialized_size')]
 files['preflight_methods.rs']='\n'.join(methods)+'\n'
 v=['fn main(){']
 for q in qs:
  t=q['tx'];c=t['candidate'];l=q['limits']
  mm=','.join(prev['rst_candidate'](x['producer'])for x in q['main'])
  oo=','.join('pc("'+i+'", vec![("'+hx(249)+'",0)],vec![output(100,0,vec![0x51],None)],vec![None],false)'for i in q['orphans'])
  aa=','.join(f'("{i}",0)'for i in q['accepted'])
  v+=[f'let mut cfg=config([86400,60,60000,60,10,120,10,10000],500,64,64000000000,500000);cfg.block_lane_limits.gas_per_lane={l["gas"]};cfg.mempool_block_mass_limits.compute={l["compute"]};cfg.mempool_block_mass_limits.transient={l["transient"]};cfg.accept_non_standard={str(l["accept_non_standard"]).lower()};let (t,o,a)=pools(cfg,vec![{mm}],vec![{oo}],vec![{aa}],[0;5]);let mut m=Mempool{{config:cfg,transaction_pool:t,orphan_pool:o,accepted_transactions:a}};']
  for x in q['main']:
   k=x['producer']['id'];fee=x['fee'];mass=x['mass'];v+=[f'let p=m.transaction_pool.all_transactions.get_mut(&id("{k}")).unwrap();p.mtx.fee={fee or 0};p.mtx.mass={mass or 1};p.mtx.rate_present={str(fee is not None and mass is not None).lower()};']
  targs='"'+c['id']+'",vec!['+','.join(f'("{k}",{j})'for k,j in c['inputs'])+'],vec!['+','.join(prev['rst_out'](o)for o in c['outputs'])+'],vec!['+','.join(prev['rst_slot'](s)for s in c['slots'])+f'],{str(t["coinbase"]).lower()},{t["version"]},{t["gas"]},{t["payload"]},vec!'+str(t['sizes'])+',vec!['+','.join(f'ComputeCommit::{k}({n})'for k,n in t['commits'])+']'
  v+=[f'run_pre("{q["name"]}",&m,pretx({targs}),RbfPolicy::{q["policy"]},{l["inputs"]},{l["outputs"]});']
 v+=['}'];files['preflight_cases.rs']='\n'.join(v)+'\n'
 return files
def cases(a):
 p=owner(1,[(100,0)],outs=[pk,ecdsa],fee=50,mass=1000);w=owner(2,[(101,0)],fee=100,mass=1000)
 xs=[]
 xs+=[q('coinbase_precedes_accepted_duplicate_and_mass',tx(1,[(102,0)],outs=[pk],coinbase=True,version=1),[p],accepted=[hx(1)]),
 q('accepted_precedes_duplicate_and_bad_commit',tx(1,[(102,0)],outs=[pk],version=1),[p],accepted=[hx(1)]),
 q('duplicate_precedes_bad_commit',tx(1,[(102,0)],outs=[pk],version=1),[p]),
 q('orphan_duplicate_not_preflight_duplicate',tx(5,[(102,0)],outs=[pk]),orphans=[hx(5)]),
 q('count_input_before_output_and_commit',tx(5,[(100,0),(101,0)],outs=[pk,ecdsa],version=1),l=limits(inputs=1,outputs=1)),
 q('count_output_before_commit',tx(5,[(100,0)],outs=[pk,ecdsa],version=1),l=limits(outputs=1)),
 q('sigops_in_v1_first_bad_index',tx(5,[(100,0),(101,0)],outs=[pk],version=1,commits=[('Budget',2),('Sigops',1)])),
 q('budget_in_v0',tx(5,[(100,0)],outs=[pk],commits=[('Budget',1)])),
 q('gas_first_even_when_nonstandard',tx(5,[(100,0)],outs=[out(1)],gas=2),[p],l=limits(gas=1,compute=1,transient=1,strict=False),policy='Forbidden'),
 q('compute_before_transient',tx(5,[(100,0)],outs=[out(1)]),l=limits(compute=1,transient=1)),
 q('transient_even_when_nonstandard',tx(5,[(100,0)],outs=[pk]),l=limits(transient=1,strict=False)),
 q('exact_noncontextual_boundary',tx(5,[(102,0)],outs=[pk,ecdsa,p2sh])),
 q('strict_version_before_class',tx(5,[(100,0)],outs=[out(3,1,'51')]),[p],policy='Forbidden'),
 q('strict_class_before_rbf',tx(5,[(100,0)],outs=[pk,out(4)],version=0),[p],policy='Forbidden'),
 q('permissive_standard_bypass_then_rbf',tx(5,[(100,0)],outs=[out(4)]),[p],l=limits(strict=False),policy='Forbidden'),
 q('forbidden_before_impossible_population',tx(5,[(100,0),(1,9)],outs=[pk]),[p],policy='Forbidden'),
 q('mandatory_no_owner_before_population',tx(5,[(1,9)],outs=[pk]),[p],policy='Mandatory'),
 q('mandatory_two_owners_before_population',tx(5,[(101,0),(100,0),(1,9)],outs=[pk]),[p,w],policy='Mandatory'),
 q('allowed_max_threshold_and_partial_population',tx(5,[(101,0),(100,0),(1,1),(99,0)],outs=[pk],slots=[None,None,None,slot(out(999))]),[p,w]),
 q('missing_owner_rate_before_population',tx(5,[(101,0),(100,0),(1,9)],outs=[pk]),[p,owner(2,[(101,0)],fee=None,mass=1000)]),
 q('mandatory_single_owner_threshold',tx(5,[(100,0)],outs=[pk]),[p],policy='Mandatory'),
 q('impossible_parent_after_rbf_success',tx(5,[(100,0),(1,9)],outs=[pk]),[p]),
 q('existing_slot_overwritten_and_unknown_preserved',tx(5,[(1,1),(99,0)],outs=[pk],slots=[slot(out(111)),slot(out(222))]),[p]),
 q('zero_outputs_no_inputs_pass_preflight_only',tx(5,[],outs=[])),
 q('zero_value_duplicate_inputs_future_version_narrow_mass_only',tx(5,[(100,0),(100,0)],outs=[out(0,script=pk['script'])],version=2,commits=[('Budget',4),('Budget',5)]))]
 ex=xs[11];m=calc(ex['tx']);ex['limits']=limits(compute=m[1],transient=m[2])
 xs += [q('v1_covenant_and_payload_mass',tx(5,[(100,0)],outs=[dict(pk,covenant=hx(50))],version=1,gas=10,payload=20,commits=[('Budget',123)])),
 q('distinct_outpoints_same_owner_deduplicated',tx(5,[(100,0),(101,0)],outs=[pk]),[owner(1,[(100,0),(101,0)],fee=7,mass=2036)],policy='Mandatory')]
 def arc(r,side,owner=False):
  z=a['candidates'][str(r)];s=z.get(side+'_spend')or z.get('old_spend')or z.get('new_spend');assert s
  if owner:
   u=z[side+'_input'];assert u;sl=dict(output=out(u['value'],u['version'],u['script']),daa=u['daa'],coinbase=u['coinbase'],kind='RootedArchive')
  # Input slots are intentionally empty in pending original preflight.
  c=dict(id=z['id'],inputs=[z['point']],outputs=[out(y['value'],y['version'],y['script'])for y in s['add']],slots=[sl if owner else None],high=True)
  if owner:return dict(producer=c,fee=s['fee'],mass=max(s['storage'],s['compute'],(s['transient']+1)//2))
  return dict(candidate=c,coinbase=False,version=0,gas=0,payload=0,sizes=[66],commits=[('Sigops',1)])
 def aq(name,r,side,main=(),orph=(),cache=(),pol='Allowed',strict=False):
  return q(name,arc(r,side),[arc(i,side,True)for i in main],[a['candidates'][str(i)]['id']for i in orph],[a['candidates'][str(i)]['id']for i in cache],l=limits(strict=strict),policy=pol,archive=688 if side=='old'else 691,raw=a['candidates'][str(r)]['raw'])
 cb=a['candidates']['688cb'];xs +=[q('archive_actual_coinbase_rejected',cb['preflight'],archive=688,raw=cb['raw'])]
 xs += [aq('archive_original_687_empty',687,'old'),aq('archive_original_687_strict_fee_later',687,'old',strict=True),
 aq('archive_689_duplicate',689,'old',main=[689]),aq('archive_694_orphan_duplicate_not_yet',694,'old',orph=[694]),
 aq('archive_694_provisional_parent',694,'old',main=[689]),aq('archive_691_immature_later',691,'old'),
 aq('archive_distinct_mandatory_no_owner',687,'old',main=[689],pol='Mandatory'),
 aq('archive_689_already_accepted',689,'new',cache=[688,690,687,689]),aq('archive_694_rooted',694,'new',cache=[688,690,687,689]),
 aq('archive_691_own_body_unaccepted',691,'new',cache=[688,690,687,689])]
 return xs
def btx(t):
 return 'PreflightTx{candidate:'+bc(t['candidate'])+',coinbase:'+str(t['coinbase']).lower()+f',version:{t["version"]},gas:{t["gas"]},payload_bytes:{t["payload"]},signature_sizes:['+','.join(map(str,t['sizes']))+'],commits:['+','.join('.'+k+'('+str(n)+')'for k,n in t['commits'])+']}'
def opt(n):return '.None'if n is None else f'.Some({n})'
def bowner(x):return 'PreflightOwner{producer:'+bc(x['producer'])+',fee:'+opt(x['fee'])+',normalized_mass:'+opt(x['mass'])+'}'
def blim(l):return 'PreflightLimits{'+','.join(k+':'+str(v).lower()for k,v in l.items())+'}'
def assertions(x,z,expr):
 scope='Archive'if x['archive']else'Control';v=[' let r='+expr,' assert r.scope==PreflightScope.'+scope+'&&!r.current_admission&&r.id=='+hid(x['tx']['candidate']['id'])+'&&r.status==PreflightStatus.'+z['status']+'&&r.bad_index=='+opt(z['bad_index'])]
 v+=[' assert r.calculated=='+str(z['mass']is not None).lower()+'&&r.estimated=='+opt(z['mass'][0]if z['mass']else None)+'&&r.compute=='+opt(z['mass'][1]if z['mass']else None)+'&&r.transient=='+opt(z['mass'][2]if z['mass']else None),
 ' assert r.threshold.is_none()'if z['threshold']is None else ' assert std.f64.to_bits(r.threshold.unwrap_or(-1.0))=='+str(z['threshold'])+'u64',
 ' assert r.failed_owner=='+('.Some('+hid(z['failed_owner'])+')'if z['failed_owner']else'.None')+f'&&r.conflicts.len()=={len(z["conflicts"])}']
 for i,c in enumerate(z['conflicts']):
  v+=[' assert r.conflicts['+str(i)+'].owner=='+hid(c['owner'])+'&&r.conflicts['+str(i)+'].point=='+pt(c['point']),
  f' assert r.conflicts[{i}].rate.is_none()'if c['rate']is None else f' assert std.f64.to_bits(r.conflicts[{i}].rate.unwrap_or(-1.0))=={c["rate"]}u64']
 if z['returned']is None:v+=[' assert r.returned.is_none()&&!r.requires_consensus_validation']
 else:v+=[' let .Some(p)=r.returned else{assert false;return};assert r.requires_consensus_validation&&pf_test_candidate(p,'+bc(z['returned'])+')']
 return v
def test_source(qs,a):
 t=['namespace kaspa.mempool_validation','priv fn pf_test_candidate(a:PopCandidate,b:PopCandidate)->bool{if a.id!=b.id||a.inputs!=b.inputs||a.outputs.len()!=b.outputs.len()||a.slots.len()!=b.slots.len(){return false};for i in 0..a.outputs.len(){if !pop_output_eq(a.outputs[i],b.outputs[i]){return false}};for i in 0..a.slots.len(){if a.slots[i] is .Some(x){let .Some(y)=b.slots[i] else{return false};if x.point!=y.point||x.kind!=y.kind||x.daa!=y.daa||x.coinbase!=y.coinbase||!pop_output_eq(x.output,y.output){return false}}else if b.slots[i].is_some(){return false}};true}',
 'test "vm original admission preflight order controls" {']
 for x in qs:
  if x['archive']:continue
  t+=[' let .Ok(r)=review_control_preflight('+btx(x['tx'])+',['+','.join(bowner(z)for z in x['main'])+'],'+ids(x['orphans'])+','+ids(x['accepted'])+','+blim(x['limits'])+',Rbf.'+x['policy']+') else{assert false;return}']
  t+=assertions(x,x['expected'],'r')
 t+=['}','test "native actual original admission preflight rooted distinctions" {',
 ' let .Ok(b)=kaspa.historical_indexed.bind_source(.Custom450,ab688(),seed688()) else{assert false;return}',
 ' let .Ok(s)=kaspa.utxo_availability.from_archive(b) else{assert false;return}',
 ' let .Ok(base)=open_promotion(b,s,permissive_policy()) else{assert false;return}',
 ' let .Ok(strict)=open_promotion(b,s,strict_policy()) else{assert false;return}']
 for r in (687,689,691,694,'688cb'):t+=[' let raw'+str(r)+':Vec<u8>='+hid(a['candidates'][str(r)]['raw'])]
 t+=[' assert ab688().body[0]==raw688cb']
 t+=[' let .Ok(parent)=observe_promotion(base,raw689) else{assert false;return}',
 ' let .Ok(orphan)=observe_promotion(base,raw694) else{assert false;return}',
 ' let .Ok(step)=accept_promotion_child(base,[ab690(),ab687(),ab689()],ab691()) else{assert false;return}',
 ' let next=promotion_next(step)']
 for x in qs:
  if not x['archive']:continue
  matches=[k for k,z in a['candidates'].items()if z['raw']==x['raw']];assert len(matches)==1;r=matches[0]
  model='next'if x['archive']==691 else'parent'if x['main']else'orphan'if x['orphans']else'strict'if not x['limits']['accept_non_standard']else'base'
  t+=[' let .Ok(v)=review_archive_preflight('+model+',raw'+r+',Rbf.'+x['policy']+') else{assert false;return}',
  ' assert v.row=='+str(x['archive'])+'&&v.root=='+hid(a['old_root']if x['archive']==688 else a['new_root'])+'&&v.full_hash=='+hid(a['candidates'][r]['full'])+'&&!v.current_admission']
  t+=assertions(x,x['expected'],'v.original')
  st=x['expected']['status']
  if st!='Pass':t+=[' assert v.rank.is_none()&&!v.signature_verified&&v.authenticated_inputs==0&&v.rooted_rule.is_none()&&v.consensus_isolation.is_none()']
  else:
   rule={'archive_original_687_strict_fee_later':'RejectInsufficientComputeFee(1,162400)','archive_694_orphan_duplicate_not_yet':'MissingAvailability','archive_694_provisional_parent':'AwaitingParentContext','archive_691_immature_later':'CoinbaseMaturity'}.get(x['name'])
   if rule:
    t+=[' assert v.rooted_rule==.Some(Rule.'+rule+')&&v.rank.is_none()&&!v.signature_verified&&v.consensus_isolation.is_none()&&v.authenticated_inputs=='+str(0 if r=='694'else 1)]
   else:
    sp=a['candidates'][r]['old_spend'if x['archive']==688 else'new_spend'];mass=max(sp['storage'],sp['compute'],sp['transient']//2)
    t+=[' assert v.rooted_rule.is_none()&&v.consensus_isolation.is_none()&&v.signature_verified&&v.authenticated_inputs==1',
    ' let .Some(rank)=v.rank else{assert false;return};assert rank.id=='+hid(a['candidates'][r]['id'])+f'&&rank.fee=={sp["fee"]}&&rank.mass=={mass}']
 t+=[' let bad=raw689.clone();bad[55]=bad[55]^1u8;let .Ok(v)=review_archive_preflight(parent,bad,.Allowed) else{assert false;return}',
 ' assert v.original.status==PreflightStatus.Duplicate&&v.full_hash!='+hid(a['candidates']['689']['full'])+'&&!v.original.calculated&&!v.signature_verified',
 ' let .Ok(v)=review_archive_preflight(next,bad,.Allowed) else{assert false;return};assert v.original.status==PreflightStatus.AlreadyAccepted&&!v.original.calculated&&!v.signature_verified',
 ' let .Ok(v)=review_archive_preflight(base,bad,.Allowed) else{assert false;return};assert v.original.status==PreflightStatus.Pass&&v.original.requires_consensus_validation&&v.rooted_rule==.Some(Rule.InvalidSignature(0))&&!v.signature_verified&&v.authenticated_inputs==1',
 '}']
 return '\n'.join(t)+'\n'
def main():
 p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');p.add_argument('--rerun-rust',action='store_true');o=p.parse_args()
 for n,h in ref.items():assert sha(R/n)==h,n
 a=json.loads((PROM/'promotion-oracle.json').read_text())
 archive=R/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz'
 assert sha(archive)==a['archive_sha256']
 with gzip.open(archive,'rt')as f:block=json.loads(next(itertools.islice(f,689,690)))
 assert block['header']['daaScore']==686
 v=block['transactions'][0];assert v['subnetworkId']=='01'+'00'*19 and v['inputs']==[]
 src=runpy.run_path(str(P/'historical-indexed-state-replay/generate_vectors.py'),run_name='preflight_actual_coinbase')
 raw=src['full'](v).hex();tid=src['tid'](v).hex();full=src['txhash'](v).hex()
 outs=[out(o['value'],int.from_bytes(bytes.fromhex(o['scriptPublicKey'])[:2],'little'),o['scriptPublicKey'][4:])for o in v['outputs']]
 c=dict(id=tid,inputs=[],outputs=outs,slots=[],high=True)
 a['candidates']['688cb']=dict(raw=raw,id=tid,full=full,preflight=dict(candidate=c,coinbase=True,version=v['version'],gas=v['gas'],payload=len(bytes.fromhex(v['payload'])),sizes=[],commits=[]))
 qs=cases(a);want=[]
 for x in qs:x['expected']=oracle(x);want.append(line(x,x['expected']))
 fs=stage_ref(qs);hashes={n:hashlib.sha256(v.encode()).hexdigest()for n,v in fs.items()}
 if o.check and not o.rerun_rust:old=json.loads((H/'preflight-oracle.json').read_text());native=old['rust_lines'];ver=old['rustc']
 else:native,ver=prev['rust_run'](fs)
 assert len(native)==len(want)
 for got,exp in zip(native,want):assert got==exp,(got,exp)
 data=dict(scope='exact original pre-validation method; no full acceptance or live updates',reference_sha256=ref,reference_stage_hashes=hashes,prior_promotion_sha256=sha(PROM/'promotion-oracle.json'),rustc=ver,cases=qs,rust_lines=native)
 for n,v in [('preflight-oracle.json',json.dumps(data,indent=2,sort_keys=True)+'\n'),('preflight_tests.blood',test_source(qs,a))]:
  p=H/n
  if o.check:assert p.read_text()==v,n
  else:p.write_text(v)
 print('verified',len(qs),'actual original Rust and independent oracle cases; fresh Rust',not o.check or o.rerun_rust)
if __name__=='__main__':main()
