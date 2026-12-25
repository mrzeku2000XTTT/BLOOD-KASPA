#!/usr/bin/env python3
"""Offline compiled upstream OpSigHash and canonical digest steps; synthetic fixture only."""
import argparse,hashlib,os,re,subprocess,shutil,tempfile
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('--sighash-sources',required=True,type=Path)
p.add_argument('--opcode-sources',required=True,type=Path)
p.add_argument('--hashers',required=True,type=Path)
p.add_argument('--native',action='store_true')
a=p.parse_args();here=Path(__file__).resolve().parent;repo=here.parent
def pin(path,sha):
 data=path.read_bytes();assert hashlib.sha256(data).hexdigest()==sha,path
 return data.decode()
s=pin(a.sighash_sources/'sighash.rs','b510118f3eedd2c9cd18ae872e6c1db9c26e9bd614eefc6bbd183f8ede5275ba')
ext=pin(a.sighash_sources/'hashing-mod.rs','dd044bbd2f7414b123dbee4c0bb91d7f0e002095a2cd272a8357ce9c759a25e4')
t=pin(a.opcode_sources/'sighash_type.rs','5ecfca02a95bac103f108fb5633453b98695f269f2bc491383abb0e21aa76916')
op=pin(a.opcode_sources/'mod.rs','6b0d07414a159e290b6dcd7c384b22bf8b6e82ed289a11dcf34e6b0686206bdb')
hasher=pin(a.hashers,'b3124b9b25dde0af11f4fa989e10a0abc2b06ea25571e3564de24cbca0deb6ce')
assert 'struct TransactionSigningHash => b"TransactionSigningHash"' in hasher and '.hash_length(32)\n                        .key($domain_sep)' in hasher
ext=ext[ext.index('pub trait HasherExtensions'):]
flags=t[t.index('pub const SIG_HASH_ALL'):t.index('#[cfg(test)]')]
flags=flags.replace(', Serialize, Deserialize','').replace('#[cfg_attr(feature = "wasm32-sdk", wasm_bindgen)]','')
flags='use core::{fmt,ops::BitOr};\n'+flags
func=s[s.index('pub fn previous_outputs_hash'):s.index('pub fn calc_ecdsa_signature_hash')]
body=op[op.index('opcode OpSigHash<0xdc, 1>(self, vm) {'):op.index('opcode OpWotsC<0xdd, 1>')].split('{',1)[1].strip()
assert body.endswith('}')
body='{'+body
rust=(here/'oracle.rs.in').read_text().replace('HASHER_EXTENSIONS',ext).replace('SIGFLAGS',flags).replace('SIGHASH_FUNCTIONS',func).replace('OPCODE_BODY',body)
cases=[(v,m,i,1,1,[f]) for v in (0,1) for m in range(4) for i in (0,1) for f in (1,2,4,129,130,132)]
cases += [(0,0,0,0,1,[3]),(0,0,2,1,1,[1]),(0,0,0,1,0,[]),(0,0,0,1,1,[]),(0,0,0,1,1,[1,0]),(0,0,0,1,1,[3])]
def arr(b):return '['+','.join(str(x) for x in b)+']'
# Separate Python encoding, independent of source extraction and Rust/OpenSSL.
def reference(v,m,i,flag):
 h=lambda b:hashlib.blake2b(b,digest_size=32,key=b'TransactionSigningHash').digest()
 le=lambda a,n:a.to_bytes(n,'little')
 op=[bytes(32)+le(j,4) for j in range(2)]
 seq=[0,1]; vals=[50,60]; scripts=[b'\xdc\x87',b'\xdc\x87']; versions=[0,0]
 outputs=[10,20]; lock=gas=0; subnet=bytearray(20); payload=b''
 if m==1:outputs.pop();vals[1]=700;versions[1]=1
 if m==2:subnet[1]=7;gas=123;payload=bytes([9,8,7])
 if m==3:seq[0]=2**64-1;lock=500000000001;outputs[1]=37;scripts[0]+=bytes([81])
 spk=lambda v,b:le(v,2)+le(len(b),8)+b
 oh=[le(x,8)+spk(0,b'\x51')+(b'\0' if v else b'') for x in outputs]
 anyone=bool(flag&128); base=flag&7; z=bytes(32)
 pre=le(v,2)+(z if anyone else h(b''.join(op)))+(z if anyone or base!=1 else h(b''.join(le(x,8) for x in seq)))
 if v==0:pre+=(z if anyone else h(b'\1\1'))
 pre+=op[i]+spk(versions[i],scripts[i])+le(vals[i],8)+le(seq[i],8)+(b'\1' if v==0 else b'')
 pre+=(z if base==2 or (base==4 and i>=len(oh)) else h(oh[i] if base==4 else b''.join(oh)))
 pre+=le(lock,8)+bytes(subnet)+le(gas,8)+(z if not any(subnet) and not payload else h(le(len(payload),8)+payload))+bytes([flag])
 return h(pre)
with tempfile.TemporaryDirectory(prefix='tn14-pq-digest-') as tmp:
 w=Path(tmp);(w/'oracle.rs').write_text(rust)
 rustc=os.environ.get('RUSTC','rustc');print(subprocess.check_output([rustc,'--version'],text=True).strip(),flush=True)
 subprocess.run([rustc,'--edition','2024','-Awarnings',str(w/'oracle.rs'),'-o',str(w/'oracle')],check=True)
 stdin=''.join(' '.join(map(str,[v,m,i,enabled,present,*flags]))+'\n' for v,m,i,enabled,present,flags in cases)
 out=subprocess.run([str(w/'oracle')],input=stdin,capture_output=True,text=True,check=True).stdout.splitlines();assert len(out)==len(cases)
 lines=['namespace kaspa.tn14_pq_sighash','''
fn fixture(v:u16,m:u8,i:u64)->InputContext{
    let tx=kaspa.txlab.Tx{version:v,inputs:[],
      outputs:[kaspa.txlab.Output{value:10,script_version:0,script:[81],has_covenant:false},
               kaspa.txlab.Output{value:20,script_version:0,script:[81],has_covenant:false}],
      lock_time:0,subnet:Vec.filled(20,0u8),gas:0,payload:[],storage_mass:0}
    let p:Vec<PriorOutput>=[]
    for j in 0..2 {
      tx.inputs.push(kaspa.txlab.Input{transaction_id:Vec.filled(32,0u8),index:j.to_u32(),signature_script:[],
          sequence:j,sigops:if v==0{1}else{0},budget:0})
      p.push(PriorOutput{txid:[0u8;32],index:j.to_u32(),amount:50+10*j,script_version:0,script:[220,135]})
    }
    if m==1{tx.outputs=[tx.outputs[0].clone()];p[1].amount=700;p[1].script_version=1}
    if m==2{tx.subnet[1]=7;tx.gas=123;tx.payload=[9,8,7]}
    if m==3{tx.inputs[0].sequence=std.u64.MAX;tx.lock_time=500000000001;tx.outputs[1].value=37;p[0].script.push(81)}
    let .Some(b)=kaspa.txlab.preimage(tx,0) else{assert false;return InputContext{tx_preimage:[],input_index:i,prev_outputs:[]}}
    InputContext{tx_preimage:move b,input_index:i,prev_outputs:move p}
}
fn expect(v:u16,m:u8,i:u64,f:u8,d:[u8]){
    let .Ok(s)=step(true,.Some(fixture(v,m,i)),[[99,100],[f]],32) else{assert false;return}
    assert s.used_script_units==32 && s.stack.len()==2 && s.stack[0]==[99,100] && s.stack[1]==d
}
''']
 for k,((v,m,i,enabled,present,flags),expected) in enumerate(zip(cases,out)):
  if k<96:
   result=bytes.fromhex(expected);assert result==reference(v,m,i,flags[0]),k
   if k%12==0:lines.append(f'test "compiled pinned v{v} context variation {m}" {{')
   lines.append(f'expect({v},{m},{i},{flags[0]},{arr(result)})')
   if k%12==11:lines.append('}')
  else:
   context=f'.Some(fixture({v},{m},{i}))' if i<2 else '.None'
   stk='[[99,100],'+arr(flags)+']' if present else '[]'
   lines.append(f'test "compiled negative {expected} {k}" {{assert step({str(bool(enabled)).lower()},{context},{stk},32) is .Err(.{expected})'+'}')
 lines+=['''
test "32-byte push respects resource budget and retains failure immutability" {
    let c=fixture(1,0,1)
    let stk:Vec<Vec<u8>>=[[99,100],[1]]
    assert step(true,.Some(c.clone()),stk,31) is .Err(.Resource)
    assert stk[0]==[99,100]&&stk[1]==[1]
    assert step(true,.Some(c),stk,32) is .Ok(_)
}
test "missing or mismatched canonical predecessor and index never return a digest" {
    let c=fixture(1,0,1)
    c.prev_outputs=[]
    assert step(true,.Some(c),[[1]],32) is .Err(.ContextMismatch)
    c=fixture(1,0,1);c.prev_outputs[1].index=0
    assert step(true,.Some(c),[[1]],32) is .Err(.ContextMismatch)
    c=fixture(1,0,1);c.prev_outputs[1].txid[0]=1
    assert step(true,.Some(c),[[1]],32) is .Err(.ContextMismatch)
    c=fixture(1,0,3)
    assert step(true,.Some(c),[[1]],32) is .Err(.ContextMismatch)
    c=fixture(1,0,1);c.tx_preimage.push(0)
    assert step(true,.Some(c),[[1]],32) is .Err(.UnsupportedCanonicalTx)
}
''']
 packages={'crypto':('script-crypto',['sighash','hash_ops']),'gate':('tn14-pq-script-lab',['pq_gate']),'tx':('core-workspace/txcodec',['tx','blake2','blake3']),'body':('core-workspace/body',['parse']),'merkle':('core-workspace/merkle',['branch','tree']),'opcode':(here.name,['opcode'])}
 for alias,(base,files) in packages.items():
  dst=w/alias;dst.mkdir()
  for f in files:shutil.copyfile(repo/base/(f+'.blood'),dst/(f+'.blood'))
  mf=re.sub(r'toolchain:"0.0.22"','',(repo/base/'package.blood').read_text())
  (dst/'package.blood').write_text(mf)
 (w/'opcode/fixtures_test.blood').write_text('\n'.join(lines))
 (w/'workspace.blood').write_text('Workspace {members:["crypto","gate","tx","body","merkle","opcode"],toolchain:"0.0.22"}\n')
 print('96 actual compiled Rust digests + independent hashlib parity; 6 exact upstream opcode failures; 6 local context/budget failures',flush=True)
 env={**os.environ,'BLOOD_TOOLCHAIN_AUTO':'0','BLOOD_OFFLINE':'1','BLOOD_NO_VERDICT_CACHE':'1'}
 for cmd in [['blood','check'],['blood','test','--engine','vm'],*([['blood','test','--engine','native','--dev']] if a.native else []),['blood','lint']]:
  subprocess.run(cmd,cwd=w,env=env,check=True)
