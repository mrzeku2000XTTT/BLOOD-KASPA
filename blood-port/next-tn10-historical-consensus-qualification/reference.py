#!/usr/bin/env python3
import argparse,hashlib,importlib.util,json,sys,subprocess,tempfile
from pathlib import Path
H=Path(__file__).resolve().parent
def module(path,name):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
m=module(H/'make_qualification.py','qualification_inputs');p=m.p;sha=p.sha;hx=p.hx;le=p.le;blob=p.blob;hashes=p.hashes
U='dc018541a13ddf7f06eaae96d6f427eff57d3ab63302cfab3fc5bbbcd8bcd2a0';PR='672951c18621b507617b7a5e68bdae2ee0d29962357d092b879236b34886bcf4';CN='e972b0582b2e40566cb0fc1140da7cd7de88d681104a0b6b63d7a5b2e06d3a2e';POW='77054f42effae722d88dcccaeb938c7e4c1325ddd6465722317dee6700ea56e4'
def ref(repo,reference,rustc=None):
 data,g,a,raw,hp=m.generate(repo,reference);heads=[r['header']for r in a];ids=[hx(h['hash'])for h in heads];ix={h:i for i,h in enumerate(ids)}
 selected=[0]+[max((ix[hx(x)]for x in r['parentsByLevel'][0]),key=lambda j:(int(heads[j]['blueWork'],16),ids[j]))for r in heads[1:]]
 samples=[0];points=[0]
 for i in range(1,len(heads)):
  sp=selected[i];prior=samples[sp];score=heads[i]['blueScore'];sample=sp if sp!=0 and heads[sp]['blueScore']//200>heads[prior]['blueScore']//200 else prior
  self_sample=score//200>heads[sp]['blueScore']//200;cur=sample;steps=1
  while cur:
   if score-heads[cur]['blueScore']>=450 or(self_sample and steps==3)or cur==points[sp]:break
   cur=samples[cur];steps+=1
  points.append(cur);samples.append(sample);assert ids[cur].hex()==heads[i]['pruningPoint']
 if rustc:
  exact=p.pin(reference/'consensus/src/processes/pruning.rs',PR).decode()
  meth=lambda name:extract(exact,name)
  code=(H/'pruning-oracle.template.rs').read_text().replace('/*METHODS*/','\n'.join(meth(n)for n in ('expected_header_pruning_point','is_pruning_sample','finality_score')))
  with tempfile.TemporaryDirectory(prefix='qualify-pruning-')as t:
   d=Path(t);f=d/'prune.rs';f.write_text(code);exe=d/'prune';subprocess.run([rustc,'--edition=2024',f,'-o',exe],check=True)
   feed='\n'.join(f'{heads[i]["blueScore"]} {selected[i]} {points[i]}'for i in range(len(heads)))+'\n'
   out=subprocess.run([exe],input=feed,text=True,capture_output=True,check=True).stdout.splitlines();assert out==[f'{samples[i]} {points[i]}'for i in range(1,len(heads))]
  print('compiled exact pinned pruning sample/point methods',len(out),'actual original post-genesis rows',flush=True)
 f=repo/'pow-validation/generate.py';z=p.pin(f,POW).decode().split('# Published fixed custom-cSHAKE sample',1)[0];env={'__file__':str(f),'__name__':'pow_reference_fixture'};argv=sys.argv;sys.argv=[str(f)]
 try:exec(compile(z,'fixed_pow_reference','exec'),env)
 finally:sys.argv=argv
 q=b'KBQPOW01'
 for i in (688,690,687,689,691,692):
  h=heads[i].copy();h['parents']=[{'parentHashes':l}for l in h['parentsByLevel']]
  pre=hashlib.blake2b(env['header_bytes'](h,True),key=b'BlockHash',digest_size=32).digest();pow,_=env['pow_value'](pre,h['timestamp'],h['nonce'])
  assert int.from_bytes(pow,'little')>env['decode'](h['bits'])
  q+=le(i)+blob(ids[i])+blob(pre)+blob(pow)
  print('original immutable fixed nonce',i,'pre',pre.hex(),'pow',pow.hex(),'target failure',flush=True)
 pp=sha(q);assert selected[691]==688 and points[691] in range(1,692)
 x=heads[691];par=heads[688];ordered=[688,690,687,689]
 pins=['1cf2dc55f86fe90b15e86eb7be9cb651888196d870befc709f8170cd4904fb5e','c58d779cc5a2aef0cb7ba08d21542beb7fa56191074b2401335fde55b305f9a4','8409dbbd2034e7c82ffcb7edf1859358fa6db06208e1d0ee74d3b8e876a40a37','03e8934b170fb88b5509358bba9d6a95b5bcc0a03eb818c4ffc920be963636b4']
 d=b'KBQREV01'+b''.join(blob(k)for k in(sha(data),hp,pp,ids[688],ids[691],hx(par['utxoCommitment']),hx(x['utxoCommitment']),hx(par['acceptedIdMerkleRoot']),hx(x['acceptedIdMerkleRoot']),ids[points[691]],*[hx(k)for k in pins]))+le(points[691])+le(samples[691])+le(selected[691])+le(4)+b''.join(le(i)for i in ordered)
 expected=sha(d);print('qualification context pin',hp.hex(),'fixed Pow pin',pp.hex(),'pruning row',points[691],'sample',samples[691],'qualification digest',expected.hex(),flush=True)
 return dict(data=data,g=g,archive=a,raw=raw,header_pin=hp,pow_pin=pp,expected=expected,pruning=points[691],sample=samples[691],ids=ids)
def extract(src,n):
 import re
 m=re.search(r'fn '+n+r'(?:<[^\n]*?>)?\(',src);assert m,n;i=src.index('{',m.start())+1;d=1
 while d:d+=(src[i]=='{')-(src[i]=='}');i+=1
 return src[m.start():i]
def main():
 q=argparse.ArgumentParser();q.add_argument('--repo',type=Path,required=True);q.add_argument('--reference',type=Path,required=True);q.add_argument('--rustc',default='rustc');a=q.parse_args();ref(a.repo,a.reference,a.rustc)
if __name__=='__main__':main()
