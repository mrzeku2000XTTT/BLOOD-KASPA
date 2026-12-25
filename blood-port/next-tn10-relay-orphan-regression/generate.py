from pathlib import Path
import hashlib,importlib.util,json,os,subprocess,sys,tempfile
D=Path(__file__).resolve().parent;P=Path(os.environ['BLOOD_RESTORED_PORT_ROOT'])if 'BLOOD_RESTORED_PORT_ROOT'in os.environ else D.parent
sha=lambda x:hashlib.sha256(x).hexdigest()
p=D.parent/'next-tn10-postbody-regression/body_oracle.py';assert sha(p.read_bytes())=='79bbfee32c0a1f3eb5c58a87dc0b96bb734b5d513cb1359e6ca7254cbe43cc71'
s=importlib.util.spec_from_file_location('independent_body_oracle',p);b=importlib.util.module_from_spec(s);s.loader.exec_module(b);h=b.h
ref=Path(sys.argv[1]);pc=sys.argv[2]
primary=D.parent/'next-tn10-relay-orphan-progression/VECTORS.json';assert sha(primary.read_bytes())=='dbf148a89d6901b75dbcfa2c3785bcac2933f8b30e6ccec93514b5443e47741c'
paths={**b.PIN,**json.loads(primary.read_text())['source_sha256']}
src={k:subprocess.check_output(['git','-C',str(ref),'show',b.G+':'+k])for k in paths};assert {k:sha(v)for k,v in src.items()}==paths
heads,body,meta=b.sources();V={};info={};ht={};bt={}
for name,j in [('target',23),('other',36)]:
 row=heads[j];x=row['header'];q=body[j];canon=h.canonical(x)[0];assert row['id']==q['id'] and b.b2(canon,b'BlockHash').hex()==row['id']
 pre=list(map(bytes.fromhex,q['preimages']));tx=[b.parse_tx(t)for t in pre];full=[b.b2(t,b'TransactionHash')for t in pre];ids=[b.txid(t)for t in tx];root=b.merkle(full)
 assert [t.hex()for t in full]==q['full_hashes']and [t.hex()for t in ids]==q['transaction_ids']and root.hex()==x['hashMerkleRoot']
 V[name]=bytes.fromhex(row['id']);V['parent_'+name]=bytes.fromhex(x['parents'][0]['parentHashes'][0]);assert len(x['parents'][0]['parentHashes'])==1
 V['root_'+name]=root;V['txid_'+name]=ids[0];V['fullhash_'+name]=full[0];ht[name]=h.headertext(x);bt[name]=' '.join('transactions { '+b.txtext(t)+' }'for t in tx)
 info[name]={'row':j,'id':V[name].hex(),'parent':V['parent_'+name].hex(),'root':root.hex(),'full_hashes':[t.hex()for t in full],'txids':[t.hex()for t in ids]};assert len(tx)==1
 V['canon_'+name]=canon
cp=(P/'node-p2p-rpc-checkpoint-loopback/VERIFICATION.json').read_bytes();assert sha(cp)=='ba3ce92b39cc5180e1a9863a71dd1d0dc6f0cabd4c8dd1d3853cb7cb98c4cbc1'
rows=next(x['actual_capture']for x in json.loads(cp)['cases']if x['protocol']==11 and x['mode']=='valid')
def actual(x):
 raw=bytes.fromhex(x['wire_hex']);assert sha(raw)==x['sha256'];return raw
for name,f in [('cap_locator',54),('cap_done',43),('cap_block',13),('cap_body',57)]:V[name]=actual(next(x for x in rows if x['field']==f))
V['cap_pin']=hashlib.sha256(b'KBLSTA01'+b''.join(len(V[k]).to_bytes(8,'little')+V[k]for k in ('cap_locator','cap_done','cap_block','cap_body'))).digest()
assert V['cap_pin'].hex()=='fff472c784e7e1c809d1d44651ab376f9133f9d394d5d547b3def31663fec8e4'
V['genesis']=bytes.fromhex('f896a3034873be1739fc4359236899fd3d65d2bc94f9780df0d0da3eb1cc4370');V['proof_pin']=bytes.fromhex('f9d5a8fc97ba41b4f6c7b9bcc6e8bb179c89a5910f95e686ac59edafab12402e')
rp=(P/'node-relay-reference-intake/VERIFICATION.json').read_bytes();assert sha(rp)=='21c43697ac895f12ede8388229ff9810dca0a2082c3d673d47584a447654acf7'
a=next(x['actual_frames']for x in json.loads(rp)['cases']if x['protocol']==11)
for route in (400,401):V['genesis_block'+str(route)]=actual(next(x for x in a if x['field']==2 and x['route']==route))
with tempfile.TemporaryDirectory()as temp:
 t=Path(temp)
 for k,v in src.items():
  if k.endswith('.proto'):(t/Path(k).name).write_bytes(v)
 def env(n,body='',req=0,resp=0):return subprocess.check_output([pc,'-I'+str(t),'--encode=protowire.KaspadMessage','messages.proto'],input=(f'{n} {{ {body} }}'+(f' request_id:{req}'if req else '')+(f' response_id:{resp}'if resp else '')).encode())
 for k,r in [('target',417),('other',418),('genesis',400)]:
  V['inv_'+k]=env('invRelayBlock',h.htext('hash',V[k]));V['req_'+k]=env('requestRelayBlocks',h.htext('hashes',V[k]),req=r)
 for k,r in [('target',417),('other',418),('other',417),('target',418)]:V['block_'+k+str(r)]=env('block','header { '+ht[k]+' } '+bt[k],resp=r)
 V['locator_request']=env('requestBlockLocator',h.htext('highHash',V['target'])+' limit:9',req=417)
 V['locator_request_other']=env('requestBlockLocator',h.htext('highHash',V['other'])+' limit:9',req=417)
 def loc(ids,r=417):return env('blockLocator',' '.join(h.htext('hashes',V[k])for k in ids),resp=r)
 V['locator_unknown']=loc(['target','parent_target']);V['locator_genesis_claim']=loc(['target','parent_target','genesis']);V['locator_wrongroute']=loc(['target','parent_target'],418);V['locator_wrongfirst']=loc(['other','target']);V['locator_repeat']=loc(['target','parent_target','parent_target','genesis'])
raw={'scope':'independent exact public archived blocks and re-encoded illustrative inventory/locators; genuine prior local configured-genesis relay/body frames only; no live authority','source_commit':b.G,'source_pins':paths,'archive':meta['sha256'],'rows':info,'genesis_capture_sha':sha(cp),'actual_relay_sha':sha(rp),'vectors':{k:{'sha256':sha(v),'bytes':len(v),'hex':v.hex()}for k,v in V.items()}}
(D/'fixture.blood').write_text('namespace kaspa.relay_orphan_regression\n'+''.join(f'priv fn v_{k}()->Vec<u8>{{{list(v)}}}\n'for k,v in V.items()))
(D/'fixture-receipt.json').write_text(json.dumps(raw,indent=2)+'\n');print('Verified independent',len(info),'genuine historical roots, exact prior genesis and',len(V),'vectors.')
