"""Independent byte parser and exact original reference fixture/oracle."""
from pathlib import Path
import hashlib,json,re,sys
H=Path(__file__).resolve().parent;R=H.parents[1];P=R/'crypto/txscript/src/lib.rs'
src=P.read_bytes();assert hashlib.sha256(src).hexdigest()=='365a6f05b7cfe747f6003774591f02c6dfeec9f91456931d2226edf04012ae41'
src=src.decode();M=(1<<64)-1
def parse(raw):
 out=[];i=0
 while i<len(raw):
  c=raw[i];i+=1;n=0
  if 1<=c<=75:n=c
  elif 0x4c<=c<=0x4e:
   k={0x4c:1,0x4d:2,0x4e:4}[c]
   if len(raw)-i<k:return out,False
   n=int.from_bytes(raw[i:i+k],'little');i+=k
  if n>len(raw)-i:return out,False
  out.append((c,raw[i:i+n]));i+=n
 return out,True
sig={0xab,0xac,0xad};multi={0xa9,0xae,0xaf}
def p2sh(r):return bytes([0xaa,32])+hashlib.blake2b(r,digest_size=32).digest()+bytes([0x87])
def push(b):return (bytes([len(b)]) if len(b)<=75 else bytes([0x4c,len(b)]))+b
def num(b):
 if len(b)>8:return None
 if not b:return 0
 mag=int.from_bytes(b,'little') & ((1<<(8*len(b)-1))-1)
 return -mag if b[-1]&128 else mag
def calc(w,s,u):
 ish=len(s)==35 and s[:2]==bytes([0xaa,32]) and s[-1]==0x87
 if ish:
  x,ok=parse(w)
  if not ok or not x:ops,complete=[],ok
  else:ops,complete=parse(x[-1][1])
 else:ops,complete=parse(s)
 sn=zn=pn=0;panic=False;k=None
 for i,(c,data) in enumerate(ops):
  if c in sig:sn+=1
  elif c in multi:
   prev=ops[i-1][0] if i else 0
   if prev==0x60:panic=True
   sn+=(prev-0x50 if 0x51<=prev<=0x60 else 20)
  if c==0xa6:
   prev=ops[i-1][1] if i else b''
   zn+=14000000 if prev and prev[0]==0x20 else 25000000
  if ish and complete:
   prev,k=k,None
   if c in sig or c in (0xd7,0xd8):pn+=1
   elif c in multi:pn+=20 if prev is None else prev
   elif 0x51<=c<=0x60:k=c-0x50
   elif c<=0x4e:
    v=num(data)
    if v is not None and 1<=v<=20:k=v
 total=min(M,min(M,sn*u)+100*(len(w)+len(s))+zn)
 return dict(p2sh=ish,complete=complete,p2sh_scan=pn,static_panic=panic,sigops=sn if not panic else None,zk_units=zn,total_units=total if not panic else None,covering=(total//10000 if total//10000<=65535 else None) if not panic else None)
cases=[]
def add(name,w,s,u=100000,origin='synthetic'):
 cases.append(dict(name=name,witness=w.hex(),spk=s.hex(),sigop_units=u,origin=origin,**calc(w,s,u)))
def redeem(name,r,prefix=b'',u=100000,origin='synthetic'):
 add(name,prefix+push(r),p2sh(r),u,origin)
# Actual original public signed data from original reference tests, no signing.
for name,marker in [('upstream_legacy_multisig','name: "mainnet multisig transaction'),('upstream_legacy_schnorr','name: "p2pk"')]:
 block=src[src.index(marker,src.index('fn test_get_sig_op_count()')):];block=block[:block.index('},')]
 hs=re.findall(r'(?:Vec|SmallVec)::from_hex\("([0-9a-f]+)"\)',block)
 assert len(hs)==2
 add(name,bytes.fromhex(hs[0]),bytes.fromhex(hs[1]),origin='original Rust public signed vector')
for name,r in [('from_stack',bytes([0xd7,0xd8])),('canonical_two',bytes([0x52,0xae])),('unknown_count',bytes([0xae])),('malformed_redeem',bytes([0xac,0x4c,2,1]))]:
 redeem('original_scanner_'+name,r,origin='original Rust test structural control')
redeem('original_prefix_ignored',bytes([0xac]),bytes([0x51]),origin='original Rust test structural control')
for n in range(1,22):
 canon=bytes([0x50+n]) if n<=16 else push(bytes([n]))
 redeem('canonical_count_'+str(n),canon+bytes([0xae]),origin='original Rust scanner test case')
 redeem('explicit_count_'+str(n),push(bytes([n]))+bytes([0xae]),origin='original Rust scanner test case')
for name,w,s,u in [
 ('empty',b'',b'',100000),('partial_direct',b'',bytes([0xac,0xad,1]),100000),
 ('direct_from_stack',b'',bytes([0xd7,0xd8]),100000),
 ('direct_16_panic',b'',bytes([0x60,0xae]),100000),
 ('direct_15',b'',bytes([0x5f,0xae]),100000),
 ('direct_saturation',b'',bytes([0xac,0xad]),M),
 ('direct_zero_sig_cost',b'',bytes([0xac]),0),
 ('zk_first',b'',bytes([0xa6]),100000),('zk_known_groth',b'',bytes([1,0x20,0xa6]),100000),
 ('zk_known_succinct',b'',bytes([1,0x21,0xa6]),100000),
 ('zk_unknown_tag',b'',bytes([1,0xff,0xa6]),100000),
 ('zk_multi_byte_prev',b'',bytes([2,0x20,0x99,0xa6]),100000),
 ('zk_prev_small_int',b'',bytes([0x51,0xa6]),100000),
 ('zk_only_in_literal',b'',bytes([2,0x20,0xa6]),100000),
 ('zk_inactive_still_static',b'',bytes([0,0x63,1,0x20,0xa6,0x68,0x51]),100000),
 ('zk_two_tags',b'',bytes([1,0x20,0xa6,1,0x21,0xa6]),100000),
 ('zk_error_after_prefix',b'',bytes([1,0x20,0xa6,0x4c]),100000),
 ('p2sh_empty',b'',p2sh(b''),100000),
 ('p2sh_malformed_witness',bytes([0x4c,2,1]),p2sh(b''),100000),
 ('p2sh_no_last_data',bytes([0x51,0x76]),p2sh(b''),100000),
 ('p2sh_unchecked_hash',push(bytes([0xac])),p2sh(bytes([0x51])),100000),
 ('p2sh_last_data_even_nonpush_prefix',bytes([0x76])+push(bytes([0xac])),p2sh(bytes([0xac])),100000),
 ('p2sh_zk',push(bytes([1,0x20,0xa6])),p2sh(bytes([1,0x20,0xa6])),100000),
 ('p2sh_zk_partial',push(bytes([1,0x20,0xa6,0x4c])),p2sh(b''),100000),
 ('p2sh_malformed_before_redeem',bytes([0x4c,255])+push(bytes([0xac])),p2sh(b''),100000),
 ('p2sh_nonminimal_count',push(bytes([2,2,0,0xae])),p2sh(bytes([2,2,0,0xae])),100000),
 ('p2sh_negative_count',push(bytes([1,0x82,0xae])),p2sh(b''),100000),
 ('p2sh_9byte_count',push(bytes([9,1,0,0,0,0,0,0,0,0,0xae])),p2sh(b''),100000),
 ('p2sh_two_multisigs',push(bytes([0x52,0xae,0xae])),p2sh(b''),100000)
]:add(name,w,s,u)
budgets=[0,1,9999,10000,10001,19999,20000,655349999,655350000,655359999,655360000,M-1,M]
bs=[dict(required=n,covering=n//10000 if n//10000<=65535 else None,rounded=(n+9999)//10000 if (n+9999)//10000<=65535 else None) for n in budgets]
tags=[dict(raw=raw.hex(),status='MISSING' if not raw else 'LENGTH' if len(raw)!=1 else 'OK' if raw[0] in (0x20,0x21) else 'UNKNOWN',cost=14000000 if raw==b'\x20' else 25000000 if raw==b'\x21' else None) for raw in (b'',b'\x20',b'\x21',b'\xff',b'\x20\x21',b'\x00',b'\x1f')]
receipt={'reference':'v2.3.0 2607c4629fe3eddad4e957247c6955358fc96e04','cases':cases,'budget_cases':bs,'tag_cases':tags}
b=lambda x:str(x).lower()
opt=lambda v:'.None' if v is None else f'.Some({v}u16)'
text='namespace kaspa.script_budget_vm\nstruct Case {name:str,witness:Vec<u8>,spk:Vec<u8>,sigop_units:u64,p2sh:bool,complete:bool,p2sh_scan:u64,panic:bool,sigops:u64,zk_units:u64,total:u64,covering:Option<u16>}\nfn cases()->Vec<Case>{[\n'
for x in cases:
 text+=f'Case{{name:"{x["name"]}",witness:hex_bytes("{x["witness"]}"),spk:hex_bytes("{x["spk"]}"),sigop_units:{x["sigop_units"]}u64,p2sh:{b(x["p2sh"])},complete:{b(x["complete"])},p2sh_scan:{x["p2sh_scan"]},panic:{b(x["static_panic"])},sigops:{x["sigops"] or 0},zk_units:{x["zk_units"]},total:{x["total_units"] or 0}u64,covering:{opt(x["covering"])} }},\n'
text+=']}\ntest "budget covering and rounded exact checked u16 boundaries"{\n'
for x in bs:text+=f'assert kaspa.script_budget.covering_budget({x["required"]}u64)=={opt(x["covering"])};assert kaspa.script_budget.rounded_budget({x["required"]}u64)=={opt(x["rounded"])}\n'
text+='}\ntest "exact original ZK tag parse and costs"{\n'
for x in tags:
 if x['status']=='OK':
  text+=f'assert kaspa.script_budget.tag_cost(kaspa.script_budget.parse_tag(hex_bytes("{x["raw"]}"))!)=={x["cost"]}u64\n' # replace unwrap syntax below
 elif x['status']=='MISSING':text+=f'assert kaspa.script_budget.parse_tag(hex_bytes("{x["raw"]}")) is .Err(.MissingTag)\n'
 elif x['status']=='LENGTH':text+=f'assert kaspa.script_budget.parse_tag(hex_bytes("{x["raw"]}")) is .Err(.InvalidTagLength({len(bytes.fromhex(x["raw"]))}))\n'
 else:text+=f'assert kaspa.script_budget.parse_tag(hex_bytes("{x["raw"]}")) is .Err(.UnknownTag({int(x["raw"],16)}))\n'
text=text.replace('kaspa.script_budget.tag_cost(kaspa.script_budget.parse_tag(hex_bytes("20"))!)','kaspa.script_budget.tag_cost(.Groth16)').replace('kaspa.script_budget.tag_cost(kaspa.script_budget.parse_tag(hex_bytes("21"))!)','kaspa.script_budget.tag_cost(.R0Succinct)')
text+='assert kaspa.script_budget.parse_tag([0x20]) is .Ok(.Groth16)\nassert kaspa.script_budget.parse_tag([0x21]) is .Ok(.R0Succinct)\n}\n'
for file,data in [('oracle.json',json.dumps(receipt,indent=2,sort_keys=True)+'\n'),('vectors.blood',text)]:
 p=H/file
 if '--check' in sys.argv:assert p.read_text()==data
 else:p.write_text(data)
print(len(cases),'script cases;',len(bs),'budget and',len(tags),'tag cases')
