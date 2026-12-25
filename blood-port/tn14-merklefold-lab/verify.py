#!/usr/bin/env python3
"""Offline actual digest differential: pinned Rust fold + independent hash implementations."""
import argparse, hashlib, os, random, re, shutil, subprocess, sys, tempfile
from collections import Counter
from pathlib import Path
from reference_hashes import digest
import blake3

HERE=Path(__file__).resolve().parent
PIN='6b0d07414a159e290b6dcd7c384b22bf8b6e82ed289a11dcf34e6b0686206bdb'
PQ_PIN='b7c580bc584ea28837aa052c368148266d38e0d76949ec3dade1b618d9ead3fd'

def oracle(path):
    data=path.read_bytes();assert hashlib.sha256(data).hexdigest()==PIN
    src=data.decode()
    start=src.index('opcode OpMerkleFold<0xe4, 1>(self, vm) {')+len('opcode OpMerkleFold<0xe4, 1>(self, vm) {')
    body=src[start:src.index('    }\n    opcode OpFieldDefine<0xe5',start)]
    price=src[src.index('    fn chain_step_units('):src.index('    fn hash(self,')]
    const=re.search(r'const CHAIN_UNITS_PER_BLOCK:[^=]+=.*?;',src)[0]
    template=(HERE/'oracle.template.rs').read_text()
    return template.replace('/*UPSTREAM_BODY*/',body).replace('/*STEP_PRICE*/',price).replace('/*PRICE_CONSTANTS*/',const)

def cases():
 rng=random.Random(0xe14645c)
 def b(n):return bytes(rng.randrange(256) for _ in range(n))
 for t in range(4):
  # Identical seeds and siblings cross all four hash algorithms.
  yield (1,0,0,t,b'prefix00',b(32),b'',0)
  yield (1,0,0,t,b'',b(1),b'',0)
  for n in (1,7,16,31,32):
   for k in (1,3):
    yield (1,0,k,t,b'',b(n),b'',10000000)
    yield (1,7,k,t,b'',b(n),b(k*n),10000000)
    yield (1,6,k,t,b(12),b(n),b(k*n),10000000)
   yield (1,4294967295,1,t,b(4),b(n),b'',10000000)
   yield (1,4294967294,2,t,b(12),b(n),b'',10000000)
  # Hash block boundaries, including SHA-256's padding transitions.
  for plen in (23,24,25,31,32,33,87,88,89,95,96,97,960,4096):
   yield (1,123,2,t,b(plen),b(32),b'',10000000)
  # Shift boundary with k=63,64,65: data order and encoded parent address.
  yield (1,4294967295,66,t,b(8),b(2),b(132),10000000)
  yield (1,9223372036854775807,66,t,b'',b(2),b(132),10000000)
  yield (1,0,128,t,b'',b(32),b(4096),10000000)
  # Invalid gate results and exact budget boundaries.
  yield (0,0,1,t,b'',b(32),b'',10000000)
  yield (1,-1,1,t,b'',b(32),b'',10000000)
  yield (1,0,-1,t,b'',b(32),b'',10000000)
  yield (1,0,1,t,b'',b'',b'',10000000)
  yield (1,0,1,t,b'',b(32),b(31),10000000)
  yield (1,0,1,t,b(3),b(32),b'',10000000)
  yield (1,0,1,t,b(7),b(32),b(32),10000000)
  yield (1,4294967295,2,t,b(4),b(32),b'',10000000)
  for budget in ([1200,900,800,1100][t]-1,[1200,900,800,1100][t]):
   yield (1,0,1,t,b'',b(32),b'',budget)
 for i in range(32):
  n=rng.randint(1,32);k=rng.randint(1,8);t=rng.randrange(4);idx=rng.randint(0,2**32-k)
  prefix=b(rng.randint(8,96)) if i%2 else b''
  yield (1,idx,k,t,prefix,b(n),b(k*n) if i%3 else b'',10000000)
 yield (1,0,1,4,b'',b(32),b'',10000000)
def toline(c):
 return ' '.join(str(x) if not isinstance(x,bytes) else x.hex() or '-' for x in c)

def independent(case):
 active,idx,steps,t,p,x,s,budget=case
 if not active:return (1,0,b'')
 n=len(x);tree=bool(s)
 if t not in range(4) or not 1<=n<=32 or idx<0 or steps<0:return (2,0,b'')
 if tree and len(s)!=steps*n:return (2,0,b'')
 if p and (len(p)<(8 if tree else 4) or (idx>=2**32 or steps>=2**32 if tree else idx+steps>2**32)):return (2,0,b'')
 block=(128,64,64,64)[t];pad=9 if t==3 else 0
 charge=max(1,(len(p)+n*(2 if tree else 1)+pad+block-1)//block)*[1200,900,800,1100][t]*steps
 charge=min(charge,2**64-1)
 if charge>budget:return (3,0,b'')
 for i in range(steps):
  if tree:
   pre=p[:-8]+(i+1).to_bytes(4,'big')+(idx>>(i+1)).to_bytes(4,'big') if p else b''
   sibling=s[i*n:(i+1)*n]
   payload=pre+(sibling+x if (idx>>i)&1 else x+sibling)
  else:
   pre=p[:-4]+(idx+i).to_bytes(4,'big') if p else b''
   payload=pre+x
  x=digest(t,payload)[:n]
 return (0,charge,x)
def lit(v):return '['+','.join(map(str,v))+']' if isinstance(v,bytes) else str(v)
def tests(data,results):
 out=['namespace kaspa.tn14_fold']
 for i,(c,r) in enumerate(zip(data,results)):
  code,unit,d=r; args=', '.join(['true' if c[0] else 'false']+[lit(x) for x in c[1:]])
  out.append('test "compiled Rust MerkleFold case '+str(i)+'" {')
  if code==0:out.extend([f'let .Ok(v)=execute({args}) else {{assert false;return}}',f'assert v.digest == {lit(d)}',f'assert v.opcode_units == {unit}'])
  else:
   reason=['','InvalidOpcode','Shape','Resource'][code]
   out.append(f'assert execute({args}) is .Err(.Preflight(.{reason}))')
  out.append('}')
 return '\n'.join(out)+'\n'

def main():
 ap=argparse.ArgumentParser(description=__doc__)
 ap.add_argument('--source',required=True,type=Path)
 ap.add_argument('--rustc',default='rustc');ap.add_argument('--blood',default='blood')
 args=ap.parse_args()
 assert blake3.__version__=='1.0.8'
 pq=HERE.parent/'tn14-pq-script-lab/pq_gate.blood';assert hashlib.sha256(pq.read_bytes()).hexdigest()==PQ_PIN
 env=dict(os.environ,BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1')
 def run(cmd,**kw):return subprocess.run(cmd,check=True,env=env,**kw)
 with tempfile.TemporaryDirectory(prefix='tn14-fold-') as t:
  t=Path(t);pkg=t/'pkg';pkg.mkdir()
  for f in HERE.glob('*.blood'):shutil.copy(f,pkg/f.name)
  shutil.copy(pq,pkg/pq.name)
  (t/'oracle.rs').write_text(oracle(args.source))
  run([args.rustc,'--version'])
  run([args.rustc,'--edition=2024','-A','warnings','-C','debug-assertions=yes',t/'oracle.rs','-o',t/'oracle'])
  data=list(cases())
  res=run([t/'oracle',sys.executable,HERE/'reference_hashes.py'],input='\n'.join(map(toline,data))+'\n',capture_output=True,text=True)
  actual=[(int(a),int(b),b'' if v=='-' else bytes.fromhex(v)) for a,b,v in map(str.split,res.stdout.splitlines())]
  assert actual==[independent(c) for c in data]
  print(f'{len(data)} public synthetic decoded-operand cases; compiled exact Rust fold == independent Python fold',flush=True)
  print('outcomes',dict(Counter(r[0] for r in actual)),'successful hash steps',sum(c[2] for c,r in zip(data,actual) if r[0]==0),flush=True)
  print('successful digest algorithms',dict(Counter(c[3] for c,r in zip(data,actual) if r[0]==0)),flush=True)
  (pkg/'oracle_tests.blood').write_text(tests(data,actual))
  for command in (['--version'],['check'],['lint'],['test','--engine','vm'],['test','--engine','native']):
   run([args.blood,'--db',t/'db',*command],cwd=pkg)
if __name__=='__main__':main()
