#!/usr/bin/env python3
"""Exact prior historical source/provenance overlay; no compiler/runtime or DB reads.
Verify static public pins, optionally compose supplied pristine source stage in memory.
Only explicit new source-only output may create files; never fetch, run or mount.
"""
if not __debug__:raise SystemExit('Assertions/verification must be enabled')
from pathlib import Path,PurePosixPath
import argparse,hashlib,json,os,re,stat,sys
sys.dont_write_bytecode=True
H=Path(__file__).resolve().parent
MAX_FILE=16*1024*1024;MAX_TOTAL=64*1024*1024
PUBLIC_PINNED_NODE='19a6a55c024694c962c18e5e060323cf3450da4e'
PARENT_MANIFEST='7101cb2e627bc6cc1be8aa44556fb122cda270e45857c9f3ca03f82b50cac9c3'
PROPOSED={
 'ROOTED53':'224cbb77167f9e30f9deeac7e3e20eddba5a06696868b67e47dd16d5a3fa3b4c',
 'ROOTED54':'da3b0a94e2bcceae8e209eea4d23a2d226787d2430d47ffff1d3e5d0ca07fe7e',
 'FULL53-VM':'e78356f0bdd825847178a9dbfd90f1faf72d660af1302d1d73f508017a3403f7',
 'FULL53-NATIVE':'84a2487d3434ade977aac162946615202ac47d83dda639a0dd27a14dfa3946e4'}
BASIS={'FULL53-VM':'4a1b137366c11e610a8987889acae8737e7861d9797b68241fcd5dcc68bd62d8','FULL53-NATIVE':'e8b050bf8f878776e7eb7e8976a3a7bd7c012c3713cf621bed51fc4bdcf82883'}
COUNTS={'ROOTED53':(198,201,4326646),'ROOTED54':(198,203,4334171),'FULL53-VM':(139,141,2363495),'FULL53-NATIVE':(145,147,14081928)}
def require(ok,what):
 if not ok:raise ValueError(what)
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def pathparts(n):
 p=PurePosixPath(n);require(not p.is_absolute()and str(p)==n and p.parts,'ordinary relative source path')
 require(all(re.fullmatch(r'[A-Za-z0-9._-]+',x)and x not in ('.','..')for x in p.parts),'unsafe relative source path');return p.parts
def root(x):
 p=Path(os.path.abspath(x));require(p.resolve(strict=True)==p and stat.S_ISDIR(p.lstat().st_mode),'ordinary existing source directory required');return p
def read(r,n,h=None):
 p=r;ps=pathparts(n)
 for x in ps[:-1]:
  p=p/x;require(stat.S_ISDIR(p.lstat().st_mode),'non-directory or source symlink')
 p=p/ps[-1];s=p.lstat();require(stat.S_ISREG(s.st_mode)and s.st_size<=MAX_FILE,'nonregular or oversized source')
 def stamp(st):return (st.st_mode,st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns)
 fd=os.open(p,os.O_RDONLY|getattr(os,'O_BINARY',0)|getattr(os,'O_NOFOLLOW',0))
 with os.fdopen(fd,'rb')as f:
  require(stamp(os.fstat(f.fileno()))==stamp(s),'source changed before read');b=f.read(MAX_FILE+1)
  require(stamp(os.fstat(f.fileno()))==stamp(s),'source changed during read')
 require(len(b)==s.st_size and len(b)<=MAX_FILE and stamp(p.lstat())==stamp(s),'source changed after read')
 if h is not None:require(sha(b)==h,'source hash mismatch '+n)
 return b
def ledger(d):return ''.join(f'{h}  {n}\n'for n,h in sorted(d.items())).encode()
def parse(b):
 out={}
 for l in b.decode('ascii').splitlines():
  h,n=l.split('  ',1);pathparts(n);require(re.fullmatch(r'[0-9a-f]{64}',h)and n not in out,'invalid ledger');out[n]=h
 require(ledger(out)==b,'noncanonical ledger');return out
def tree(r,pins):
 dirs={'/'.join(pathparts(n)[:k])for n in pins for k in range(1,len(pathparts(n)))};out={};size=0
 def walk(p,head=''):
  nonlocal size
  require(stat.S_ISDIR(p.lstat().st_mode),'unsafe source root or directory')
  for x in sorted(p.iterdir()):
   n=head+x.name;s=x.lstat()
   if stat.S_ISDIR(s.st_mode):require(n in dirs,'unlisted directory');walk(x,n+'/')
   else:
    require(stat.S_ISREG(s.st_mode)and n in pins,'unlisted or nonregular source');b=read(r,n,pins[n]);size+=len(b);require(size<=MAX_TOTAL,'source aggregate cap');out[n]=b
 walk(r);require(set(out)==set(pins),'incomplete exact source tree');return out
def packet(r,h):
 require(re.fullmatch(r'[a-f0-9]{64}',h),'explicit manifest pin required');p=parse(read(r,'PACKAGE-SHA256.txt',h));require('PACKAGE-SHA256.txt'not in p,'manifest cycle')
 return tree(r,p|{'PACKAGE-SHA256.txt':h})
def data_pins(pack,node):
 q=json.loads(pack['PUBLIC-SOURCE-PINS.json']);require(q['node_reference_commit']==PUBLIC_PINNED_NODE and q['epoch_parent_manifest']==PARENT_MANIFEST,'reference identity')
 data={}
 for x in q['node_public_sources']:
  n=x['path'];b=read(node,n,x['sha256']);require(blob(b)==x['git_blob'],'Git blob mismatch');data[n]=b
 require(len(data)==5,'expected five public node pins');return data
def prior_rooted(data):
 x=json.loads(data['blood-port/archive-wallet-original-roster/FINAL-STAGED-SHA256.json']);require(len(x)==198,'rooted source count')
 for n,h in x.items():pathparts(n);require(re.fullmatch(r'[a-f0-9]{64}',h),'rooted digest')
 return x
def prior_for(mode,data,ep):
 if mode.startswith('ROOTED'):return prior_rooted(data)
 suffix=mode.removeprefix('FULL53-');x=ep['ledgers/EPOCH-'+suffix+'-SHA256.txt'];require(sha(x)==BASIS[mode],'exact prior FullIndex epoch ledger');return parse(x)
def once(b,a,c):
 require(b.count(a)==1,'exact prior source transform');return b.replace(a,c,1)
def expected_legacy_native(data,pack):
 old=data['blood-port/archive-indexed-persistent-state/tests.blood'];require(sha(old)=='360af11c6c4345f23a46b3c2df0093ba21192ce1d48a16d682884c2ff1b7de99','legacy original test source')
 a=b'        assert verify_active(cold,3)\n';new=once(old,a,a+b'        assert exact_legacy_retained_checks(dst,midb,finalb,mid.header,final.header)\n');require(sha(new)=='95a099d561deb65701a020bb8b47c8b954f5658d56adb070129465e95fc040d9','exact prior legacy native test insertion')
 v=json.loads(data['blood-port/archive-full-address-index/fixture-manifest.json']);row=next(x for x in v['states']if x['row']==5000)
 expect=('[3u8,'+','.join(map(str,bytes.fromhex(row['state_digest'])[1:]))+']').encode()
 require(expect in pack['legacy-native-test-only/legacy_retained_native_checks.blood'],'public row5000 diagnostic state digest')
 return {'legacy_native_original_sha':sha(old),'legacy_native_derived_sha':sha(new),'legacy_native_helper_sha':sha(pack['legacy-native-test-only/legacy_retained_native_checks.blood']),'not_staged':True}
def expected_cli(data):
 old=json.loads(data['blood-port/archive-indexed-persistent-state/oracle.json']);full=json.loads(data['blood-port/archive-full-address-index/fixture-manifest.json']);s=next(x for x in full['states']if x['row']==5000);out=[]
 for x in old['generations']:
  row=x['row'];require(row in (4996,5000),'old legacy retained row')
  if row==5000:require((x['id'],x['root'],x['sequence'],x['count'])==(s['block'],s['root'],s['sequence'],s['count']),'independent row5000 identity')
  y={'mode':'historical-retained-read-provenance','scope':'known-custom450-legacy-boundary','row':row,'blockId':x['id'],'root':x['root'],'acceptedSequenceRoot':x['sequence'],'daaScore':s['daa']if row==5000 else None,'recordCount':x['count'],'stateDigest':s['state_digest']if row==5000 else None,'generation':x['manifest'],'revision':x['revision'],'activePointerChecked':False,'archiveOnly':True,'plannerAuthority':False,'currentAuthority':False,'liveAdmissionAllowed':False}
  out.append({'command':['archive-read-provenance','<EXACT_AUTHORIZED_DISPOSABLE_HISTORICAL_PREFIX>',str(row),x['manifest']],'prospective_exit':0,'all_fields':y,'exact_json_line_if_all_independently_known':json.dumps(y,separators=(',',':'))if row==5000 else None,'row4996_daa_digest_only_from_independent_actual_legacy_receipt':row==4996})
 require(len(out)==4 and out[1]['all_fields']['stateDigest']==out[3]['all_fields']['stateDigest'] and out[1]['all_fields']['generation']!=out[3]['all_fields']['generation'],'retained generation and digest distinction')
 obj={'status':'FUTURE_CLI_OUTPUT_ORACLE_UNRUN','old_legacy_oracle_source_sha256':sha(data['blood-port/archive-indexed-persistent-state/oracle.json']),'old_full_fixture_manifest_sha256':sha(data['blood-port/archive-full-address-index/fixture-manifest.json']),'actual_cli_executed':False,'cases':out}
 return (json.dumps(obj,indent=2)+'\n').encode()
def full_aliases(base,pack):
 # Full source maps already contain one exact reward/context and PoW
 # implementation; only names/dependency names change. No code/cap changes.
 delta={n.removeprefix('full-epoch-manifests/'):b for n,b in pack.items()if n.startswith('full-epoch-manifests/')}
 require(len(delta)==9,'nine exact manifest aliases')
 require(all(n.endswith('/package.blood')and n in base for n in delta),'manifest-only expected replacement')
 for n,b in delta.items():
  if n not in ('coinbase/package.blood','pow/package.blood'):
   require(b==base[n].replace(b'kaspa_coinbase_context_validation',b'kaspa_coinbase_reward').replace(b'kaspa_public_pow_validation',b'kaspa_pow'),'exact dependency-name-only substitution '+n)
  else:
   a=base[n]
   for field in ('caps','test_caps'):
    ka=re.search(rb'\b'+field.encode()+rb'\s*:\s*\[([^\]]*)\]',a);kb=re.search(rb'\b'+field.encode()+rb'\s*:\s*\[([^\]]*)\]',b)
    require((ka[1].strip()if ka else None)==(kb[1].strip()if kb else None),'manifest capability drift')
   require(re.findall(rb'Dep\s*\{\s*name\s*:\s*"([^"]+)"',a)==re.findall(rb'Dep\s*\{\s*name\s*:\s*"([^"]+)"',b),'canonical alias dependencies')
 return delta
def compose_in_memory(mode,base,pack,data,ep):
 prior=prior_for(mode,data,ep);require({n:sha(b)for n,b in base.items()}==prior,'pristine exact prior stage required');require(sum(map(len,base.values()))<=MAX_TOTAL,'base cap')
 common={n.removeprefix('shared-source/'):b for n,b in pack.items()if n.startswith('shared-source/')}
 require(set(common)=={'legacy_retained_observation.blood','legacy_retained_observation_tests.blood'},'two shared sources only')
 old=base.copy()
 if mode.startswith('ROOTED'):
  added={'archive-disk/'+n:b for n,b in common.items()}
  added['wallet-plan/rooted_retained_observation.blood']=pack['rooted-only/rooted_retained_observation.blood'];require(not set(added)&set(base),'unexpected existing observer');new=base|added
  if mode=='ROOTED54':
   n='wallet-plan/entry.blood';a=base[n]
   a=once(a,b'\\narchive-plan <existing-prefix>',b'\\narchive-read-provenance <existing-prefix> <4996|5000> <expected-generation-hex> (historical read-only metadata)\\narchive-plan <existing-prefix>')
   k=b'    if a.len()==3&&a[0]=="current-plan"{\n'
   a=once(a,k,b'''    if a.len()>=1&&a[0]=="archive-read-provenance"{
        let r=retained_provenance_cli(a);if r is .Err(e){return error(e)}
        let .Ok(j)=r else{return error(.WrongAnchor)};return emit(j,0)
    }
'''+k)
   new[n]=a;w='wallet-plan/rooted_retained_observation.blood';new[w]=once(new[w],b'pub fn observe_rooted_retained(',b'priv fn observe_rooted_retained(')
   new|={'wallet-plan/'+n.removeprefix('rooted-cli/'):b for n,b in pack.items()if n.startswith('rooted-cli/')}
  require(all(new[n]==b for n,b in old.items()if n!='wallet-plan/entry.blood' or mode!='ROOTED54'),'unexpected old rooted code change')
 else:
  alias=full_aliases(base,pack);new=base|alias|{'archive-full-disk/'+n:b for n,b in common.items()}
  require(all(new[n]==b for n,b in old.items()if n not in alias),'unexpected original full source change')
 q=pack['ledgers/'+mode+'-SHA256.txt'];require(sha(q)==PROPOSED[mode],'proposed exact ledger pin');after=parse(q)
 require({n:sha(b)for n,b in new.items()}==after,'exact final source map mismatch')
 y=COUNTS[mode];require((len(base),len(new),sum(map(len,new.values())))==y and y[2]<=MAX_TOTAL,'exact stage count/bytes')
 return new,after

def output_once(out,data,after,roots):
 p=Path(os.path.abspath(out));require(root(p.parent)==p.parent and not os.path.lexists(p),'fresh new output only')
 require(all(p!=q and p not in q.parents and q not in p.parents for q in roots),'output must not overlap any source root')
 p.mkdir(mode=0o700,exist_ok=False)
 for n,b in sorted(data.items()):
  cur=p;ps=pathparts(n)
  for x in ps[:-1]:
   cur=cur/x
   try:cur.mkdir(mode=0o700,exist_ok=False)
   except FileExistsError:pass
   require(stat.S_ISDIR(cur.lstat().st_mode),'unsafe fresh output path')
  with (cur/ps[-1]).open('xb')as f:f.write(b)
 require(tree(p,after)==data,'fresh exact output readback')

def static(pack,data,ep):
 q=expected_cli(data);require(sha(q)=='18cf94a30bfd9b6097a7cd192a7068029f18825595da1d7903ea45ca37e2ea64','exact previously frozen CLI source expectation')
 v=expected_legacy_native(data,pack)
 require(len(prior_rooted(data))==198,'rooted provenance');require(len(ep)==39 and sha(ep['PACKAGE-SHA256.txt'])==PARENT_MANIFEST,'exact original PR177 payloads plus manifest')
 for mode in PROPOSED:require(sha(pack['ledgers/'+mode+'-SHA256.txt'])==PROPOSED[mode] and len(parse(pack['ledgers/'+mode+'-SHA256.txt']))==COUNTS[mode][1],'exact proposed ledger')
 return {'status':'SOURCE_ONLY_STATIC_VERIFIED','public_source_pins':len(data),'original_pr177_packet_files':len(ep),'generated_cli_oracle_sha256':sha(q),'native_proposal':v,'actual_source_stage_supplied':False,'materialized':False,'actual_compiler':False,'actual_runtime':False,'planner_authority':False,'current_authority':False}

def main():
 a=argparse.ArgumentParser(description=__doc__);a.add_argument('--expected-manifest',required=True);a.add_argument('--node-source',required=True);a.add_argument('--epoch-packet',required=True)
 a.add_argument('--mode',choices=list(PROPOSED));a.add_argument('--base-stage');a.add_argument('--output');x=a.parse_args();node=root(x.node_source);ep_root=root(x.epoch_packet)
 pack=packet(H,x.expected_manifest);ep=packet(ep_root,PARENT_MANIFEST);data=data_pins(pack,node);result=static(pack,data,ep)
 require(bool(x.mode)==bool(x.base_stage),'explicit mode and corresponding pristine base stage required');require(x.output is None or x.base_stage is not None,'output requires explicit exact source stage')
 if x.base_stage:
  base_root=root(x.base_stage);prior=prior_for(x.mode,data,ep);old=tree(base_root,prior);new,after=compose_in_memory(x.mode,old,pack,data,ep)
  if x.output:
   output_once(x.output,new,after,[H,node,ep_root,base_root]);require(tree(base_root,prior)==old,'base input source changed');result['materialized']=True
  result.update({'status':'EXACT_SOURCE_ONLY_OVERLAY','actual_source_stage_supplied':True,'mode':x.mode,'source_files':len(new),'source_ledger_sha256':PROPOSED[x.mode]})
 print(json.dumps(result,sort_keys=True,indent=2))
if __name__=='__main__':main()
