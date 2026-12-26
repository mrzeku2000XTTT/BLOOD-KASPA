from pathlib import Path
import json,argparse
H=Path(__file__).resolve().parent;v=lambda x:'['+','.join(map(str,x))+']'
def gen(write):
 f=json.load(open(H/'FIXTURES.json'));r=json.load(open(H/'RUST-REFERENCE.json'));a=f['virtual_657'];b=f['commit_route'];s=['namespace kaspa.archive_virtual_selection']
 for name,x in [('root',a['root']),('seq',a['sequence']),('state',a['state_digest']),('delta',b['diff']),('before',b['before']),('after',b['after'])]:s.append('priv fn virtual_'+name+'_pin()->Vec<u8>{'+v(bytes.fromhex(x))+'}')
 q=r['qualification'];z=r['virtual'];assert q[0]['trace'][:4]==[12,13,14,16] and q[0]['trace'][4:]==list(range(1,9));assert [x['gate']for x in q]==list(range(7));assert z[0]['trace']==[20,21,22,23,24,25,31,32,33,8]
 s+=['priv fn original_qualification_trace(n:u64)->Vec<u64>{match n{'+','.join(f'{x["mode"]}=>{v(x["trace"][:4] if x["mode"]==0 else x["trace"])}'for x in q)+',_=>[]}}','priv fn original_chain_batch()->Vec<u64>{'+v(q[0]['trace'][4:])+'}','priv fn original_virtual_calc()->Vec<u64>{'+v(z[0]['trace'][:6])+'}','priv fn original_virtual_batch()->Vec<u64>{'+v(z[0]['trace'][6:])+'}']
 p=H/'vectors.blood';t='\n'.join(s)+'\n';p.write_text(t)if write else None
 if not write:assert t==p.read_text()
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--write',action='store_true');gen(p.parse_args().write)
