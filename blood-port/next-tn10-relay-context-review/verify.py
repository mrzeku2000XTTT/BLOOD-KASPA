#!/usr/bin/env python3
"""Exact signed archived relay/UTXO context bridge, independent Rust rules."""
import argparse,copy,hashlib,json,os,re,runpy,shutil,subprocess,sys,tempfile
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--upstream',type=Path,required=True);p.add_argument('--lifecycle-stage',type=Path,required=True);p.add_argument('--native',action='store_true');a=p.parse_args()
D=Path(__file__).resolve().parent;B=D.parent;H=lambda b:hashlib.sha256(b).hexdigest();arr=lambda b:'['+','.join(map(str,b))+']';hx=bytes.fromhex;le=lambda n,w=8:int(n).to_bytes(w,'little')
def pin(p,h):b=p.read_bytes();assert H(b)==h,(p,H(b));return b
def src(rel,h):
 b=pin(a.upstream/rel,h);assert subprocess.check_output(['git','-C',str(a.upstream),'show','2607c4629fe3eddad4e957247c6955358fc96e04:'+rel])==b;return b.decode()
def prefix(rel,h,stop):
 f=B/rel;s=pin(f,h).decode();z={'__file__':str(f),'__name__':'prior_source_harness'}
 argv=sys.argv
 try:
  sys.argv=[argv[0],'--upstream',str(a.upstream)]+(['--native']if a.native else [])
  exec(compile(s[:s.index(stop)],str(f),'exec'),z)
 finally:sys.argv=argv
 return z
# Exact pinned public historical checkpoint, original source block identities
# and actual per-input expected facts. Reconstruct selected/child root in
# Blood native below; never pass these facts as current TN10 authority.
p0=prefix('next-tn10-block-context-validation/verify.py','37ea62aeb5496181997672a9c0eca961d067377f65e9366e0f13abdb1d893e84','# Pin unchanged actual Rust method bodies.')
hist=p0['history'];expected=p0['expected'];rows=p0['rows'];order=p0['order'];header=p0['header'];body=p0['body'];hashd=p0['hashd'];pov=hist[691]['header']['daaScore']
assert len(rows)==1158 and expected['row_count']==1164 and pov==690
spends=[x['accepted'][0]for x in expected['sources']]+[expected['own'][0]]
assert [x['row']for x in spends]==order+[691] and all(x['ordinal']==1 for x in spends)
raws=[body(hist[x['row']])[1]for x in spends]
for q,raw in zip(spends,raws):assert H(raw) and hashd(raw,b'TransactionHash').hex()==q['full_hash']
# Independent exact Rust maturity, sequence lock and amount methods from
# prior verified per-input harness; source hash checked against actual Git.
p1=prefix('next-tn10-context-evidence-bridge/verify.py','6fe045d06938c4da95d36f460628bf3ead259a9e16a93ddbaebf236871f40694','# Keep output amount isolation assumptions.')
src('consensus/src/processes/transaction_validator/tx_validation_in_utxo_context.rs','8e6f22b0f0280df9c3baad39654e3ce15c0b25cc5a97b720add1bbdc721e6786')
src('consensus/core/src/constants.rs','e972b0582b2e40566cb0fc1140da7cd7de88d681104a0b6b63d7a5b2e06d3a2e')
rustmath=p1['rust']
# Reuse pinned actual Rust legacy Schnorr/ECDSA digest method harness with
# original archive facts only. OpenSSL is independent oracle-only hashing.
p2=prefix('next-tn10-covenant-sighash-context/verify.py','6aa72f6ae762d44fcd64864cf875d321362032de927d99db44c1ed235c5f95ef','# Exact original signed noncovenant')
rustsig=p2['rust']
mass=src('consensus/core/src/mass/mod.rs','044a6922ac8b3638ef720e90228323c578cad3a7236537513da8a9a423452718')
def meth(s,n):
 m=re.search(r'fn '+n+r'(?:<[^\n]*?>)?\(',s);assert m,n
 i=s.index('{',m.start())+1;d=1
 while d:d+=(s[i]=='{')-(s[i]=='}');i+=1
 return s[m.start():i]
rustmass='''use std::io::{self,BufRead};
const HASH_SIZE:usize=32;
struct ScriptPublicKey(Vec<u8>);impl ScriptPublicKey{fn script(&self)->&[u8]{&self.0}}
#[derive(Clone,Copy)]struct UtxoCell{plurality:u64,amount:u64}
'''+meth(mass,'utxo_plurality')+'\n'+meth(mass,'calc_storage_mass')+'''
fn main(){for l in io::stdin().lock().lines(){let l=l.unwrap();let p:Vec<u64>=l.split_whitespace().map(|x|x.parse().unwrap()).collect();let inputs=[UtxoCell{amount:p[0],plurality:utxo_plurality(&ScriptPublicKey(vec![0;p[1]as usize]),false)}];let outs=p[2..].chunks_exact(2).map(|x|UtxoCell{amount:x[0],plurality:utxo_plurality(&ScriptPublicKey(vec![0;x[1]as usize]),false)}).collect::<Vec<_>>();println!("{}",calc_storage_mass(false,inputs.into_iter(),outs.into_iter(),10000).unwrap());}}
'''
def txp(t):
 return dict(v=t['version'],ins=[[hx(i['previousOutpoint']['transactionId']),i['previousOutpoint']['index'],hx(i['signatureScript']),i['sequence'],i['sigOpCount']if t['version']==0 else i['computeBudget']]for i in t['inputs']],
 outs=[[o['value'],int.from_bytes(hx(o['scriptPublicKey'])[:2],'little'),hx(o['scriptPublicKey'])[2:],None]for o in t['outputs']],
 lock=t['lockTime'],lane=hx(t['subnetworkId']),gas=t['gas'],payload=hx(t['payload']),m=t['storageMass'])
arch=[txp(hist[s['row']]['transactions'][1])for s in spends]
assert all(t['v']==0 and t['ins'][0][2][0]==65 and len(t['ins'])==1 for t in arch)
mathreq=[];massreq=[];sigreq=[]
for t,s in zip(arch,spends):
 e=s['spent'];i=t['ins'][0];sp=hx(e['script'])
 mathreq.append([int(e['coinbase']),e['daa'],i[3],pov,e['value']]+[o[0]for o in t['outs']])
 massreq.append([e['value'],len(sp)]+[q for o in t['outs']for q in [o[0],len(o[2])]])
 sigreq.append(' '.join(map(str,[1,len(t['outs']),0,i[2][-1],t['lock'],i[0].hex(),i[1],i[3],i[4],e['value'],e['version'],sp.hex(),'-']+[x for v,ver,s,_ in t['outs']for x in [v,ver,s.hex()or'-']])))
# Actual own spend is coinbase matured; independently probe exact threshold
# and relative sequence/amount boundaries without signing altered fixtures.
own=spends[-1]['spent'];t=arch[-1];mathreq += [[1,own['daa'],0,own['daa']+199,own['value']]+[o[0]for o in t['outs']],
 [1,own['daa'],0,own['daa']+200,own['value']]+[o[0]for o in t['outs']],
 [1,own['daa'],203,pov,own['value']]+[o[0]for o in t['outs']],
 [1,own['daa'],0,pov,own['value'],own['value']+1]]
# Reuse exact stable canonical decoder helper construction from previous
# source-pinned verifier (no previous results). Decode genuine current v0
# transaction, not a synthetic current record.
p3=prefix('next-tn10-user-lane-admission-review/verify.py','ad4e3fa0b7a4dfe5f15417f1e3645d8180eadbc1b93ec768045ab791e5ff4ae4','import copy')
cur=json.loads(pin(B/'cli-replay/public-tn10-same-block/vectors.json','4aeef040618301b3c9c16afab79e003a67cd3f7403d900cb94beed3f09bf2f49'))[0]
currentraw=hx(cur['tx_preimages'][1]);current=p3['decode'](currentraw);assert current['v']==0
def v0id(t):
 b=le(t['v'],2)+le(len(t['ins']))
 for id,idx,w,q,k in t['ins']:b+=id+le(idx,4)+le(0)+le(q)
 b+=le(len(t['outs']))
 for v,ver,s,c in t['outs']:assert c is None;b+=le(v)+le(ver,2)+le(len(s))+s
 b+=le(t['lock'])+t['lane']+le(t['gas'])+le(len(t['payload']))+t['payload']
 return hashd(b,b'TransactionID')
for t,q in zip(arch,spends):assert v0id(t).hex()==q['id']
currentid=v0id(current);assert currentid not in [hx(s['id'])for s in spends]
tamper=copy.deepcopy(arch[0]);w=tamper['ins'][0][2];tamper['ins'][0][2]=w[:1]+bytes([w[1]^1])+w[2:]
assert v0id(tamper)==v0id(arch[0])
# Actual original wire is reconstructed via exact official schema with
# protoc, not a claim to original captured packets.
schema=a.upstream/'protocol/p2p/proto';protoc=os.environ.get('PROTOC','protoc')
src('protocol/p2p/proto/p2p.proto','6d372d73c5b4148b6ff8bfce8967135e03807e660efe295815dee93397bfc4c4')
src('protocol/p2p/proto/messages.proto','d75d4b0f4b3eb62412cca70aad33226e6d75a3cc5bb501bd3eca303a12a34eb3')
def quote(b):return '"'+''.join(f'\\{x:03o}'for x in b)+'"'
def text(t):
 s=f'version:{t["v"]} lockTime:{t["lock"]} gas:{t["gas"]} payload:{quote(t["payload"])} storage_mass:{t["m"]} subnetworkId{{bytes:{quote(t["lane"])}}}'
 for id,ix,w,q,k in t['ins']:s+=f' inputs{{previousOutpoint{{transactionId{{bytes:{quote(id)}}} index:{ix}}} signatureScript:{quote(w)} sequence:{q} compute_commit:{k}}}'
 for v,ver,b,c in t['outs']:assert c is None;s+=f' outputs{{value:{v} scriptPublicKey{{version:{ver} script:{quote(b)}}}}}'
 return s
def env(kind,s):
 return subprocess.check_output([protoc,f'-I{schema}','--encode=protowire.KaspadMessage','messages.proto'],input=f'{kind}{{{s}}}'.encode('ascii'))
def ids(xs):return ' '.join('ids{bytes:'+quote(x)+'}'for x in xs)
miss=hashlib.sha256(b'BLOOD-TN10-relay-context-notfound-fixture').digest()
allids=[hx(x['id'])for x in spends]+[currentid,miss]
v={'inv':env('invTransactions',ids(allids)),'req':env('requestTransactions',ids(allids)),'current':env('transaction',text(current)),
 'nf':env('transactionNotFound','id{bytes:'+quote(miss)+'}'),'tamper':env('transaction',text(tamper)),
 'inv_one':env('invTransactions',ids(allids[:1])),'req_one':env('requestTransactions',ids(allids[:1]))}
for j,t in enumerate(arch):v[f'tx{j}']=env('transaction',text(t))
for b in v.values():
 d=subprocess.check_output([protoc,f'-I{schema}','--decode=protowire.KaspadMessage','messages.proto'],input=b)
 assert subprocess.check_output([protoc,f'-I{schema}','--encode=protowire.KaspadMessage','messages.proto'],input=d)==b
# Hash-preimage tampering is public test data only (never a new signature).
def v0raw(t):
 b=le(t['v'],2)+le(len(t['ins']))
 for id,idx,w,q,k in t['ins']:b+=id+le(idx,4)+le(len(w))+w+bytes([k])+le(q)
 b+=le(len(t['outs']))
 for val,ver,s,c in t['outs']:assert c is None;b+=le(val)+le(ver,2)+le(len(s))+s
 b+=le(t['lock'])+t['lane']+le(t['gas'])+le(len(t['payload']))+t['payload']
 if t['m']:b+=le(t['m'])
 return b
tamperraw=v0raw(tamper);assert all(v0raw(t)==r for t,r in zip(arch,raws)) and hashd(tamperraw,b'TransactionHash').hex()!=spends[0]['full_hash']
# Verify prior opaque source stage and both exact prerequisite overlays.
stage=a.lifecycle_stage
manifest=pin(stage/'REQUEST-LIFE-STAGE.json','be83c753f3b039a164adb9036cb1b97896b56c88300d5085a852a75e9495cd5e')
members=pin(stage/'workspace.blood','adc86b63bdb670595ae5dd1a76febd051d39c739e06ef4792db380cb89c3a2a4').decode();files=json.loads(manifest)
for f,h in files.items():pin(stage/f,h)
relay=B/'next-tn10-v1-relay-wire-parity';wireprev=B/'next-tn10-v1-covenant-wire-context';admission=B/'next-tn10-user-lane-admission-review'
rpy=pin(relay/'overlay.py','d03896931d7eae5b082222b58733dc1e50027b0493097e7e61b5944f10385f1f')
cap,life,bridge=runpy.run_path(str(relay/'overlay.py'))['make'](pin(stage/'txrelay/txrelay.blood','1bb6d744bfcec3b456e5c237bec6d978d3165d72c3faf57ebc0e754302ada7b5'),pin(stage/'lifecycle/lifecycle.blood','6a31788ae92372d89c79f7d4322289c099c2cd6f52a88936610fe6bb6e3a7c02'),pin(wireprev/'bridge.blood','bcf60b5bbb79b9a9fd34175cd532a7e9ff0403ee662e82720873e7cdaa94ffee'))
assert H(cap.encode())=='24f02d47657eba2d11a1af2685acb071db445240f424b747efb81acff828644e' and H(life.encode())=='c9c6678196e90b73fcada751be3fa35228173b991b35a4f2fd03ec33e7e65ee8' and H(bridge.encode())=='121395f2fa45de77dd13cdc020dca2f31a15848e9e3cb452ce2f158f8da3f209'
wsrc=runpy.run_path(str(wireprev/'overlay.py'))['apply'](pin(B/'peer-block-body-transport/body/wire.blood','0a56827073f80b5202e08a9b1717df4c1fb4f9d277d3071c23ae6c57004b7ed5'))
assert H(wsrc.encode())=='75180309a9a8e5cf0a81ae6dfc6dd4254ce6a1d46c472e74de41ec5e1bcbd40b'
codec=pin(admission/'codec.blood','c3b321453b5d995fc51233b6417b27ccbf6dcf2654d8158aa1b354c3da5d9f7c')
# Shared native historical verifier dependencies pinned exact.
mods={'history':('historical-indexed-state-replay',{'archive_roster':'cd474775eb7d4a094e023a500f147cddbd664fe13017aab7a7b8f2a5006235a4','index':'65448c17fbbc6afd142a00ac60ac8d6c5baf4d5ac527200e08353391962ae203','replay':'ed157c98c19e2439a5c398e77596542dab94c2fc01f1adb23e1b7a572867c587'}),
 'txcontext':('transaction-context-validation',{'contextual':'bf176ccad53ae6c0f535389470949f7d6c5b2168c1bb9fd8719e45a0de87c27e'}),
 'mass':('storage-mass',{'mass':'e569d768de6e4e949e023025febd4bf5f46cdf902dc3c909532e8dceaf1664ee'}),
 'crypto':('script-crypto',{'sighash':'c73ec9ff2214c74d85cd1807809c7073068aa82b1e1612b30c4862d31ee57f92','hash_ops':'4dce9c87a1a36a14ce474825d01dda0ecf21a5972e35f3955fc52878cce91528'}),
 'signature':('signature-verification',{'verify':'0269dcea485d26c4512999e88d417b65c8628f70bf4f895c78739249837fca38'}),
 'sigcontext':('script-signature-context',{'context':'8a52a1488dd6d4218850014efd700194caacd257c4dffd42b33da941a8164e79'})}
def row(x):return 'kaspa.utxostate.Record{tx_id:'+arr(hx(x['id']))+',index:'+str(x['index'])+',amount:'+str(x['value'])+',script_version:'+str(x['version'])+',script:'+arr(hx(x['script']))+',daa_score:'+str(x['daa'])+',coinbase:'+str(x['coinbase']).lower()+',covenant_id:.None}'
def canonical_prev(e):s=hx(e['script']);return hx(e['id'])+le(e['index'],4)+le(e['daa'])+le(e['value'])+bytes([int(e['coinbase'])])+le(e['version'],2)+le(len(s))+s
def blockfn(n):
 b=hist[n];return f'priv fn block{n}()->kaspa.historical_indexed.ArchiveBlock{{kaspa.historical_indexed.ArchiveBlock{{row:{n},header:{arr(header(b["header"]))},body:['+','.join(arr(x)for x in body(b))+']}}'
with tempfile.TemporaryDirectory(prefix='tn10-relay-context-review-')as td:
 w=Path(td)
 def run(name,rust,req):
  (w/(name+'.rs')).write_text(rust);subprocess.run([os.environ.get('RUSTC','rustc'),'--edition','2024','-Awarnings',str(w/(name+'.rs')),'-o',str(w/name)],check=True)
  return subprocess.run([str(w/name)],input='\n'.join(req)+'\n',text=True,capture_output=True,check=True).stdout.splitlines()
 m=run('rules',rustmath,[' '.join(map(str,x))for x in mathreq]);assert len(m)==len(mathreq)
 massout=run('mass',rustmass,[' '.join(map(str,x))for x in massreq])
 sigout=run('sig',rustsig,sigreq);assert len(sigout)==len(spends)
 pin(B/'signature-verification/generate_vectors.py','4883c5231e5766d7fdb6493cd918e704ad48a5ead76179144345586d3cc1a40d')
 sig=runpy.run_path(str(B/'signature-verification/generate_vectors.py'),run_name='independent_signature_oracle')
 for j,(s,t)in enumerate(zip(spends,arch)):
  assert m[j]==f'true true {sum(o[0]for o in t["outs"])}'and int(massout[j])==s['storage']and sigout[j].split()[0]==s['digest']
  wtn=t['ins'][0][2];sp=hx(s['spent']['script']);assert sig['verify']('schnorr',sp[1:-1],hx(s['digest']),wtn[1:-1])=='Valid'
 assert m[5].startswith('false true ')and m[6].startswith('true true ')and m[7].startswith('true false ')and m[8]=='true true error',m
 # Exact local-genesis fixture inputs, not fake current authority.
 vector=pin(stage/'lifecycle/vectors.blood','b4fac91c4dd0177b70f9e95ff7440b6a653ce0fe5393df4b403ab6bba853fbfa').decode()
 lines=['namespace kaspa.tn10_relay_context_review']+[x for x in vector.splitlines()if x.startswith('priv fn v_cap_')]+[blockfn(n)for n in order+[691]]
 lines+=['priv fn w_'+k+'()->Vec<u8>{'+arr(b)+'}'for k,b in v.items()]
 for j,(q,r)in enumerate(zip(spends,raws)):
  lines+=[f'priv fn tx{j}()->kaspa.validation.Tx{{let .Some(c)=kaspa.tn10_covenant_codec.decode({arr(r)}) else{{return kaspa.validation.Tx{{version:0,inputs:[],outputs:[],lock_time:0,subnet:[0u8;20],gas:0,payload:[],storage_mass:0}}}};kaspa.tn10_covenant_codec.transaction(c)}}',f'priv fn prev{j}()->kaspa.utxostate.Record{{{row(q["spent"])}}}',
   f'test "compiled Rust real archive row {q["row"]} content math and digest (not authority)"{{let .Ok(r)=rules(tx{j}(),prev{j}(),690) else{{assert false;return}};assert r.fee=={q["fee"]}&&r.storage=={q["storage"]}&&r.compute=={q["compute"]}&&r.transient=={q["transient"]}&&r.digest=={arr(hx(q["digest"]))}}}']
 lines+=['''
priv fn auth()->Option<kaspa.tn10_local_authority.LocalAuthority>{
 let .Ok(a)=kaspa.tn10_local_authority.open_local(kaspa.checkpoint.Capture{locator:v_cap_locator(),done:v_cap_done(),block:v_cap_block(),body:v_cap_body()},v_cap_pin()) else{return .None}
 .Some(move a)
}
priv fn fixture_scope()->kaspa.tn10_v1_txrelaycapture.Scope{kaspa.tn10_v1_txrelaycapture.Scope{owner:1,protocol:11,generation:Vec.filled(32,1u8),source:Vec.filled(32,2u8),lifecycle:Vec.filled(32,3u8)}}
priv fn complete(one:bool)->Option<kaspa.tn10_v1_txrequestlife.Completed>{
 let .Some(a)=auth() else{return .None};let s=fixture_scope()
 let .Ok(r)=kaspa.tn10_v1_txrequestlife.open(a,s,0) else{return .None}
 let policy=kaspa.tn10_v1_txrelaycapture.Policy{reported_nearly_synced:true,reported_throttle:false,reported_tps:0}
 let filters=kaspa.tn10_v1_txrelaycapture.Filters{ready:[],orphan:[],accepted:[],in_flight:[]}
 let inv=if one{w_inv_one()}else{w_inv()}
 let req=if one{w_req_one()}else{w_req()}
 let .Ok(j)=kaspa.tn10_v1_txrequestlife.claim(mut r,a,s,inv,policy,filters,req,10,11,12) else{return .None}
 let rsp:Vec<Vec<u8>>=if one{[w_tamper()]}else{[w_tx0(),w_tx1(),w_tx2(),w_tx3(),w_tx4(),w_current(),w_nf()]}
 for k in 0..rsp.len(){if kaspa.tn10_v1_txrequestlife.receive(mut r,mut j,a,s,rsp[k],13+k) is .Err(_){return .None}}
 let .Ok(c)=kaspa.tn10_v1_txrequestlife.finish(mut r,mut j,a,s,13+rsp.len()) else{return .None}
 .Some(move c)
}
test "independent archive context rule boundaries do not confer authority"{
 assert rules(tx4(),prev4(),687) is .Err(.Immature)
 let .Ok(_)=rules(tx4(),prev4(),688) else{assert false;return}
 let t=tx4();t.inputs[0].sequence=203;assert rules(t,prev4(),690) is .Err(.Sequence)
 let t=tx4();t.outputs[0].value=prev4().amount+1;assert rules(t,prev4(),690) is .Err(.Amount)
 let t=tx4();t.storage_mass+=1;assert rules(t,prev4(),690) is .Err(.Mass)
 let old=prev4();old.index+=1;assert rules(tx4(),old,690) is .Err(.Outpoint)
}
test "missing or wrong archival complete state never seals"{
 assert seal_custom691(block688(),[],[block687(),block690(),block689()],block691()) is .Err(.Scope)
 assert seal_custom691(block688(),[],[block690(),block687(),block689()],block691()) is .Err(.Archive)
}
''']
 # The lower-pov boundary gets a different script digest only if input or
 # output fields change; maturity alone does not affect signature preimage.
 # VM reviews actual canonical relay receipts with no trusted archive.
 lines+=['test "received wire-only archive and current facts remain unresolved without an opaque archive seal"{let .Some(c)=complete(false) else{assert false;return};let .Ok(r)=review_received(c,.None) else{assert false;return};assert r.rows.len()==7&&r.historical_verified==0&&r.unresolved==6&&r.not_found==1&&r.identity_mismatch==0&&!r.live_admission&&!r.current_accepted_past_authenticated&&!r.broadcast_allowed;assert r.source_scope.owner==1&&r.source_scope.generation==Vec.filled(32,1u8)&&r.source_scope.source==Vec.filled(32,2u8)&&r.source_scope.lifecycle==Vec.filled(32,3u8)&&r.owner_token==1;']
 for j,(q,r)in enumerate(zip(spends,raws)):
  lines+=[f'assert r.rows[{j}].id=={arr(hx(q["id"]))}&&r.rows[{j}].full_hash==.Some({arr(hx(q["full_hash"]))})&&r.rows[{j}].canonical==.Some({arr(r)})&&r.rows[{j}].envelope_sha256=={arr(hashlib.sha256(v[f"tx{j}"]).digest())}&&r.rows[{j}].needs[0].id=={arr(hx(q["spent"]["id"]))}&&r.rows[{j}].needs[0].index=={q["spent"]["index"]}&&r.rows[{j}].status==.Unresolved&&r.rows[{j}].evidence.is_none()&&!r.rows[{j}].current_utxo_authenticated']
 lines+=[f'assert r.rows[5].id=={arr(currentid)}&&r.rows[5].full_hash==.Some({arr(hashd(currentraw,b"TransactionHash"))})&&r.rows[5].status==.Unresolved&&r.rows[5].evidence.is_none()&&!r.rows[5].live_admission;assert r.rows[6].id=={arr(miss)}&&r.rows[6].status==.ReportedNotFound&&r.rows[6].full_hash.is_none()&&r.rows[6].canonical.is_none()&&r.rows[6].evidence.is_none()}}']
 native=lines+['priv fn seed()->Vec<kaspa.utxostate.Record>{['+','.join(row(x)for x in rows)+']}',
 'test "actual sealed archive roots and five original signed relay wire contexts; no current authority"{let .Ok(a)=seal_custom691(block688(),seed(),[block690(),block687(),block689()],block691()) else{assert false;return};let root=archive_summary(a);assert root.spend_count==5&&root.fixture_only&&!root.current_authority;',
 f'assert root.root_after=={arr(hx(expected["root"]))}&&root.child_id=={arr(hx(expected["header"]))}&&root.root_before=={arr(hx(hist[688]["header"]["utxoCommitment"]))};',
 'let .Some(c)=complete(false) else{assert false;return};let .Ok(r)=review_received(c,.Some(a.clone())) else{assert false;return};assert r.historical_verified==5&&r.unresolved==1&&r.not_found==1&&r.identity_mismatch==0&&!r.current_accepted_past_authenticated&&!r.live_admission;']
 for j,q in enumerate(spends):
  status='.ArchiveAcceptedPast'if j<4 else '.ArchiveOwnValidated';boolv='true'if j<4 else 'false';opposite='false'if j<4 else 'true';e=q['spent'];h=hist[q['row']]['header']
  native +=[f'assert r.rows[{j}].status=={status}&&r.rows[{j}].canonical==.Some({arr(raws[j])})&&r.rows[{j}].full_hash==.Some({arr(hx(q["full_hash"]))})&&!r.rows[{j}].current_utxo_authenticated&&!r.rows[{j}].live_admission',
   f'let .Some(e{j})=r.rows[{j}].evidence else{{assert false;return}};assert e{j}.row=={q["row"]}&&e{j}.ordinal==1&&e{j}.source_id=={arr(hx(h["hash"]))}&&e{j}.source_daa=={h["daaScore"]}&&e{j}.pov_daa==690&&e{j}.spent.tx_id=={arr(hx(e["id"]))}&&e{j}.spent.index=={e["index"]}&&e{j}.spent.amount=={e["value"]}&&e{j}.spent.daa_score=={e["daa"]}&&e{j}.spent.coinbase=={str(e["coinbase"]).lower()}&&e{j}.spent_canonical=={arr(canonical_prev(e))}&&e{j}.digest=={arr(hx(q["digest"]))}&&e{j}.fee=={q["fee"]}&&e{j}.storage=={q["storage"]}&&e{j}.compute=={q["compute"]}&&e{j}.transient=={q["transient"]}&&e{j}.script_used==100001&&e{j}.script_allowed==109999&&e{j}.archive_accepted_past=={boolv}&&e{j}.archive_own_validated=={opposite}&&e{j}.signature_reverified&&!e{j}.current_accepted_past_authenticated&&!e{j}.live_admission']
 native+=['assert r.rows[5].status==.Unresolved&&r.rows[5].evidence.is_none()&&r.rows[6].status==.ReportedNotFound&&r.rows[6].evidence.is_none();let .Some(t)=complete(true) else{assert false;return};let .Ok(m)=review_received(t,.Some(a)) else{assert false;return};assert m.historical_verified==0&&m.identity_mismatch==1&&m.rows[0].status==.ArchiveIdentityMismatch&&m.rows[0].evidence.is_none()&&!m.live_admission;',
 f'assert m.rows[0].id=={arr(hx(spends[0]["id"]))}&&m.rows[0].full_hash==.Some({arr(hashd(tamperraw,b"TransactionHash"))})&&m.rows[0].canonical==.Some({arr(tamperraw)})&&m.rows[0].full_hash!=r.rows[0].full_hash}}']
 # Source-only stage copies exact earlier acquisition dependencies, not
 # native build cache nor unrelated live reference commands.
 ws=w/'ws';ws.mkdir()
 for f in files:
  dest=ws/f;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(stage/f,dest)
 for n in ['v1codec','v1wire','v1relay','lab']:(ws/n).mkdir()
 (ws/'v1codec'/'codec.blood').write_bytes(codec);shutil.copyfile(relay/'codec.package.blood.source',ws/'v1codec'/'package.blood')
 (ws/'v1wire'/'wire.blood').write_text(wsrc);(ws/'v1wire'/'bridge.blood').write_text(bridge);shutil.copyfile(relay/'wire.package.blood.source',ws/'v1wire'/'package.blood')
 (ws/'v1relay'/'capture.blood').write_text(cap);(ws/'v1relay'/'lifecycle.blood').write_text(life);shutil.copyfile(relay/'package.blood',ws/'v1relay'/'package.blood')
 for alias,(folder,fs)in mods.items():
  d=ws/alias;d.mkdir();shutil.copyfile(B/folder/'package.blood',d/'package.blood')
  for f,h in fs.items():(d/(f+'.blood')).write_bytes(pin(B/folder/(f+'.blood'),h))
 shutil.copyfile(D/'package.blood',ws/'lab'/'package.blood');shutil.copyfile(D/'review.blood',ws/'lab'/'review.blood')
 names=['v1codec','v1wire','v1relay']+list(mods)+['lab'];(ws/'workspace.blood').write_text(members.replace('"lifecycle"],','"lifecycle",'+','.join('"'+n+'"'for n in names)+'],'))
 print(f'{len(m)} actual compiled Rust contextual maturity/sequence/amount outcomes, {len(massout)} exact Rust storage masses, {len(sigout)} actual compiled Rust signature-digest pairs + five original public Schnorr verifications, seven received identities remain non-authoritative without archive',flush=True)
 envp={**os.environ,'BLOOD_OFFLINE':'1','BLOOD_TOOLCHAIN_AUTO':'0','BLOOD_NO_VERDICT_CACHE':'1'}
 for engine,ll in [('vm',lines)]+([('native',native)]if a.native else []):
  (ws/'lab'/'tests.blood').write_text('\n'.join(ll)+'\n')
  for cmd in [['blood','check','lab'],['blood','test','lab','--engine',engine,'--timeout','240']+(['--release']if engine=='native'else []),['blood','lint','lab']]:subprocess.run(cmd,cwd=ws,env=envp,check=True)
