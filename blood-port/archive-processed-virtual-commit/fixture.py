"""Narrow original source body projection + authenticated previous lane snapshot metadata."""
from pathlib import Path
import argparse,gzip,json,hashlib,runpy,sys
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent;V=P/'virtual-atomic-chain-commit-differential';B=P/'archive-cold-body-state-admission';A=P/'archive-utxo-relative-anchor'
sha=lambda x:hashlib.sha256(x).hexdigest();le=lambda n:int(n).to_bytes(8,'little');arr=lambda a:'['+','.join(map(str,a))+']';ha=lambda x:arr(bytes.fromhex(x))
sys.dont_write_bytecode=True
ROWS=[652,653,654,655,656,657,660]
def main(out,write):
 out.mkdir(parents=True,exist_ok=True);src=R/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz';assert sha(src.read_bytes())=='b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970'
 q=runpy.run_path(str(P/'historical-transaction-replay-later/generate_vectors.py'),run_name='source_only')
 with gzip.open(src,'rt')as f:cfg=json.loads(next(f));bs=[json.loads(next(f))for _ in range(662)]
 assert cfg['skip_proof_of_work'];hs=[x['header']for x in bs];ids=[bytes.fromhex(h['hash'])for h in hs];ix={id:i for i,id in enumerate(ids)}
 for j,h in enumerate(hs):assert hashlib.blake2b(q['hb'](h),key=b'BlockHash',digest_size=32).digest()==ids[j]
 v=json.load(open(V/'FIXTURES.json'));old=next(x for x in v['cases']if x['row']==656);new=next(x for x in v['cases']if x['row']==657);route=next(x for x in v['routes']if x['from_row']==656 and x['to_row']==657)
 eq=['utxoCommitment','acceptedIdMerkleRoot','blueScore','daaScore','blueWork','parentsByLevel']
 assert all(hs[655][k]==hs[656][k] for k in eq);assert ids[655]!=ids[656] and old['past_sequence']==hs[655]['acceptedIdMerkleRoot'] and old['parent_prev']==hs[651]['acceptedIdMerkleRoot']
 assert old['parent_shortcut']==451 and old['parent_shortcut_seq']==hs[451]['acceptedIdMerkleRoot']
 assert hs[660]['parentsByLevel'][0]==[hs[657]['hash']]and hs[660]['utxoCommitment']==new['root'] and hs[660]['acceptedIdMerkleRoot']==new['sequence']
 assert hs[661]['utxoCommitment']==new['root']and hs[661]['acceptedIdMerkleRoot']==new['sequence']and hs[661]['parentsByLevel'][0]==[hs[657]['hash']]
 # exact narrow body data from original source, canonical root and identity
 raw=b'KBPVIR01'+le(len(ROWS));body_meta=[]
 for i in ROWS:
  ts=bs[i]['transactions'];pre=[q['full'](t)for t in ts];assert q['body']['merkle']([q['txhash'](t)for t in ts]).hex()==hs[i]['hashMerkleRoot']
  raw+=le(i)+ids[i]+le(len(pre))+b''.join(le(len(t))+t for t in pre)
  body_meta.append(dict(row=i,id=ids[i].hex(),root=hs[i]['hashMerkleRoot'],count=len(pre),tx_ids=[q['tid'](t).hex()for t in ts],full_hashes=[q['txhash'](t).hex()for t in ts],coinbase_outputs=[t['value']for t in ts[0]['outputs']]))
 (out/'bodies.bin').write_bytes(raw)
 s=['namespace kaspa.active_sequence','priv fn restored655_lanes()->Vec<Lane>{[']
 for l in old['parent_lanes']:s.append(f'Lane{{id:{ha(l["id"])},key:{ha(l["key"])},tip:{ha(l["tip"])},last_blue:{l["score"]}}},')
 s+= [']}','priv fn restored655_parent_root()->Vec<u8>{'+ha(old['parent_root'])+'}','priv fn restored655_payload()->Vec<u8>{'+ha(old['parent_payload'])+'}','priv fn restored655_prev()->Vec<u8>{'+ha(old['parent_prev'])+'}','priv fn restored655_shortcut()->Vec<u8>{'+ha(old['parent_shortcut_seq'])+'}','priv fn restored655_sequence()->Vec<u8>{'+ha(old['past_sequence'])+'}','priv fn restored655_header_source()->Vec<u8>{'+ha(v['header_source'])+'}']
 # prior narrow tested roster plus exact actual original child660 only
 roster=(B/'roster.blood').read_text();a=' .None\n}\npriv fn expected_merges';assert roster.count(a)==1;roster=roster.replace(a,f' if row==660{{return .Some({ha(ids[660].hex())})}}\n'+a);idx=roster.rfind(' .None\n}');roster=roster[:idx]+' if selected==657&&child==660{return .Some([])}\n'+roster[idx:]
 body=f'namespace kaspa.archive_virtual_selection\npriv fn narrow_virtual_wire_pin()->Vec<u8>{{{ha(sha(raw))}}}\npriv fn narrow_virtual_wire_size()->u64{{{len(raw)}}}\n'
 f=dict(scope='Actual original p657 narrow reauthentication and singleton virtual result actual children660/661; original prior lane checkpoint from distinct equal-state/sequence sibling656 rebound to655 header. No full body/state replay, no current or physical status.',original=sha(src.read_bytes()),header_source=v['header_source'],prior_commit_fixture=sha((V/'FIXTURES.json').read_bytes()),prior_commit_source=sha((V/'SOURCE-SHA256.txt').read_bytes()),prior_body_package=sha((B/'PACKAGE-SHA256.txt').read_bytes()),prior_body_receipt=sha((B/'VERIFICATION.json').read_bytes()),prior_anchor=sha((A/'FIXTURES.json').read_bytes()),wire_size=len(raw),wire_sha256=sha(raw),body_rows=body_meta,lane_seed_656=old,virtual_657=new,commit_route=route,actual_child_660=dict(id=hs[660]['hash'],root=hs[660]['utxoCommitment'],sequence=hs[660]['acceptedIdMerkleRoot'],blue=hs[660]['blueScore'],daa=hs[660]['daaScore'],bits=hs[660]['bits']),actual_child_661=hs[661]['hash'])
 # Independent original chain-qualification failures are explicit model mutations.
 # 0 exact, 1 root, 2 seq, 3 reward, 4 pruning, 5 selected-order, 6 own, 7 SMT error
 for p,t in ((H/'seed_pins.blood','\n'.join(s)+'\n'),(H/'roster.blood',roster),(H/'pins.blood',body),(H/'FIXTURES.json',json.dumps(f,sort_keys=True,indent=2)+'\n')):
  if write:p.write_text(t)
  else:assert p.read_text()==t
 print('original seven exact bodies',len(raw),'bytes; actual 660/661 virtual commitments',new['root'],new['sequence'],flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--write',action='store_true');a=p.parse_args();main(a.out,a.write)
