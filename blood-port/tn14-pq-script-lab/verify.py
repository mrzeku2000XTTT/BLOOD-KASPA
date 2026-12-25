#!/usr/bin/env python3
"""Compile exact pinned TN14 pre-execution opcode checks with typed operand stubs."""
import argparse, hashlib, itertools, os, random, re, shutil, subprocess, tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
PINS={
'mod.rs':'6b0d07414a159e290b6dcd7c384b22bf8b6e82ed289a11dcf34e6b0686206bdb',
'sighash_type.rs':'5ecfca02a95bac103f108fb5633453b98695f269f2bc491383abb0e21aa76916',
'sphincs_plus.rs':'cbc9aa4345ca23ca8d14099cc61f70025c128bc5e7c5e0d6b99f124d70cd76ee',
'wots_c.rs':'b01f24fe3d6b0e3498e2ff7683c6cfdb25d8a0487ab2cb33e7394c2a888781e6',
'wots_c_params.rs':'0f33f49d01bbee426fe5869b6d92cfd1c71fdef7349c1c042fb070c0ca756187',
}
def load(src):
 d={}
 for path,h in PINS.items():
  b=(src/path).read_bytes()
  assert hashlib.sha256(b).hexdigest()==h, f'bad pin {path}'
  d[path]=b.decode()
 return d
def cut(s,a,b):return s[s.index(a):s.index(b,s.index(a))]
def oracle(d):
 op=d['mod.rs']; sph=d['sphincs_plus.rs']; sig=d['sighash_type.rs']; wots=d['wots_c.rs']; param=d['wots_c_params.rs']
 s=cut(sph,'#[derive(Debug','    pub(super) fn verify(').replace('pub(super) ','')+'}\n'
 sigs=cut(sig,'pub const SIG_HASH_ALL','#[derive(Debug')+'\nstruct SigHashType(u8);\nimpl SigHashType {\n'+cut(sig,'    pub fn from_u8','impl fmt::Display')
 p=param+'\n'+cut(wots,'pub(super) const TARGET_SUM','/// A fixed-key').replace('pub(super) ','')
 price=re.search(r'const WOTS_C_SCRIPT_UNITS:[^;]+;',op)[0]+'\n'+re.search(r'const CHAIN_UNITS_PER_BLOCK:[^=]+=.*?;',op)[0]
 chain='impl HashOpcodePricing {\n'+cut(op,'    fn chain_step_units','    fn hash(self')+'}\n'
 names=['OpSphincs','OpSigHash','OpWotsC','OpUnknown222','OpUnknown223','OpBlake2s','OpFieldAdd','OpFieldSub','OpFieldMul','OpMerkleFold','OpFieldDefine']
 acts=[]
 for i,name in enumerate(names,219):
  mark=op.index('opcode '+name+'<')
  assert re.search(r'<'+'0x'+f'{i:x}',op[mark:mark+70])
  if i in (222,223):
   deny=op[mark:op.index('\n',mark)].split('(self, vm) ')[1]
   acts.append(f'{i}=>return {deny},');continue
  begin=op.index('if !vm.pq_opcodes_enabled',mark)
  guard=op[begin:op.index('}',begin)+1] # first brace inside interpolated format; use closing line instead
  guard=op[begin:op.index('\n        }',begin)+10]
  assert guard.strip().endswith('}')
  acts.append(f'{i}=>{{{guard}}},')
 def body(a,b):
  mark=op.index('opcode '+a+'<')
  start=op.index('{',mark)+1
  return op[start:op.index(b,start)]
 w=body('OpWotsC','vm.dstack.push_item(wots_c::verify').replace('let msg_hash =','let msg_hash: &[u8; WORD_SIZE] =').replace('let pubkey =','let pubkey: &[u8; PUBLIC_KEY_SIZE] =').replace('let signature = signature','let signature: &[u8; SIGNATURE_SIZE] = signature')
 subs={'SPHINCS':s,'SIGHASH':sigs,'WOTS_LENGTHS':p,'PRICING':price,'CHAIN_PRICE':chain,
 'SPHINCS_BODY':body('OpSphincs','let is_valid = parameter_set.verify'),
 'SIGHASH_BODY':body('OpSigHash','let hash = calc_schnorr_signature_hash'),
 'WOTS_BODY':w,'MERKLE_BODY':body('OpMerkleFold','let mut prefix = prefix.to_vec()'),'ACTIVATION':'\n'.join(acts)}
 code=(HERE/'oracle.template.rs').read_text()
 for k,v in subs.items():code=code.replace('/*'+k+'*/',v)
 return code
def cases():
 for en in (0,1):
  for op in range(219,230): yield (4,en,op)
  for ctx,n,b in itertools.product((0,1),(0,1,2),range(256)):yield (0,en,ctx,n,b)
  for t,ml,units in itertools.product(range(-1,13),(0,31,32,33),(0,661000,8910000)):yield (1,en,t,ml,units)
  for t,ml,pk,sig,units in itertools.product((-1,0,1),(31,32,33),(31,32,33),(1727,1728,1729),(138999,139000)):yield (2,en,t,ml,pk,sig,units)
  # Cross algorithms, block boundaries, empty siblings, high scalar overflow.
  for tag in (-1,0,1,2,3,4):
   for idx,steps,p,n,data in [(-1,1,0,32,0),(0,-1,0,32,0),(0,1,0,0,0),(0,1,0,33,0),(0,1,0,32,31),(0,1,0,32,32),(0,1,7,32,32),(0,1,8,32,32),(0,1,3,32,0),(0,1,4,32,0),(4294967295,1,4,32,0),(4294967295,2,4,32,0),(4294967296,1,8,32,32),(4294967295,1,8,32,32),(0,0,4,32,0),(1,9223372036854775807,0,32,0),(1,9223372036854775807,4,32,0),(1,9223372036854775807,0,32,1)]+[(0,2,p,32,0) for p in (23,24,25,31,32,33,87,88,89,95,96,97)]:
    for budget in (0,10000,18446744073709551615):yield (3,en,idx,steps,tag,p,n,data,budget)
 rng=random.Random(14)
 for _ in range(120):
  tag,idx,steps,p,n=rng.randrange(4),rng.randrange(2**32),rng.randrange(1,200),rng.randrange(130),rng.randrange(1,33)
  data=steps*n if rng.randrange(2) else 0
  yield (3,1,idx,steps,tag,p,n,data,rng.randrange(10**7))
REASONS=['OutsideScope','InvalidOpcode','Tag','NotInput','FlagLength','FlagValue','MessageLength','PublicKeyLength','SignatureLength','Resource','NeedsExecution','Shape']
def blood(cases,answers):
 # Array-driven tests reduce native code duplication. Each case still executes.
 lines=['namespace kaspa.tn14_pq', 'fn signed(v:u64)->i64 { if v <= 9223372036854775807 {return v.to_i64()}\n let x:i64 = (18446744073709551615-v).to_i64()\n return -1i64 - x }']
 for kind in range(5):
  rows=[(row[1:],ans) for row,ans in zip(cases,answers) if row[0]==kind]
  sig=['sighash','sphincs','wots','merkle','activation'][kind]
  conversions=[['bool','context','u64','u8'],['bool','i64','u64','u64'],['bool','i64','u64','u64','u64','u64'],['bool','i64','i64','i64','u64','u64','u64','u64'],['bool','u8']][kind]
  for batch in range(0,len(rows),256):
   group=rows[batch:batch+256]
   n=len(conversions)
   lines+=[f'test "{sig} compiled pinned opcode prefix cases {batch}" {{',
           'let rows: Vec<Vec<u64>> = [']
   for row,ans in group:lines.append('['+','.join(map(str,[x%(1<<64) for x in row]+list(ans)))+'],')
   lines+= [']','for r in rows {']
   args=', '.join(f'r[{i}] != 0' if t=='bool' else f'if r[{i}] != 0 {{.TransactionInput}} else {{.NoTransactionInput}}' if t=='context' else f'signed(r[{i}])' if t=='i64' else f'r[{i}]' if t=='u64' else f'r[{i}].to_{t}()' for i,t in enumerate(conversions))
   if kind==4:args='r[1].to_u8(),r[0]!=0'
   lines.append(f'let v = {sig}({args})')
   expr='v' if kind==4 else 'v.reason'
   condition=' || '.join(f'(r[{n}] == {code} && {expr} == .{REASONS[code]})' for code in sorted({a[0] for _,a in group}))
   lines.append('assert '+condition)
   if kind!=4:lines.append(f'assert v.units == r[{n+1}]')
   lines.extend(['}','}'])
 return '\n'.join(lines)+'\n'
def main():
 ap=argparse.ArgumentParser(description=__doc__)
 ap.add_argument('--source',type=Path,required=True);ap.add_argument('--rustc',default='rustc');ap.add_argument('--blood',default='blood');args=ap.parse_args()
 env=dict(os.environ,BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1')
 def run(cmd,**kw):return subprocess.run(cmd,env=env,check=True,**kw)
 with tempfile.TemporaryDirectory(prefix='tn14-pq-prefix-') as t:
  t=Path(t);p=t/'pkg';p.mkdir()
  for f in HERE.glob('*.blood'):shutil.copy(f,p/f.name)
  (t/'oracle.rs').write_text(oracle(load(args.source)))
  run([args.rustc,'--version']);run([args.rustc,'-A','warnings','--edition=2024',t/'oracle.rs','-o',t/'oracle'])
  c=list(cases());out=run([t/'oracle'],input='\n'.join(' '.join(map(str,row)) for row in c)+'\n',capture_output=True,text=True)
  ans=[tuple(map(int,line.split())) for line in out.stdout.splitlines()]
  assert len(c)==len(ans)
  from collections import Counter
  print('compiled upstream-prefix cases:',len(c),Counter(row[0] for row in c),flush=True)
  print('outcomes:',Counter(REASONS[a[0]] for a in ans),flush=True)
  (p/'parity_tests.blood').write_text(blood(c,ans))
  for command in (['--version'],['check'],['lint'],['test','--engine','vm'],['test','--engine','native']):
   run([args.blood,'--db',t/'db',*command],cwd=p)
if __name__=='__main__':main()
