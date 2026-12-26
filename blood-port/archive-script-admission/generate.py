"""Independent original contextual arithmetic cases, actual public archive rows
plus synthetic precedence. Archive proof itself is checked by native Blood.
"""
import hashlib,json,gzip,sys
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[1]
P=H.parent/'historical-transaction-acceptance/source-receipt.json'
assert hashlib.sha256(P.read_bytes()).hexdigest()=='a42daad4162ddc7463aee2c394d9536e7d2db301eff3ed28bec1a445f8572c2d'
prior=json.loads(P.read_text());M=(1<<64)-1;MAX=2900000000000000000;D=1<<63
rows=[]
def mass(ins,outs,param):
 p=lambda x:(63+x['script_len']+32*x['covenant']+99)//100
 ip=sum(map(p,ins));op=sum(map(p,outs))
 ho=sum(param*p(x)**2//x['amount'] for x in outs)
 hi=sum(param*p(x)**2//x['amount'] for x in ins) if op==1 or ip==1 or op==ip==2 else ip*(param//max(1,sum(x['amount'] for x in ins)//ip))
 return max(0,ho-hi)
def calc(ins,outs,pov,maturity,param,committed):
 for i,x in enumerate(ins):
  if x['coinbase'] and pov-x['daa']<maturity:return dict(status='IMMATURE',index=i)
 tin=0
 for x in ins:
  if tin+x['amount']>M:return dict(status='INPUT_OVERFLOW')
  tin+=x['amount']
  if tin>MAX:return dict(status='INPUT_TOO_HIGH')
 tout=sum(x['amount'] for x in outs)
 if tout>tin:return dict(status='SPEND_TOO_HIGH',total_out=tout,total_in=tin)
 m=mass(ins,outs,param)
 if m!=committed:return dict(status='WRONG_MASS',calculated=m,committed=committed)
 for i,x in enumerate(ins):
  if not x['sequence']&D and x['daa']+(x['sequence']&0xffffffff)-1>=pov:return dict(status='SEQUENCE',index=i)
 return dict(status='OK',fee=tin-tout,storage=m)
def I(v=10000000000,daa=0,cb=False,seq=M,ln=1,cov=False):
 return dict(amount=v,daa=daa,coinbase=cb,sequence=seq,script_len=ln,covenant=cov)
def O(v=9000000000,ln=1,cov=False):return dict(amount=v,script_len=ln,covenant=cov)
def add(name,ins,outs,pov=10000,maturity=1000,param=10**12,commit=None,origin='synthetic'):
 if commit is None:commit=mass(ins,outs,param)
 rows.append(dict(name=name,inputs=ins,outputs=outs,pov=pov,maturity=maturity,param=param,committed=commit,origin=origin,result=calc(ins,outs,pov,maturity,param,commit)))
for corpus,path,source in [('Custom450','goref_custom_pruning_depth',212),('Goref1060','goref-1060-tx-265-blocks',207)]:
 p=R/'testing/integration/testdata/dags_for_json_tests'/path/'blocks.json.gz';assert hashlib.sha256(p.read_bytes()).hexdigest()==prior[corpus]['archive_sha256']
 with gzip.open(p,'rt') as f:
  conf=json.loads(next(f));blocks=[json.loads(next(f)) for _ in range(max(source,214 if corpus=='Custom450' else 210)+1)]
 target=prior[corpus]['targets'][str(source)]
 assert blocks[source]['header']['utxoCommitment']==target['root'];assert conf['blockrate']['coinbase_maturity']==200 and conf['storage_mass_parameter']==10000
 for s in target['own']:
  tx=blocks[source]['transactions'][s['ordinal']];old=s['spent'];i=tx['inputs'][0]
  assert i['previousOutpoint']=={'transactionId':old['id'],'index':old['index']}
  oo=blocks[old['creator']]['transactions'][0]['outputs'][old['index']]
  assert oo['value']==old['value'] and oo['scriptPublicKey'][4:]==old['script'] and len(bytes.fromhex(i['signatureScript']))==66
  ins=[I(old['value'],old['daa'],old['coinbase'],i['sequence'],len(bytes.fromhex(old['script'])))]
  outs=[O(x['value'],len(bytes.fromhex(x['scriptPublicKey'][4:])),x['covenant'] is not None) for x in tx['outputs']]
  add(corpus+'_'+str(source)+'_ordinal_'+str(s['ordinal']),ins,outs,blocks[source]['header']['daaScore'],200,10000,tx['storageMass'],'original public signed archive numeric context')
  assert rows[-1]['result']==dict(status='OK',fee=s['fee'],storage=s['storage'])
  if corpus=='Custom450':
   pov=blocks[214]['header']['daaScore'];add('Custom450_212_accepted_child214',ins,outs,pov,200,10000,tx['storageMass'],'actual original child acceptance numeric context')
   assert rows[-1]['result']==dict(status='OK',fee=s['fee'],storage=s['storage'])
add('current_one_input_fee_mass',[I()],[O()])
add('current_maturity_boundary',[I(daa=9000,cb=True)],[O()])
add('current_immature_precedes_amount_mass_seq',[I(daa=9001,cb=True,seq=100000)],[O(11000000000)],commit=99)
add('archive_devnet_maturity_200',[I(daa=9800,cb=True)],[O()],maturity=200,param=10000)
add('archive_same_utxo_current_immature',[I(daa=9800,cb=True)],[O()],commit=0)
add('input_amount_overflow_precedes_spend',[I(2000000000000000000),I(M)],[O()],commit=0)
add('input_amount_too_high',[I(MAX+1)],[O()],commit=0)
add('spend_too_high_precedes_mass_sequence',[I(seq=100000)],[O(11000000000)],commit=99)
add('wrong_mass_precedes_sequence',[I(daa=9999,seq=2)],[O()],commit=12)
add('relative_exact_boundary',[I(daa=9999,seq=1)],[O()])
add('relative_fails_one_over',[I(daa=9999,seq=2)],[O()])
add('relative_disabled_high_bit',[I(daa=9999,seq=D+100000)],[O()])
add('relative_mask_high_bits',[I(daa=9999,seq=(1<<40)+1)],[O()])
add('actual_plurality_multi_input',[I(20000000000,ln=65,cov=True),I(10000000000,ln=34),I(9000000000,ln=140)],[O(20000000000,ln=200),O(10000000000,cov=True)])
add('relaxed_two_cells',[I(20000000000,ln=34),I(10000000000,ln=34)],[O(15000000000,ln=34),O(10000000000,ln=34)])
add('one_output_plurality_one',[I(10000000000),I(20000000000),I(30000000000)],[O(59000000000)])
add('output_covenant_plurality',[I(10000000000,ln=35,cov=True)],[O(9000000000,ln=35,cov=True)])
add('sequence_second_input',[I(10000000000,daa=9999,seq=1),I(10000000000,daa=9999,seq=2)],[O(19000000000)])
receipt=dict(reference='rusty-kaspa v2.3.0 2607c4629fe3eddad4e957247c6955358fc96e04',prior_root_oracle_sha256=hashlib.sha256(P.read_bytes()).hexdigest(),cases=rows)
b=lambda x:str(x).lower()
txt='namespace kaspa.archive_script_admission\n'
txt+='struct InputCase{amount:u64,daa:u64,coinbase:bool,sequence:u64,script_len:u64,covenant:bool}\nstruct OutputCase{amount:u64,script_len:u64,covenant:bool}\nstruct NumericCase{name:str,inputs:Vec<InputCase>,outputs:Vec<OutputCase>,pov:u64,maturity:u64,param:u64,committed:u64,status:str,a:u64,b:u64}\nfn numeric_cases()->Vec<NumericCase>{[\n'
for x in rows:
 r=x['result'];status=r['status'];a=r.get('fee',r.get('calculated',r.get('total_out',r.get('index',0))));bb=r.get('storage',r.get('committed',r.get('total_in',0)))
 ins='['+','.join('InputCase{'+f'amount:{i["amount"]}u64,daa:{i["daa"]}u64,coinbase:{b(i["coinbase"])},sequence:{i["sequence"]}u64,script_len:{i["script_len"]},covenant:{b(i["covenant"])}'+'}' for i in x['inputs'])+']'
 outs='['+','.join('OutputCase{'+f'amount:{o["amount"]}u64,script_len:{o["script_len"]},covenant:{b(o["covenant"])}'+'}' for o in x['outputs'])+']'
 txt+=f'NumericCase{{name:"{x["name"]}",inputs:{ins},outputs:{outs},pov:{x["pov"]},maturity:{x["maturity"]},param:{x["param"]}u64,committed:{x["committed"]}u64,status:"{status}",a:{a}u64,b:{bb}u64}},\n'
txt+=']}\n'
for f,s in [('oracle.json',json.dumps(receipt,indent=2,sort_keys=True)+'\n'),('vectors.blood',txt)]:
 p=H/f
 if '--check' in sys.argv:assert p.read_text()==s
 else:p.write_text(s)
print('original numeric context cases',len(rows),'including 4 actual source/child records')
