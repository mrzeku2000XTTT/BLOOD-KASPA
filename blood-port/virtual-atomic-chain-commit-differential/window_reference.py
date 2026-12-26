#!/usr/bin/env python3
from pathlib import Path
import hashlib,json,runpy,sys,argparse,subprocess,os
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent;sha=lambda b:hashlib.sha256(b).hexdigest()
Q=P/'contextual-rust-reference-differential'
assert sha((Q/'SOURCE-SHA256.txt').read_bytes())=='9c247f7420b93fca90ff8826abd64854f5a02d88bd032d1c69f8f2b91579774d'
for l in (Q/'SOURCE-SHA256.txt').read_text().splitlines():
 d,k=l.split(maxsplit=1);assert sha((Q/k).read_bytes())==d,k
sys.path.insert(0,str(Q))
prior=runpy.run_path(str(Q/'run_reference.py'),run_name='prior_original_windows')
def fixture(o):
 h,e,*_=prior['load_inputs']();n=662;h=h[:n];e=e[:n];ix={v['hash']:i for i,v in enumerate(h)};v=lambda x:' '.join(map(str,[len(x)]+list(x)))
 lines=['KBVWND01',str(n)]
 for i,g in enumerate(h):
  direct=[ix[x]for x in g['parentsByLevel'][0]]if i else []
  q=e[i];sp=q['selected']if i else n;blue=q['blue']if i else [];red=q['red']if i else []
  pp=ix[g['pruningPoint']]if i else n
  lines.append(' '.join(map(str,[g['hash'],g['bits'],g['timestamp'],g['blueScore'],g['blueWork'].zfill(48),g['daaScore'],pp,sp]))+' '+v(direct)+' '+v(blue)+' '+v(red))
 b=('\n'.join(lines)+'\n').encode();(o/'input.txt').write_bytes(b)
 return h,e,sha(b)
def stage(o):
 prior['stage'](R,o)
 old=(Q/'reference.rs').read_text();a=old[:old.index('fn main(){')];b=old[old.index('fn main(){'):old.index(' let dc=Cache::new();let pc=Cache::new();')]
 b=b.replace('Some("KBCDIF01")','Some("KBVWND01")').replace('assert_eq!(n,5001)','assert_eq!(n,662)')
 b+='''
 assert!(it.next().is_none());
 for row in [602usize,603,604,656,657]{
  let x=&inp[row];let g=GhostdagData{blue_score:x.h.score+1,blue_work:x.h.work+calc_work(x.h.bits),selected_parent:x.h.hash,mergeset_blues:Arc::new(vec![x.h.hash]),mergeset_reds:Arc::new(vec![]),blues_anticone_sizes:Arc::new(HashMap::new())};
  let wm=make_wm(&s,&gen_cfg,Cache::new(),Cache::new(),false);let(d,b,p,pw)=wm.run_row(&g).unwrap();
  let ds=window_rows(&d.window,&ix);let ps=window_rows(&pw,&ix);assert!(d.mergeset_non_daa.is_empty());
  println!("{} {} {} {} {} {:?} {:?}",row,g.blue_score,g.selected_parent,b,d.daa_score,ds,ps);
  println!("PMT {} {}",row,p);
 }
}
'''
 # Prior Hash display and Uint192+calc_work types are exact original adapters.
 (o/'reference.rs').write_text(a+b)
def main(o,rust,write):
 o.mkdir(parents=True,exist_ok=True);h,e,pin=fixture(o);stage(o)
 subprocess.run([str(rust.resolve()),'--edition=2024','-C','opt-level=1','-C','debuginfo=0',str(o/'reference.rs'),'-o',str(o/'reference')],env=dict(os.environ,RUSTC_BOOTSTRAP='1'),check=True)
 raw=subprocess.check_output([str(o/'reference'),str(o/'input.txt'),str(o)]);(o/'output.txt').write_bytes(raw);ls=raw.decode().splitlines();reports=[]
 for i,row in enumerate([602,603,604,656,657]):
  a=ls[2*i];left,ds,ps=a.split('[',2);r,bs,selected,bits,daa=left.split();ds=json.loads('['+ds.strip());ps=json.loads('['+ps.strip());_,r2,pmt=ls[2*i+1].split()
  assert int(r)==int(r2)==row and int(bs)==h[row]['blueScore']+1 and int(daa)==h[row]['daaScore']+1 and selected==h[row]['hash']
  q=dict(row=row,blue=int(bs),daa=int(daa),bits=int(bits),pmt=int(pmt),daa_samples=ds,pmt_samples=ps,selected=h[row]['hash'],non_daa=[])
  if row in (602,657):
   for n in ((603,604)if row==602 else (660,661)):
    x=e[n];assert x['selected']==row and x['blue']==[row] and x['red']==[]
    assert (q['bits'],q['daa'],q['pmt'],ds,ps)==(x['bits'],x['daa'],x['pmt'],x['daa_samples'],x['pmt_samples'])
  reports.append(q)
 result=dict(input_sha256=pin,output_sha256=sha(raw),reference_source_sha256=sha((o/'reference.rs').read_bytes()),prior_ledger=sha((Q/'SOURCE-SHA256.txt').read_bytes()),actual_sole_childs=[603,604,660,661],hypothetical_sole_parent=[603,604,656],cases=reports)
 z=json.dumps(result,indent=2,sort_keys=True)+'\n';p=H/'WINDOWS.json'
 if write:p.write_text(z)
 else:assert p.read_text()==z
 print(z)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',required=True,type=Path);a.add_argument('--rustc',required=True,type=Path);a.add_argument('--write',action='store_true');x=a.parse_args();main(x.stage,x.rustc,x.write)
