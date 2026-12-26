from pathlib import Path
import json,hashlib,argparse
H=Path(__file__).resolve().parent;sha=lambda b:hashlib.sha256(b).hexdigest()
def gen(report,write=False):
 r=json.load(open(report));f=json.load(open(H/'RUST-REFERENCE.json'));assert {k:v for k,v in r.items()if k!='observed_binary_sha256'}=={k:v for k,v in f.items()if k!='observed_binary_sha256'}
 assert r['deterministic_original_repeat'] and r['dispatch_cases']==360 and not r['actual_runtime_status'] and not r['actual_retention'] and not r['current_admission']
 hx=lambda s:str(list(bytes.fromhex(s)));pins={'source':'27a1673fe21f4bb2a01d1c04745a28d48737b0291a0ce3f47992eadd532c70a2'}
 for x in r['roles']:
  j=str(x['point']);pins.update({'role'+j:x['role_digest'],'descriptor'+j:x['descriptor'],'cover'+j:x['cover']})
 z='namespace kaspa.trusted_status\n'+''.join(f'priv fn pin_{k}()->Vec<u8>{{{hx(v)}}}\n'for k,v in pins.items());types=['namespace kaspa.trusted_status','priv fn dispatch_digest()->Vec<u8>{'+hx(r['dispatch_digest'])+'}','priv fn original_dispatch()->Vec<Vec<u64>>{[']
 for x in r['dispatch']:types.append(str(x)+',')
 types.append(']}');types.append('priv struct OriginalRole{point:u64,relay:u64,n:u64,full:u64,l0:u64,higher:u64,history:u64,only:u64,unkept:u64,proj:Vec<u8>,exists:Vec<u8>}');types.append('priv fn original_roles()->Vec<OriginalRole>{[')
 for x in r['roles']:types.append(f"OriginalRole{{point:{x['point']},relay:{x['relay']},n:{x['n']},full:{x['full']},l0:{x['level0']},higher:{x['higher']},history:{len(x['history'])},only:{x['history_only']},unkept:{x['unkept']},proj:{hx(x['projection_digest'])},exists:{hx(x['exists_digest'])}}},")
 types.append(']}');txt='\n'.join(types)+'\n'
 for n,s in [('pins.blood',z),('reference_vectors_tests.blood',txt)]:
  p=H/n
  if write:p.write_text(s)
  else:assert p.read_text()==s
 print('exact original status vectors',sha(txt.encode()),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--report',type=Path,required=True);p.add_argument('--write',action='store_true');a=p.parse_args();gen(a.report,a.write)
