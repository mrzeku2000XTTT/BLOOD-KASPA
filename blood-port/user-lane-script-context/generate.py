"""Source-derived shape/gas gates and independent v1 public digest diagnostics."""
import hashlib,json,sys
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[1]
pins={'consensus/src/processes/transaction_validator/tx_validation_in_isolation.rs':'820cc3ae6e3f7343154b21c455f21f22fecc3e0ab3324ab00e05abc741b8c847','consensus/core/src/subnets.rs':'c85de4ac1ff9bc4d5cb6129c89fb10da2391f804b71509160439c5455b6d19c6','consensus/core/src/hashing/sighash.rs':'b510118f3eedd2c9cd18ae872e6c1db9c26e9bd614eefc6bbd183f8ede5275ba','crypto/txscript/src/opcodes/mod.rs':'d69e5a00dbc0a27f07c244bc986eeb22069492b6f8151aa2847447ad4ed00ad4','crypto/txscript/test-data/script_tests.json':'be49304b40f56e83240f73be088626aa8e441a0b319372239bb5fe4911dc99aa'}
for f,h in pins.items():assert hashlib.sha256((R/f).read_bytes()).hexdigest()==h,f
def lane(*p):return bytes(p)+bytes(20-len(p))
S=[]
def shape(name,v,s,g):
 reserved=s[1:]==bytes(19);is_user=not reserved and s[4:]==bytes(16)
 if g and v<1:status='GAS_BEFORE'
 elif g and reserved:status='GAS_SYSTEM'
 elif reserved and s[0]>1 or not reserved and (v<1 or not is_user):status='SUBNET_DISABLED'
 elif v>1:status='VERSION'
 else:status='OK'
 S.append(dict(name=name,version=v,subnet=s.hex(),gas=g,expected=status,is_user=is_user))
for args in [
('native_v1',1,lane(),0),('native_gas_v1',1,lane(),1),
('system2_reserved',1,lane(2),0),('system2_gas',1,lane(2),1),
('coinbase_v1',1,lane(1),0),('coinbase_gas_v1',1,lane(1),1),
('native_v0',0,lane(),0),('v0_nonzero_gas',0,lane(0,1),1),
('v0_user_lane',0,lane(0,1),0),('v1_last_namespace_byte',1,lane(0,0,0,1),0),
('v1_first_reserved_byte_with_namespace',1,lane(1,2,3,4),250),
('v1_unknown_first_with_namespace',1,lane(250,0,1,0),999),
('v1_tail_nonzero',1,lane(0,1,0,0,1),0),('v1_tail_nonzero_gas',1,lane(0,1,0,0,1),250),
('future_valid_namespace',2,lane(0,0,1),0),('future_malformed_namespace',2,lane(0,0,1,0,1),1),
('future_reserved_gas',2,lane(2),1),('future_native',2,lane(),0),
('max_gas_contextual_only',1,lane(0,0,0,1),(1<<64)-1),
('i64_min_cast_contextual_only',1,lane(0,0,0,1),1<<63),
]:shape(*args)
def root(x):return hashlib.blake2b(x,key=b'TransactionSigningHash',digest_size=32).digest()
def le(x,n):return x.to_bytes(n,'little')
def var(x):return le(len(x),8)+x
z=bytes(32)
txid=bytes([7])*32;index=3;seq=(1<<64)-1;value=10_000_000_000;out=9_000_000_000
spk=le(0,2)+var(b'\x51');outpoint=txid+le(index,4)
D=[]
for name,s,g,p,cov in [('base_empty_lane',lane(0,0,0,1),0,b'',False),('gas_mutation',lane(0,0,0,1),250,b'',False),('payload_mutation',lane(0,0,0,1),0,b'public lane data',False),('namespace_mutation',lane(1,2,3,4),0,b'',False),('covenant_binding',lane(0,0,0,1),250,b'public lane data',True)]:
 for mode in [1,2,4,129,130,132]:
  anyone=bool(mode&128);base=mode&7
  output=le(out,8)+spk+bytes([cov])+(le(0,2)+bytes([7])*32 if cov else b'')
  pre=le(1,2)+(z if anyone else root(outpoint))+(z if anyone or base!=1 else root(le(seq,8)))+outpoint+spk+le(value,8)+le(seq,8)+(z if base==2 else root(output))+le(0,8)+s+le(g,8)+root(var(p))+bytes([mode])
  D.append(dict(name=name,subnet=s.hex(),gas=g,payload=p.hex(),covenant=cov,mode=mode,digest=root(pre).hex()))
def num(x):
 if x==0:return b''
 if x==-(1<<63):return None
 n=abs(x);v=n.to_bytes((n.bit_length()+7)//8,'little')
 if v[-1]&128:v+=b'\x00'
 if x<0:v=v[:-1]+bytes([v[-1]|128])
 return v
R0=[]
for g in [0,1,127,128,250,255,256,65535,1_000_000_000,(1<<63)-1,1<<63,(1<<64)-1]:
 n=g if g<(1<<63) else g-(1<<64)
 raw=num(n)
 R0.append(dict(gas=g,stack=None if raw is None else raw.hex(),status='NUMBER' if raw is None else 'OK'))
# Exact public original script source controls (native baseline).
script_vectors=json.loads((R/'crypto/txscript/test-data/script_tests.json').read_text())
original=[x for x in script_vectors if len(x)==5 and x[-1] in ('OpTxSubnetId is enabled post covenants activation','OpTxGas is enabled post covenants activation')]
assert len(original)==2 and all(x[0]=='1' and x[3]=='OK' for x in original)
receipt=dict(reference='rusty-kaspa v2.3.0 2607c4629fe3eddad4e957247c6955358fc96e04',source_pins=pins,shape_cases=S,digest_cases=D,gas_stack_cases=R0,original_script_vectors=original)
b=lambda x:str(x).lower()
txt='namespace kaspa.user_lane_script\nstruct ShapeCase{name:str,version:u16,subnet:Vec<u8>,gas:u64,expected:str,is_user:bool}\nfn shape_cases()->Vec<ShapeCase>{[\n'
for x in S:txt+=f'ShapeCase{{name:"{x["name"]}",version:{x["version"]},subnet:hex_bytes("{x["subnet"]}"),gas:{x["gas"]}u64,expected:"{x["expected"]}",is_user:{b(x["is_user"])} }},\n'
txt+=']}\nstruct DigestCase{subnet:Vec<u8>,gas:u64,payload:Vec<u8>,covenant:bool,mode:u8,digest:Vec<u8>}\nfn digest_cases()->Vec<DigestCase>{[\n'
for x in D:txt+=f'DigestCase{{subnet:hex_bytes("{x["subnet"]}"),gas:{x["gas"]}u64,payload:hex_bytes("{x["payload"]}"),covenant:{b(x["covenant"])},mode:{x["mode"]},digest:hex_bytes("{x["digest"]}")}},\n'
txt+=']}\nstruct GasCase{gas:u64,stack:Vec<u8>,invalid:bool}\nfn gas_cases()->Vec<GasCase>{[\n'
for x in R0:txt+=f'GasCase{{gas:{x["gas"]}u64,stack:hex_bytes("{x["stack"] or ""}"),invalid:{b(x["status"]=="NUMBER")}}},\n'
txt+=']}\n'
for f,y in [('oracle.json',json.dumps(receipt,indent=2,sort_keys=True)+'\n'),('vectors.blood',txt)]:
 p=H/f
 if '--check' in sys.argv:assert p.read_text()==y
 else:p.write_text(y)
print('cases',len(S),len(D),len(R0),'original public script markers',len(original))
