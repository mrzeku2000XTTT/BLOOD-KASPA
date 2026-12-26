#!/usr/bin/env python3
"""Public-only independent affine CKDpub oracle and pinned Kaspa SDK
public test vectors. No seed, mnemonic, private scalar derivation, secret
material or signing. Uses Python standard-library SHA/HMAC/RIPEMD."""
from pathlib import Path
import argparse,hashlib,hmac,json,re,sys
H=Path(__file__).resolve().parent;R=H.parent.parent
P=(1<<256)-(1<<32)-977
N=0xfffffffffffffffffffffffffffffffebaaedce6af48a03bbfd25e8cd0364141
G=(0x79be667ef9dcbbac55a06295ce870b07029bfcdb2dce28d959f2815b16f81798,0x483ada7726a3c4655da4fbfc0e1108a8fd17b448a68554199c47d08ffb10d4b8)
AL='123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz'
VERS={'kpub':0x038f332e,'ktub':0x0390a241,'xpub':0x0488b21e,'tpub':0x043587cf,'ypub':0x049d7cb2,'zpub':0x04b24746}
REF={
'wallet/bip32/src/xpublic_key.rs':'f5a1fc1e9f1a3a4bf2ebf357b60a783488056e5af985e27b3e72966597a128df',
'wallet/bip32/src/public_key.rs':'da514a270c2d504c3171875794de08cb470babdcc9dcd6ce0f8bd32077d5fdef',
'wallet/bip32/src/xkey.rs':'23d6f72bea157c0c0a1ec90e6af20c1b788bd097181d000e79635d5aa163d718',
'wallet/bip32/src/prefix.rs':'f4bd2b49a2c7c093b5f7b350eff3f5612d352bd9a9fbd54b329c7f4ab2603436',
'wallet/bip32/src/child_number.rs':'e5ed43a443f8947ecb904decd6c2c4f817f7856935ff21e35cbce4a6f6a3bbb4',
'wallet/bip32/src/address_type.rs':'60c30ec3d272bfbfc55ab020949328f6f64c3aadcdcdafad006c90e8cc34f258',
'wallet/keys/src/derivation/gen1/hd.rs':'71fa7d1793215533ba89ea09820e639fa41cbce55b3a631e4ae74fd8b2867a84',
'wallet/core/src/compat/gen1.rs':'34b48f7b65e81932927a3578f75fbc7e6996684949f47b3e73d4aa44366141df',
'wallet/core/src/tests/keys.rs':'40e59787763501bc25480113557792f4ac4fd0aace8ed3229f90a5be75dca491'}
def sha(x):return hashlib.sha256(x).digest()
def fp(x):return hashlib.new('ripemd160',sha(x)).digest()[:4]
def be(n,w):return n.to_bytes(w,'big')
def base_encode(payload):
 b=payload+sha(sha(payload))[:4];v=int.from_bytes(b,'big');out=''
 while v:v,r=divmod(v,58);out=AL[r]+out
 return '1'*(len(b)-len(b.lstrip(b'\0')))+out
def base_decode(text):
 assert text[:4]in VERS
 v=0
 for c in text:v=v*58+AL.index(c)
 b=v.to_bytes(82,'big');assert b[78:]==sha(sha(b[:78]))[:4] and base_encode(b[:78])==text;b=b[:78]
 assert int.from_bytes(b[:4],'big')==VERS[text[:4]]
 return dict(version=text[:4],depth=b[4],parent=b[5:9],child=int.from_bytes(b[9:13],'big'),chain=b[13:45],pub=b[45:])
def enc(k,version=None):
 return base_encode(be(VERS[version or k['version']],4)+bytes([k['depth']])+k['parent']+be(k['child'],4)+k['chain']+k['pub'])
def lift(b):
 assert len(b)==33 and b[0]in (2,3)
 x=int.from_bytes(b[1:],'big');assert x<P
 y=pow((x*x*x+7)%P,(P+1)//4,P);assert y*y%P==(x*x*x+7)%P
 if y%2!=b[0]-2:y=P-y
 return x,y
def comp(q):return bytes([2+q[1]%2])+be(q[0],32)
def add(a,b):
 if a is None:return b
 if b is None:return a
 x,y=a;u,v=b
 if x==u and (y+v)%P==0:return None
 t=((v-y)*pow(u-x,-1,P)if x!=u else 3*x*x*pow(2*y,-1,P))%P
 z=(t*t-x-u)%P
 return z,(t*(x-z)-y)%P
def mul(k,q):
 a=None
 while k:
  if k&1:a=add(a,q)
  q=add(q,q);k>>=1
 return a
def child(k,index):
 assert 0<=index<2**31 and k['depth']<255
 h=hmac.new(k['chain'],k['pub']+be(index,4),hashlib.sha512).digest();delta=int.from_bytes(h[:32],'big');assert delta<N
 q=add(lift(k['pub']),mul(delta,G));assert q is not None
 return dict(version=k['version'],depth=k['depth']+1,parent=fp(k['pub']),child=index,chain=h[32:],pub=comp(q))
def address(prefix,version,pub):
 data=bytes([version])+pub;digits=[];acc=0;bits=0
 for v in data:
  acc=(acc<<8)|v;bits+=8
  while bits>=5:
   bits-=5;digits.append((acc>>bits)&31);acc&=(1<<bits)-1
 if bits:digits.append(acc<<(5-bits))
 state=1
 for d in [ord(c)&31 for c in prefix]+[0]+digits+[0]*8:
  top=state>>35;state=((state&0x07ffffffff)<<5)^d
  for j,c in enumerate([0x98f2bc8e61,0x79b76d99e2,0xf33e5fb3c4,0xae2eabe2a8,0x1e4f43e470]):
   if top&(1<<j):state^=c
 state^=1
 return prefix+':'+''.join('qpzry9x8gf2tvdw0s3jn54khce6mua7l'[x]for x in digits+[(state>>(35-5*j))&31 for j in range(8)])
def path(k,steps):
 for x in steps:k=child(k,x)
 return k
def view(k,n,e):
 prefix={'Mainnet':'kaspa','Testnet':'kaspatest','Devnet':'kaspadev','Simnet':'kaspasim'}[n]
 return dict(extendedPublicKey=enc(k),version=k['version'],depth=k['depth'],parentFingerprint=k['parent'].hex(),childNumber=k['child'],chainCode=k['chain'].hex(),compressedPublicKey=k['pub'].hex(),
     address=address(prefix,1 if e else 0,k['pub']if e else k['pub'][1:]),addressPrefix=prefix,addressMode='ecdsa'if e else 'schnorr',watchOnly=True,ownershipVerified=False,signingAvailable=False,currentBalance=None)
def write(p,s,check):
 if check:assert p.read_text()==s,p
 else:p.write_text(s)
def main():
 a=argparse.ArgumentParser();a.add_argument('--check',action='store_true');o=a.parse_args()
 sources={}
 for file,d in REF.items():
  b=(R/file).read_bytes();assert sha(b).hex()==d; sources[file]=b.decode()
 gen=sources['wallet/keys/src/derivation/gen1/hd.rs'];compat=sources['wallet/core/src/compat/gen1.rs']
 # Extract only explicit public xpub strings and address strings. Never
 # materialize the source test private key or mnemonic as a fixture.
 kpub=re.search(r'"(kpub[1-9A-HJ-NP-Za-km-z]{107,108})"',gen).group(1)
 ktub=re.search(r'"(ktub[1-9A-HJ-NP-Za-km-z]{107,108})"',gen).group(1)
 go=re.search(r'xpublic_key: "(kpub[1-9A-HJ-NP-Za-km-z]{107,108})"',compat).group(1)
 test_addr=re.search(r'assert_eq!\(address, "(kaspatest:[a-z0-9]+)"\)',gen).group(1)
 go_addr=re.search(r'Address::try_from\("(kaspa:[a-z0-9]+)"\)\.unwrap\(\), // taken from golang impl',compat).group(1)
 assert view(path(base_decode(ktub),[0,1]),'Testnet',False)['address']==test_addr
 # The Go fixture has receive index initialization in account code; check
 # against the pinned first public receive address, not any private source.
 assert view(path(base_decode(go),[0,0]),'Mainnet',False)['address']==go_addr
 xpub=re.search(r'(xpub[1-9A-HJ-NP-Za-km-z]{107,108})',sources['wallet/core/src/tests/keys.rs']).group(1)
 assert base_decode(xpub)['depth']==0 and base_decode(xpub)['child']==0 and base_decode(xpub)['parent']==bytes(4)
 roots=[('kaspa-sdk-public-kpub',kpub),('kaspa-sdk-testnet-ktub',ktub),('golang-single-wallet-public-kpub',go)]
 cases=[]
 def addcase(name,root,steps,network,e,expected=None):
  result=view(path(base_decode(root),steps),network,e)
  if expected:assert result['address']==expected
  cases.append(dict(name=name,root=root,path=steps,network=network,ecdsa=e,expected=result,upstream_address=expected))
 for name,root in roots:
  addcase(name+'-identity',root,[],'Mainnet'if root[:4]=='kpub'else'Testnet',False)
 addcase('pinned-sdk-testnet-receive-1',ktub,[0,1],'Testnet',False,test_addr)
 addcase('pinned-go-mainnet-receive-0',go,[0,0],'Mainnet',False,go_addr)
 for i in range(3):addcase('go-receive-'+str(i),go,[0,i],'Mainnet',False)
 for i in range(3):addcase('go-change-'+str(i),go,[1,i],'Mainnet',False)
 for n in ['Mainnet','Testnet','Devnet','Simnet']:addcase('ecdsa-'+n,ktub,[1,2],n,True)
 addcase('official-sdk-public-root',xpub,[],'Mainnet',False)
 addcase('public-root-relative-child',xpub,[42,1],'Testnet',False)
 roots.append(('kaspa-core-public-root-xpub',xpub))
 addcase('max-nonhardened-index',ktub,[2**31-1],'Devnet',False)
 addcase('cosigner-public-branch',go,[2,1,0],'Simnet',False)
 base=base_decode(go);conversions={v:enc(base,v)for v in VERS}
 payload=be(VERS['kpub'],4)+bytes([base['depth']])+base['parent']+be(base['child'],4)+base['chain']+base['pub']
 def mod(off,v):
  b=bytearray(payload);b[off:off+len(v)]=v;return base_encode(b)
 invalid=[('checksum',go[:-1]+('1'if go[-1]!='1'else'2'),'Checksum'),
          ('nonalphabet',go[:20]+'0'+go[21:],'Encoding'),
          ('unsupported-prefix','abcd'+go[4:],'Version'),
          ('private-tag-as-public-nonkey',mod(45,b'\x04'),'PublicKey'),
          ('x-outside-field',mod(46,be(P,32)),'PublicKey'),
          ('invalid-root-metadata',mod(4,b'\x00'),'RootMetadata')]
 depth255=mod(4,b'\xff')
 hashes=[dict(data=x.hex(),hash=hashlib.new('ripemd160',x).hexdigest())for x in [b'',b'a',b'abc',b'message digest',bytes(range(32)),bytes(range(55))]]
 branch_root=enc(child(base_decode(ktub),0));vm_case=dict(cases[3]);vm_case['root']=branch_root;vm_case['path']=[1];assert view(path(base_decode(branch_root),[1]),'Testnet',False)==vm_case['expected']
 out=dict(vm_case=vm_case,scope='public-only BIP32 CKDpub and Kaspa Gen1 display',reference_sha256=REF,roots=[dict(name=n,public_extended_key=k)for n,k in roots],cases=cases,version_roundtrips=conversions,invalid=invalid,depth255=depth255,
  ripemd_vectors=hashes,hmac_sha512_known=hmac.new(b'\x0b'*20,b'Hi There',hashlib.sha512).hexdigest(),current_balance=False,private_keys=False)
 write(H/'fixture-manifest.json',json.dumps(out,indent=2)+'\n',o.check)
 lines=['namespace kaspa.wallet_hd_public','priv fn hx(s:str)->Vec<u8>{let out:Vec<u8>=[];for i in 0..s.len()/2{let a=s.byte(i*2);let b=s.byte(i*2+1);let va=if a<=57{a-48}else{a-87};let vb=if b<=57{b-48}else{b-87};out.push((va<<4)|vb)};move out}',
 'test "vm public HD hash and encoding primitives" {']
 for h in hashes:lines.extend([f' let .Some(v)=ripemd_one(hx("{h["data"]}")) else{{assert false;return}}',f' assert v==hx("{h["hash"]}")'])
 lines+=[' assert ripemd_one(Vec.filled(56,0u8)).is_none()',f' assert std.crypto.hmac_sha512(Vec.filled(20,11u8),b"Hi There")==hx("{out["hmac_sha512_known"]}")']
 for v,x in conversions.items():lines += [f' let .Some(raw)=base_decode("{x}") else{{assert false;return}}',f' assert base_encode(raw)==.Some("{x}")']
 lines+=['}']
 lines+=['test "native public HD exact public version variants" {',f' let .Ok(k)=parse("{go}")? else{{assert false;return}}',' let p=inspect(k)']
 for v,x in conversions.items():
  en=v.capitalize()
  lines += [f' assert encode_public(k,.{en})==.Some("{x}")',f' let .Ok(q)=parse("{x}")? else{{assert false;return}}',f' let i=inspect(q);assert i.version==.{en}&&i.compressed==p.compressed&&i.chain_code==p.chain_code&&serialize(q)==.Some("{x}")']
 lines+=['}']
 for title,rows in [('vm exact public SDK CKDpub',[vm_case]),('native exact public HD SDK and independent paths',cases)]:
  lines+=['test '+json.dumps(title)+' {']
  for c in rows:
   e=c['expected'];steps=','.join(str(x)for x in c['path']);lines += [
    f' let .Ok(k)=parse("{c["root"]}")? else{{assert false;return}}',
    f' let .Ok(a)=derive_address(k,[{steps}],.{c["network"]},{str(c["ecdsa"]).lower()})? else{{assert false;return}}',
    f' let i=inspect(a.key);assert a.address=="{e["address"]}" && serialize(a.key)==.Some("{e["extendedPublicKey"]}")',
    f' assert i.depth=={e["depth"]}&&i.child_number=={e["childNumber"]}&&i.parent_fingerprint==hx("{e["parentFingerprint"]}")&&i.chain_code==hx("{e["chainCode"]}")&&i.compressed==hx("{e["compressedPublicKey"]}")']
  lines+=['}']
 lines+=['test "native public HD bounds and invalid extended points" {',f' let .Ok(k)=parse("{go}")? else{{assert false;return}}']
 for v,s,e in invalid:lines+=[f' assert (parse("{s}")?) is .Err(.{e})']
 lines+=[' assert parse("xprv")? is .Err(.Encoding)',' assert derive(k,0x80000000)? is .Err(.Hardened)',' assert derive_path(k,Vec.filled(17,0u32))? is .Err(.Path)',f' let .Ok(d)=parse("{depth255}")? else{{assert false;return}}',' assert derive(d,0)? is .Err(.Depth)',' assert account_range(k,.Receive,2147483647,2,.Mainnet,false)? is .Err(.Range)',' assert account_range(k,.Receive,0,65,.Mainnet,false)? is .Err(.Range)']
 g=comp(G).hex()
 lines += [f' let .Ok(v)=tweak(hx("{g}"),[0u8;32])? else{{assert false;return}}',f' assert v==hx("{g}")',
 f' assert (tweak(hx("{g}"),hx("{be(N,32).hex()}"))?) is .Err(.Tweak)',
 f' assert (tweak(hx("{g}"),hx("{be(N-1,32).hex()}"))?) is .Err(.Infinity)',
 ' let .Ok(v)=account_range(k,.Receive,0,3,.Mainnet,false)? else{assert false;return}']
 for i,c in enumerate([c for c in cases if c['name'].startswith('go-receive-')]):lines += [f' assert v[{i}].address=="{c["expected"]["address"]}"']
 lines += [' let .Ok(c)=account_address(k,.Some(2),.Change,0,.Simnet,false)? else{assert false;return}', f' assert c.address=="{cases[-1]["expected"]["address"]}"','}']
 write(H/'tests.blood','\n'.join(lines)+'\n',o.check)
 print('Pinned official SDK public expected addresses match, independent public derivations',len(cases),'and known public hash vectors',len(hashes),flush=True)
if __name__=='__main__':main()
