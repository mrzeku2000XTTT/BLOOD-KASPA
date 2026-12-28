"""Static original-source projection and expected/text fixture assembly.
No compiler, Rust execution, Blood VM, native runtime, or network."""
from pathlib import Path
import argparse,hashlib,json,re
if not __debug__:raise RuntimeError("source verification requires assertions enabled")
D=Path(__file__).resolve().parent
cli=argparse.ArgumentParser(description="Read-only source and expected-vector reproduction; no compiler or network")
cli.add_argument('--repo-root',type=Path,required=True,help='existing BLOOD-KASPA checkout root')
cli.add_argument('--rust-reference-root',type=Path,required=True,help='existing pinned upstream Rusty Kaspa checkout root')
a=cli.parse_args();B=a.repo_root.resolve(strict=True)/'blood-port';R=a.rust_reference_root.resolve(strict=True)
assert B.is_dir() and R.is_dir()

H=lambda b:hashlib.sha256(b).hexdigest()
G=lambda b:hashlib.sha1(('blob '+str(len(b))+'\0').encode()+b).hexdigest()
PINS=json.loads((D/'SOURCE-PINS.json').read_text())
for rows,root in [(PINS['main_source_pins'],B),(PINS['original_source_pins'],R)]:
 for r in rows:
  x=root/r['path'];b=x.read_bytes();assert x.is_file() and not x.is_symlink() and len(b)==r['bytes'] and H(b)==r['sha256'] and G(b)==r['git_blob'],r['path']
source=(R/'consensus/core/src/network.rs').read_text();lines=source.splitlines(keepends=True)
def span(a,b):return ''.join(lines[a-1:b])
kind_enum=span(39,44);kind_methods=span(46,79);kind_text=span(107,131)
identity_fields=span(209,214);identity_methods=span(216,288);identity_text=span(317,340)
assert kind_enum.startswith('pub enum NetworkType {') and 'pub suffix: Option<u32>,' in identity_fields
assert 'u32::from_str(x)' in identity_text and 'UnexpectedExtraToken' in identity_text
assert 'to_lowercase().as_str()' in kind_text and 'strip_prefix("kaspa-")' in identity_methods
assert 'None | Some(_) => 16411' in identity_methods
# Independent extraction of original exact method port matches and text
# names. Candidate Blood source is not an input to the expected values.
kinds=['Mainnet','Testnet','Devnet','Simnet']
def method(name):
 m=re.search(r'pub fn '+name+r'\(&self\) -> u16 \{(.*?)\n    \}',source,re.S);assert m,name
 return m.group(1)
def flat(name):
 return {a:int(b)for a,b in re.findall(r'NetworkType::(Mainnet|Testnet|Devnet|Simnet) => (\d+)',method(name))}
rpc=flat('default_rpc_port');borsh=flat('default_borsh_rpc_port');jira=flat('default_json_rpc_port')
p2p=flat('default_p2p_port');testports={int(a):int(b)for a,b in re.findall(r'Some\((\d+)\) => (\d+)',method('default_p2p_port'))}
fallback=int(re.search(r'None \| Some\(_\) => (\d+)',method('default_p2p_port')).group(1))
assert set(rpc)==set(borsh)==set(jira)==set(kinds) and set(p2p)==set(kinds)-{'Testnet'}
assert sorted(testports.items())==[(10,16211),(12,16311)]
type_text={t.lower():t for t in kinds}
for a,t in type_text.items():assert f'"{a}" => Ok(NetworkType::{t})' in kind_text
# Strict supported profile still the existing four byte literals, rather
# than upstream's raw Params converter ignoring non-testnet suffixes.
old_params=(B/'consensus-params-activation/params.blood').read_text()
strict_src=old_params.split('pub fn network_from_name(name:Vec<u8>)',1)[1].split('pub fn bps(',1)[0]
strict={bytes(map(int,a.split(','))).decode():b for a,b in re.findall(r'name==\[([0-9,]+)\] \{return \.Some\(\.(\w+)\)\}',strict_src)}
assert strict=={'kaspa-mainnet':'Mainnet','kaspa-testnet-10':'Testnet10','kaspa-devnet':'Devnet','kaspa-simnet':'Simnet'}
orig_params=(R/'consensus/core/src/config/params.rs').read_text()
assert 'Some(10) => TESTNET_PARAMS,' in orig_params and 'Some(x) => panic!("Testnet suffix {} is not supported", x)' in orig_params
peer=(R/'protocol/flows/src/flow_context.rs').read_text()
assert 'if peer_version.network != network_name {' in peer
def ok(k,s=None):
 n=k.lower()+('' if s is None else '-'+str(s));f='kaspa-'+n
 return dict(result='Ok',type=k,suffix=s,bare=n,prefixed=f,ports=dict(p2p=testports.get(s,fallback) if k=='Testnet' else p2p[k],rpc=rpc[k],borsh_rpc=borsh[k],json_rpc=jira[k]),strict_profile=strict.get(f),roundtrip=(k!='Testnet' or s is not None))
def err(kind,t):return dict(result='Err',error=kind,payload=t)
def parse(name,prefixed=False):
 if prefixed:
  if not name.startswith('kaspa-'):return err('InvalidPrefix',name)
  name=name[6:]
 parts=name.split('-');k=type_text.get(parts[0].lower())
 if k is None:return err('InvalidNetworkType',parts[0])
 if len(parts)==1:
  return err('MissingNetworkSuffix',name) if k=='Testnet' else ok(k)
 t=parts[1]
 if re.fullmatch(r'\+?[0-9]+',t) is None:return err('InvalidSuffix',t)
 n=int(t,10)
 if n>4294967295:return err('InvalidSuffix',t)
 if len(parts)>2:return err('UnexpectedExtraToken',parts[2])
 return ok(k,n)
def text_rows():
 groups={
  'network identity bare canonical and case':['mainnet','MainNet','MAINNET','devnet','DeVnEt','simnet','SIMNET','testnet-10','TeStNeT-10','testnet-+10','testnet-00010','testnet-+00010','testnet-12','testnet-14','testnet-0','testnet-+0','testnet-4294967295','testnet-+4294967295','testnet-'+'0'*128+'10','testnet-+'+'0'*128+'4294967295','mainnet-0','MainNet-+00012','devnet-4294967295','simnet-0000'],
  'network identity prefixed normalization':['kaspa-mainnet','kaspa-MAINnet','kaspa-testnet-10','kaspa-TESTNET-+10','kaspa-testnet-00010','kaspa-testnet-12','kaspa-testnet-14','kaspa-testnet-+4294967295','kaspa-devnet','kaspa-simnet','kaspa-simnet-0','kaspa-mainnet-+10'],
  'network identity malformed bare precedence':['','testnet','TeStNeT','mainnet ',' testnet-10','foo-10','foo-abc-extra','-10','---','kaspa-testnet-10','testnet-','testnet--10','testnet-+','testnet-++10','testnet-10+','testnet-+ 10','testnet- 10','testnet-10 ','testnet-10\n','testnet-1_0','testnet-0xA','testnet-1e1','testnet-4294967296','testnet-+4294967296','testnet-'+'0'*128+'4294967296','testnet-4294967296-extra','testnet-x-12','testnet--extra','testnet-10-','testnet-10-extra-after','testnet-+10--extra','mainnet-0-extra','testnet-٠١٠','testnet-１０','testnet-\u00a010','testnet-10\x00','\u0130aimnet-10','\u017fimnet','foo-0-'],
  'network identity exact prefix and stripped errors':['KASPA-testnet-10','Kaspa-testnet-10','testnet-10',' kaspa-testnet-10','kaspa','kaspa-','kaspa-kaspa-testnet-10','kaspa-TESTNET','kaspa-testnet-','kaspa-unknown-x-more','kaspa-testnet-4294967296-more','kaspa-testnet-10-','kaspa-testnet-10-x-y','kaspa-testnet--10','kaspa-testnet-１２']
 }
 out=[]
 for gi,(group,names) in enumerate(groups.items()):
  pref=gi in (1,3)
  for t in names:
   out.append(dict(index=len(out),group=group,mode='prefixed' if pref else 'bare',input=t,expected=parse(t,pref),strict_raw_profile=strict.get(t)))
 return out
def ctor_rows():
 rows=[]
 for k in kinds:
  expected=err('NetworkSuffixRequired','testnet') if k=='Testnet' else ok(k)
  rows.append(dict(mode='try_new',type=k,expected=expected))
 for k,s in [('Mainnet',0),('Devnet',12),('Simnet',4294967295),('Testnet',10),('Testnet',12),('Testnet',14),('Testnet',0),('Testnet',4294967295)]:
  rows.append(dict(mode='with_suffix',type=k,suffix=s,expected=ok(k,s)))
 rows.append(dict(mode='direct_raw_no_suffix',type='Testnet',expected=ok('Testnet')))
 return rows
def flags_rows():
 rows=[]
 cases=[(False,False,False,10),(False,False,False,4294967295),(True,False,False,10),(True,False,False,12),(True,False,False,14),(True,False,False,0),(True,False,False,4294967295),(False,True,False,12),(False,False,True,12),(True,True,False,10),(True,False,True,10),(False,True,True,10),(True,True,True,10)]
 for tn,dev,sim,s in cases:
  if sum([tn,dev,sim])>1:expect={'result':'Err','error':'NetworkConflict'};orig=None
  else:
   orig=ok('Testnet' if tn else 'Devnet' if dev else 'Simnet' if sim else 'Mainnet',s if tn else None)
   expect=orig if orig['strict_profile'] else {'result':'Err','error':'UnsupportedTestnetSuffix'}
  rows.append(dict(testnet=tn,devnet=dev,simnet=sim,suffix=s,expected=expect,original_text_identity=orig))
 return rows
texts=text_rows();ctors=ctor_rows();flags=flags_rows()
assert all(x['expected']['result']=='Ok' for x in texts[:36]) # all positive groups, prior 24+12
assert [x['expected']['error']for x in texts if x['input'] in ['foo-abc-extra','testnet-4294967296-extra','testnet-10-'] and x['mode']=='bare']==['InvalidNetworkType','InvalidSuffix','UnexpectedExtraToken']
# Exact-source projected Rust methods: remove only unrelated derives, wasm
# attributes, and thiserror wiring; preserve original method bodies.
# This is not a full Kaspa build and contains no Borsh or serde.
identity_fields_no_wasm=''.join(l for l in identity_fields.splitlines(keepends=True) if '#[cfg_attr(' not in l)
args=(R/'kaspad/src/args.rs').read_text().splitlines(keepends=True)
args_method=''.join(args[208:217]);assert 'pub fn network(&self) -> NetworkId' in args_method
projected='''// Exact pinned Rust text-method projection; source-only, UNRUN.
// No Borsh, Serde or Kaspa dependency/runtime. Error From glue mirrors
// original thiserror #[from] and is not a new parser implementation.
use std::fmt::{Display, Formatter};
use std::str::FromStr;
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum NetworkTypeError { InvalidNetworkType(String) }
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum NetworkIdError {
    InvalidPrefix(String), InvalidNetworkType(NetworkTypeError), InvalidSuffix(String),
    UnexpectedExtraToken(String), MissingNetworkSuffix(String), NetworkSuffixRequired(String),
    InvalidNetworkId(String)
}
impl From<NetworkTypeError> for NetworkIdError {
    fn from(value: NetworkTypeError)->Self { Self::InvalidNetworkType(value) }
}
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
'''+kind_enum+'\n'+kind_methods+'\n'+kind_text+'''
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
'''+identity_fields_no_wasm+'\n'+identity_methods+'\n'+identity_text+'''
struct Args { testnet:bool, devnet:bool, simnet:bool, testnet_suffix:u32 }
impl Args {
'''+args_method+'''
}
fn hex(s:&str)->String { s.as_bytes().iter().map(|b|format!("{b:02x}")).collect::<Vec<_>>().join("") }
fn emit(i:usize,r:Result<NetworkId,NetworkIdError>) {
 match r {
  Ok(v)=>println!("{i}\\tOK\\t{}\\t{}\\t{}\\t{}\\t{}\\t{}\\t{}\\t{}",
   v.network_type,v.suffix.map(|n|n.to_string()).unwrap_or("-".into()),
   hex(&v.to_string()),hex(&v.to_prefixed()),v.default_p2p_port(),v.network_type.default_rpc_port(),
   v.network_type.default_borsh_rpc_port(),v.network_type.default_json_rpc_port()),
  Err(e)=>{
   let (n,s)=match e {
    NetworkIdError::InvalidPrefix(s)=>("InvalidPrefix",s),
    NetworkIdError::InvalidNetworkType(NetworkTypeError::InvalidNetworkType(s))=>("InvalidNetworkType",s),
    NetworkIdError::InvalidSuffix(s)=>("InvalidSuffix",s),
    NetworkIdError::UnexpectedExtraToken(s)=>("UnexpectedExtraToken",s),
    NetworkIdError::MissingNetworkSuffix(s)=>("MissingNetworkSuffix",s),
    NetworkIdError::NetworkSuffixRequired(s)=>("NetworkSuffixRequired",s),
    NetworkIdError::InvalidNetworkId(s)=>("InvalidNetworkId",s)
   };
   println!("{i}\\tERR\\t{n}\\t{}",hex(&s));
  }
 }
}
fn main() {
'''
def rust_utf8(t):return 'std::str::from_utf8(&['+','.join(str(b)for b in t.encode())+']).unwrap()'
expected_lines=[]
def expected_line(i,x):
 if x['result']=='Err':return f"{i}\tERR\t{x['error']}\t{x['payload'].encode().hex()}"
 ports=x['ports'];s='-' if x['suffix'] is None else str(x['suffix'])
 return f"{i}\tOK\t{x['type'].lower()}\t{s}\t{x['bare'].encode().hex()}\t{x['prefixed'].encode().hex()}\t{ports['p2p']}\t{ports['rpc']}\t{ports['borsh_rpc']}\t{ports['json_rpc']}"
for i,r in enumerate(texts):
 expr='NetworkId::from_prefixed' if r['mode']=='prefixed' else 'NetworkId::from_str'
 projected+=f" emit({i},{expr}({rust_utf8(r['input'])}));\n"
 expected_lines.append(expected_line(i,r['expected']))
for r in ctors:
 i=len(expected_lines);r['oracle_index']=i;k='NetworkType::'+r['type']
 expr=f'NetworkId::try_new({k})' if r['mode']=='try_new' else f'Ok(NetworkId::with_suffix({k},{r["suffix"]}))' if r['mode']=='with_suffix' else f'Ok(NetworkId{{network_type:{k},suffix:None}})'
 projected+=f' emit({i},{expr});\n';expected_lines.append(expected_line(i,r['expected']))
for r in flags:
 # Original conflicts panic; do not run panic probes. Preserve typed
 # Blood conflict refusal separately. Valid flag tuples original method.
 if r['original_text_identity'] is None:continue
 i=len(expected_lines);r['oracle_index']=i
 projected+=f" emit({i},Ok(Args{{testnet:{str(r['testnet']).lower()},devnet:{str(r['devnet']).lower()},simnet:{str(r['simnet']).lower()},testnet_suffix:{r['suffix']}}}.network()));\n"
 expected_lines.append(expected_line(i,r['original_text_identity']))
projected+='}\n'
expected_stdout=('\n'.join(expected_lines)+'\n').encode()
# Independent test bridge written against typed Blood source API.
def arr(t):return '['+','.join(str(b)+'u8' for b in t.encode())+']'
def blood_suffix(s):return '.None' if s is None else f'.Some({s}u32)'
def bprofile(s):return '.None' if s is None else f'.Some(.{s})'
def literal(s):return json.dumps(s,ensure_ascii=True)
def parse_asserts(idn,e):
 out=f"    assert {idn}.network_type==.{e['type']} && {idn}.suffix=={blood_suffix(e['suffix'])}\n"
 out+=f"    assert network_identity_name({idn})=={literal(e['bare'])}\n    assert network_identity_prefixed_name({idn})=={literal(e['prefixed'])}\n"
 p=e['ports'];out+=f"    let ports_{idn}=network_identity_ports({idn})\n    assert ports_{idn}.p2p=={p['p2p']} && ports_{idn}.rpc=={p['rpc']} && ports_{idn}.borsh_rpc=={p['borsh_rpc']} && ports_{idn}.json_rpc=={p['json_rpc']}\n"
 out+=f"    assert network_identity_supported_profile({idn}) is {bprofile(e['strict_profile'])}\n"
 if e['roundtrip']:
  out+=f"    let .Ok(bare_{idn})=network_identity_from_text(network_identity_name({idn})) else{{assert false;return}}\n    assert bare_{idn}=={idn}\n"
  out+=f"    let .Ok(pref_{idn})=network_identity_from_prefixed_text(network_identity_prefixed_name({idn})) else{{assert false;return}}\n    assert pref_{idn}=={idn}\n"
 else:
  out+=f"    let .Err(.MissingNetworkSuffix(raw_error_{idn}))=network_identity_from_text(network_identity_name({idn})) else{{assert false;return}}\n    assert raw_error_{idn}==\"testnet\"\n"
 return out
out='// Independent source-derived fixtures; no actual Rust/Blood run yet.\nnamespace kaspa.consensus_params\n\n'
for g in dict.fromkeys(x['group'] for x in texts):
 out+=f'test "{g}" {{\n'
 for r in [q for q in texts if q['group']==g]:
  i=r['index'];e=r['expected'];fn='network_identity_from_prefixed_text' if r['mode']=='prefixed' else 'network_identity_from_text'
  out+=f"    let .Ok(input{i})=try std.text.from_utf8_slice({arr(r['input'])}) else{{assert false;return}}\n"
  if e['result']=='Ok':
   out+=f"    let .Ok(id{i})={fn}(input{i}) else{{assert false;return}}\n"+parse_asserts(f'id{i}',e)
  else:
   out+=f"    let .Err(.{e['error']}(error{i}))={fn}(input{i}) else{{assert false;return}}\n"
   out+=f"    let .Ok(payload{i})=try std.text.from_utf8_slice({arr(e['payload'])}) else{{assert false;return}}\n    assert error{i}==payload{i}\n"
  # Separate old raw-byte supported selector: no normalization expansion.
  out+=f"    assert network_from_name({arr(r['input'])}) is {bprofile(r['strict_raw_profile'])}\n"
 out+='}\n\n'
out+='test "network identity constructors including unsupported raw shapes" {\n'
for i,r in enumerate(ctors):
 k=r['type'];e=r['expected'];n=f'ctor{i}'
 if r['mode']=='try_new':
  if e['result']=='Err':
   out+=f'    let .Err(.NetworkSuffixRequired({n}))=network_identity_try_new(.{k}) else{{assert false;return}}\n    assert {n}=="testnet"\n';continue
  out+=f"    let .Ok({n})=network_identity_try_new(.{k}) else{{assert false;return}}\n"
 elif r['mode']=='with_suffix':out+=f"    let {n}=network_identity_with_suffix(.{k},{r['suffix']}u32)\n"
 else:out+=f"    let {n}=NetworkIdentity{{network_type:.Testnet,suffix:.None}}\n"
 out+=parse_asserts(n,e)
out+='}\n\n'
out+='test "network identity configured flag projection and strict supported profile" {\n'
for i,r in enumerate(flags):
 e=r['expected'];args=','.join([str(r['testnet']).lower(),str(r['devnet']).lower(),str(r['simnet']).lower(),str(r['suffix'])+'u32'])
 if e['result']=='Err':
  out+=f"    assert network_identity_config_projection({args}) is .Err(.{e['error']})\n"
 else:
  n=f'cfg{i}';p=e['ports']
  out+=f"    let .Ok({n})=network_identity_config_projection({args}) else{{assert false;return}}\n"
  out+=f"    assert {n}.profile is .{e['strict_profile']}\n    assert {n}.identity.network_type==.{e['type']} && {n}.identity.suffix=={blood_suffix(e['suffix'])}\n"
  out+=f"    assert {n}.name=={literal(e['bare'])} && {n}.prefixed_name=={literal(e['prefixed'])}\n"
  out+=f"    assert {n}.ports.p2p=={p['p2p']} && {n}.ports.rpc=={p['rpc']} && {n}.ports.borsh_rpc=={p['borsh_rpc']} && {n}.ports.json_rpc=={p['json_rpc']}\n"
out+='}\n'
# Original owner stage exactly four unchanged Blood sources, plus two
# additive sources in the same cap[] package. Nothing staged here.
base_files={n:(B/'consensus-params-activation'/n).read_bytes() for n in ['package.blood','params.blood','genesis.blood','params_tests.blood']}
assert b'caps: []' in base_files['package.blood']
added={'network_identity.blood':(D/'overlay/network_identity.blood').read_bytes(),'network_identity_tests.blood':out.encode()}
full={**base_files,**added}
ledger=lambda rows:''.join(f'{H(b)}  {n}\n' for n,b in sorted(rows.items())).encode()
base=ledger(base_files);stage=ledger(full)
groups=re.findall(r'^test "(.*?)" \{',out,re.M);assert len(groups)==6
old_count=sum(len(re.findall(br'^test "',b,re.M))for b in base_files.values());assert old_count==109
vectors=dict(text_rows=texts,constructor_rows=ctors,config_rows=flags,source_plan=dict(original_rust_ref=PINS['rust_commit'],projection_spans={'NetworkType declaration':[39,44],'NetworkType port/iter methods':[46,79],'NetworkType text/display':[107,131],'NetworkId fields (removed only wasm attrs)':[209,214],'NetworkId inherent methods':[216,288],'NetworkId text/display':[317,340],'Args flag network method':[209,217]},original_network_rs_sha256=H(source.encode()),rust_projection_scope='exact pinned methods with unrelated derives/pure error From glue only; no full original crate, no Borsh; Rust not run',strict_existing_profile=strict),counts=dict(text_cases=len(texts),text_accepts=sum(r['expected']['result']=='Ok'for r in texts),text_refuses=sum(r['expected']['result']=='Err'for r in texts),constructors=len(ctors),config_flags=len(flags),projected_rust_receipt_rows=len(expected_lines),new_blood_test_groups=len(groups),prior_blood_groups=old_count),actual_runtime=False,network=False,current_authority=False)
jbytes=(json.dumps(vectors,ensure_ascii=True,indent=2,sort_keys=True)+'\n').encode()
plan=dict(scope='pure additive owner only; no compiler or stage execution',main=PINS['main'],prior_source_paths=len(base_files),retained_paths=len(base_files),added_paths=list(added),proposed_source_paths=len(full),source_bytes=sum(map(len,full.values())),base_ledger_sha256=H(base),proposed_ledger_sha256=H(stage),expected_vector_sha256=H(jbytes),expected_rust_stdout_sha256=H(expected_stdout),rust_projection_source_sha256=H(projected.encode()),counts=vectors['counts'],test_groups=groups,old_package_capabilities=[],prior_strict_selector_preserved=True,raw_peer_unchanged=True,original_rust_actual=False,blood_actual=False,daemon_consumer_overlay=False)
outputs={'overlay/network_identity_tests.blood':out.encode(),'VECTORS.json':jbytes,'original_network_text_projection.rs':projected.encode(),'EXPECTED-RUST-OUTPUT.tsv':expected_stdout,'BASE-STAGE-SHA256.txt':base,'PROPOSED-STAGE-SHA256.txt':stage,'SOURCE-PLAN.json':(json.dumps(plan,indent=2,sort_keys=True)+'\n').encode()}
for name,b in outputs.items():assert (D/name).read_bytes()==b,name
print(json.dumps(plan,indent=2,sort_keys=True))
