#!/usr/bin/env python3
"""Independent explicit typed cases. Original bounded compiled methods
derive semantic results, official pinned binary parse controls always
include a fatal unknown sentinel before any daemon startup."""
from pathlib import Path
import argparse,json,hashlib,os,subprocess,sys,runpy,re
from types import SimpleNamespace
D=Path(__file__).resolve().parent;P=D.parent;sys.dont_write_bytecode=True
iso=SimpleNamespace(**runpy.run_path(str(P/'peer-rust-reference-loopback/isolation.py'),run_name='isolation'))
sha=lambda b:hashlib.sha256(b).hexdigest()
DEFAULT=dict(testnet=False,devnet=False,simnet=False,netsuffix=10,ram=1.0,tracked=0,outbound=8,inbound=128,rpc=128,fd=8192,utxo=False,cov=False,con=False,add=False,log=False,nolog=False,archive=False,retention=None,preset=None,cache=None,override=False,wal=None)
FIELDS=['testnet','devnet','simnet','netsuffix','ram','tracked','outbound','inbound','rpc','fd','utxo','cov','con','add','log','nolog','archive','retention','preset','cache','override','wal']
MAP=['network_type','network_id','network_prefixed','suffix','p2p_port','grpc_port','borsh_port','json_port','fd_remaining','utxoindex_fd_limit','address_upper_bound','address_default_max','reference_mem_budget_bytes','reference_cache_budget_bytes']
def reference(exe,vals):
 def f(x):return '-'if x is None else str(int(x))if isinstance(x,bool)else str(x)
 raw=subprocess.check_output([str(exe),*[f(vals[k])for k in FIELDS]],timeout=20,text=True).splitlines()
 if raw[0].startswith('ERR '):return {'error':raw[0][4:]}
 assert raw[0].startswith('OK ')and len(raw)==2;cols=raw[0].split()[1:];assert len(cols)==14
 q={k:(x if i<3 else None if x=='-'else int(x))for i,(k,x)in enumerate(zip(MAP,cols))}
 preset,ms=raw[1].split();q.update(rocksdb_preset=preset,retention_period_ms=None if ms=='-'else int(ms));return q
def fixtures():
 out=[]
 def sem(name,argv,changes=None,extra=None,env=None,config=None,cpus=4,fd=8192):
  v=dict(DEFAULT,fd=fd,**(changes or {}));out.append(dict(name=name,argv=argv,vals=v,extra=extra or {},env=env or {},config=config,cpus=cpus,fd=fd))
 def bad(name,argv,error,env=None,config=None):
  out.append(dict(name=name,argv=argv,error=error,env=env or {},config=config,cpus=4,fd=8192))
 sem('mainnet-default',[],extra=dict(async_threads=4,log_level='INFO'))
 sem('testnet-default',['--testnet'],dict(testnet=True))
 sem('testnet-explicit10',['--testnet','--netsuffix=10'],dict(testnet=True,netsuffix=10))
 for n in (0,11,12,4294967295):sem('testnet-unsupported-'+str(n),['--testnet','--netsuffix='+str(n)],dict(testnet=True,netsuffix=n))
 sem('unused-mainnet-suffix',['--netsuffix=12'],dict(netsuffix=12))
 sem('devnet-port',['--devnet'],dict(devnet=True));sem('simnet-port',['--simnet'],dict(simnet=True))
 for a,b in (('testnet','devnet'),('testnet','simnet'),('devnet','simnet')):sem('conflict-'+a+'-'+b,['--'+a,'--'+b],{a:True,b:True})
 sem('three-network-conflicts',['--testnet','--devnet','--simnet'],dict(testnet=True,devnet=True,simnet=True))
 sem('explicit-fd-and-cpu',['-t=6','--utxoindex','--outpeers=0','--maxinpeers=8','--rpcmaxclients=12'],dict(utxo=True,outbound=0,inbound=8,rpc=12),extra=dict(async_threads=6),cpus=12,fd=4096)
 sem('fd-budget-equality',['--outpeers=7920','--maxinpeers=144'],dict(outbound=7920,inbound=144))
 sem('fd-range',['--rpcmaxclients=2147483648'],dict(rpc=2147483648));sem('fd-zero',[],fd=0)
 sem('fd-one-no-clients',['--outpeers=0','--maxinpeers=0','--rpcmaxclients=0'],dict(outbound=0,inbound=0,rpc=0),fd=1)
 sem('covenant-alone',['--covenant-index'],dict(cov=True))
 sem('utxo-covenant',['--utxoindex','--covenant-index'],dict(utxo=True,cov=True),extra=dict(utxoindex=True,covenant_index=True))
 sem('connect-addpeer-conflict',['--connect=127.0.0.1','--addpeer=127.0.0.2'],dict(con=True,add=True))
 sem('logdir-nolog-conflict',['--logdir','/unused','--nologfiles'],dict(log=True,nolog=True))
 sem('connect-normalized',['--connect=127.0.0.1:16111','--connect=[::1]:16211','--nodnsseed','--disable-upnp','--nogrpc'],dict(con=True),extra=dict(requested_connect=['127.0.0.1:16111','[::1]:16211'],disable_dns_seeding=True,disable_upnp=True,disable_grpc=True))
 sem('explicit-listen-externalip',['--listen=127.0.0.1:0','--externalip=127.0.0.1:1'],extra=dict(requested_listen='127.0.0.1:0',requested_externalip='127.0.0.1:1'))
 for n in (.099,.1,.3,1.,10.,10.0001):sem('ram-edge-'+str(n),['--ram-scale='+str(n)],dict(ram=n))
 sem('negative-ram',['--ram-scale=-1'],dict(ram=-1))
 for n in (0,14680063,14680064):sem('tracked-'+str(n),['--max-tracked-addresses='+str(n)],dict(tracked=n))
 for preset in ('hdd','lowio','default','LoWiO'):
  for scale in (.1,.5,1.,10.):sem('preset-'+preset+'-'+str(scale),['--rocksdb-preset='+preset,'--ram-scale='+str(scale)],dict(preset=preset,ram=scale))
 sem('invalid-preset',['--rocksdb-preset=bogus'],dict(preset='bogus'))
 sem('hdd-custom-cache',['--rocksdb-preset=hdd','--rocksdb-cache-size=2048','--rocksdb-wal-dir=/unused'],dict(preset='hdd',cache=2048,wal='/unused'),extra=dict(wal_dir='/unused',requested_cache_mib=2048))
 sem('lowio-zero-cache',['--rocksdb-preset=lowio','--rocksdb-cache-size=0'],dict(preset='lowio',cache=0))
 sem('default-cache-disregarded',['--rocksdb-preset=default','--rocksdb-cache-size=18446744073709551615'],dict(preset='default',cache=2**64-1),extra=dict(requested_cache_mib=2**64-1))
 sem('hdd-cache-overflow',['--rocksdb-preset=hdd','--rocksdb-cache-size=17592186044416'],dict(preset='hdd',cache=17592186044416))
 for n in (1.,2.,2.125,10.2):sem('retention-'+str(n),['--retention-period-days='+str(n)],dict(retention=n))
 sem('retention-archive-ignored',['--archival','--retention-period-days=1'],dict(archive=True,retention=1.),extra=dict(retention_ignored_archival=True))
 sem('mainnet-override-refused',['--override-params-file=/unused'],dict(override=True))
 sem('devnet-override-intent-only',['--devnet','--override-params-file=/unused','--reset-db','--yes','--unsaferpc','--enable-unsynced-mining'],dict(devnet=True,override=True),extra=dict(requested_override_params_file='/unused',requested_reset=True,requested_yes=True,requested_unsafe_rpc=True,requested_unsynced_mining=True))
 sem('short-appdir-loglevel-thread',['-b/unused','-d=debug','-t=5'],extra=dict(appdir='/unused',log_level='debug',async_threads=5))
 sem('flat-toml-env-cli',['--outpeers=2'],dict(testnet=True,outbound=2,preset='hdd'),extra=dict(async_threads=9,log_level='debug'),env={'KASPAD_TESTNET':'true','KASPAD_OUTPEERS':'4'},config='outpeers=6\nasync-threads=9\nrocksdb-preset=\'hdd\'\nloglevel="debug"\n')
 sem('flat-toml-underscore-comment-array',[],dict(con=True,cache=1024,preset='hdd'),extra=dict(requested_connect=['127.0.0.1','127.0.0.2:42'],appdir='/unused#literal',async_threads=6,requested_cache_mib=1024),config=' # comment\nconnect=["127.0.0.1","127.0.0.2:42"]\nrocksdb-preset="hdd"\nrocksdb-cache-size=1_024\nappdir="/unused#literal" # trailing\nasync-threads=6\n')
 sem('env-over-flag-default',[],dict(testnet=False,utxo=True),extra=dict(configured_enable_mainnet_mining=False),env={'KASPAD_TESTNET':'false','KASPAD_UTXOINDEX':'true','KASPAD_ENABLE_MAINNET_MINING':'false'},config='testnet=true\nutxoindex=false\n')
 sem('toml-override-externalip-original-ignored',[],extra=dict(requested_override_params_file=None,requested_externalip=None),config='override-params-file="/unused"\nexternalip="127.0.0.1"\n')
 sem('cli-peer-append-over-config',['--connect=127.0.0.3','--connect=127.0.0.4'],dict(con=True),extra=dict(requested_connect=['127.0.0.3','127.0.0.4']),config='connect=["127.0.0.1"]\n')
 sem('env-peer-over-config',[],dict(con=True),extra=dict(requested_connect=['127.0.0.2']),env={'KASPAD_CONNECTPEERS':'127.0.0.2'},config='connect=["127.0.0.1"]\n')
 sem('env-selected-config',[],dict(testnet=True,outbound=3),env={'KASPAD_CONFIGFILE':'{config}'},config='testnet=true\noutpeers=3\n')
 sem('cli-config-over-env',[],dict(devnet=True,outbound=1),env={'KASPAD_CONFIGFILE':'{missing}'},config='devnet=true\noutpeers=1\n')
 for name,args,e in [('unknown-mainnet',['--mainnet'],'UnknownArgument'),('missing-equals',['--outpeers','2'],'MissingEquals'),('short-missing-equals',['-t2'],'MissingEquals'),('duplicate-scalar',['--outpeers=1','--outpeers=2'],'Duplicate'),('duplicate-flag',['--testnet','--testnet'],'Duplicate'),('boolean-value',['--testnet=true'],'InvalidValue'),('malformed-number',['--outpeers=abc'],'InvalidValue'),('usize-overflow',['--outpeers=18446744073709551616'],'InvalidValue'),('suffix-overflow',['--netsuffix=4294967296'],'InvalidValue'),('nonfinite-ram',['--ram-scale=NaN'],'NonFiniteNumber'),('nonfinite-retention',['--retention-period-days=inf'],'NonFiniteNumber'),('invalid-peer',['--connect=localhost'],'InvalidValue'),('invalid-port',['--connect=127.0.0.1:65536'],'InvalidValue'),('missing-appdir',['--appdir'],'MissingValue'),('unknown-config-field',[],'UnknownConfigField')]:
  bad(name,args,e,config='unknown=1\n'if name=='unknown-config-field'else None)
 bad('duplicate-config-field',[],'DuplicateConfigField',config='outpeers=1\noutpeers=2\n');bad('unsupported-table',[],'UnsupportedConfigSyntax',config='[node]\noutpeers=1\n');bad('unsupported-env',[],'UnsupportedEnv',env={'KASPAD_UNKNOWN_EXAMPLE':'true'})
 return out
def main():
 a=argparse.ArgumentParser()
 for n in ('reader','reference','original','work','receipt'):a.add_argument('--'+n,type=Path,required=True)
 a.add_argument('--outer-namespace',required=True);o=a.parse_args();assert os.getpid()==1;isolation,check=iso.activate(o.outer_namespace)
 def no_network():
  check()
  for n in ('/proc/net/tcp','/proc/net/tcp6'):
   assert not any(len(x.split())>3 and x.split()[3]=='0A'for x in Path(n).read_text().splitlines()[1:])
 fs=fixtures();results=[]
 for c in fs:
  home=o.work/c['name'];home.mkdir();argv=c['argv'].copy();env=dict(c['env']);cfg=c['config']
  if cfg is not None:
   f=home/'config.toml';f.write_text(cfg);f.chmod(0o444)
   if env.get('KASPAD_CONFIGFILE')=='{config}':env['KASPAD_CONFIGFILE']=str(f)
   else:
    if env.get('KASPAD_CONFIGFILE')=='{missing}':env['KASPAD_CONFIGFILE']=str(home/'missing.toml')
    argv=['--configfile',str(f),*argv]
  old={p.name:sha(p.read_bytes())for p in home.iterdir()}
  q=subprocess.run([str(o.reader),'inspect-daemon-config','--cpus='+str(c['cpus']),'--fd-limit='+str(c['fd']),'--',*argv],cwd=home,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=20)
  assert not q.stderr,(c['name'],q.stderr);actual=json.loads(q.stdout)
  oracle={'error':c['error']}if 'error'in c else reference(o.reference,c['vals'])
  if 'error'in oracle:assert q.returncode==2 and actual['error']==oracle['error'],(c['name'],actual,oracle)
  else:
   assert q.returncode==0 and all(actual[k]==v for k,v in oracle.items())and all(actual[k]==v for k,v in c['extra'].items()),(c['name'],actual,oracle,c['extra'])
   # Original defaults plus independent typed case controls.
   assert actual['max_tracked_addresses']==c['vals']['tracked']and actual['ram_scale']==c['vals']['ram']and actual['outbound_target']==c['vals']['outbound']and actual['inbound_limit']==c['vals']['inbound']and actual['rpc_max_clients']==c['vals']['rpc']and actual['inspected_fd_limit']==c['fd']and actual['config_inspection_only']
  assert not actual['daemon_started']and not actual['network_active']and not actual['database_written'] and {p.name:sha(p.read_bytes())for p in home.iterdir()}==old
  no_network();results.append(dict(case=c['name'],rc=q.returncode,actual=actual,expected_original=oracle,typed_original_method_reference='vals'in c,files_unchanged=True))
  print('native config',c['name'],q.returncode,flush=True)
 # Original parser tests guarantee fatal unknown sentinel after every tested
 # input. If tested input is valid, sentinel is first error; if invalid, its
 # own lexical error appears first. No executable reaches daemon main.
 official=o.work/'original-parse-only';official.mkdir();sentinel='--__blood_inspect_fatal_sentinel__';lex=[]
 assert sha(o.original.read_bytes())=='1f5a7f21727488f0b579fd996a6b900c228a01a751fd05d9465c79cce4c80899'
 cases=[
 (['--testnet'],sentinel),(['--testnet','--netsuffix=12'],sentinel),(['--devnet','--simnet'],sentinel),(['-t=2'],sentinel),(['-bxyz'],sentinel),(['--appdir','x'],sentinel),(['--ram-scale=NaN'],sentinel),(['--ram-scale=-1'],sentinel),(['--outpeers=+1'],sentinel),(['--connect=127.0.0.1:0'],sentinel),(['--connect=[::1]:42'],sentinel),(['--connect=127.0.0.1','--addpeer=127.0.0.2'],sentinel),(['--configfile=missing'],sentinel),(['--rocksdb-preset=bogus'],sentinel),
 (['--mainnet'],"unexpected argument '--mainnet'"),(['--outpeers','2'],'equal sign is needed'),(['-t2'],'equal sign is needed'),(['--outpeers=abc'],'invalid value'),(['--outpeers=18446744073709551616'],'number too large'),(['--netsuffix=4294967296'],'not in 0..=4294967295'),(['--testnet=true'],'unexpected value'),(['--connect=localhost'],'invalid IP address syntax'),(['--connect=127.0.0.1:65536'],'invalid IP address syntax'),(['--testnet','--testnet'],'cannot be used multiple times'),(['--outpeers=1','--outpeers=2'],'cannot be used multiple times')]
 for aa,w in cases:
  q=subprocess.run([str(o.original),*aa,sentinel],cwd=official,env={},stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=10)
  s=q.stdout+q.stderr;assert q.returncode==1 and w in s,(aa,q.returncode,s,w)
  assert not list(official.iterdir());no_network()
  lex.append(dict(args=aa,fatal_sentinel_always_appended=True,first_error_contains=w,original_parse_control=True,rc=q.returncode,message=s.strip(),daemon_started=False))
 for aa,needle in [(['--help'],'--netsuffix'),(['--version'],'2.3.0')]:
  q=subprocess.run([str(o.original),*aa,sentinel],cwd=official,env={},stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=10);s=q.stdout+q.stderr;assert q.returncode==1 and needle in s and not list(official.iterdir());no_network();lex.append(dict(args=aa,first_error_contains=needle,rc=q.returncode,help_version_only=True,stdout_sha256=sha(s.encode()),daemon_started=False))
 # Explicit unsafe original path is not followed by inspection: nofollow
 # and size cap, check using isolated temporary config only.
 for name,path,error in [('missing-config',official/'missing.toml','ConfigRead'),('oversized-config',official/'big.toml','ConfigRead'),('symlink-config',official/'link.toml','ConfigRead')]:
  if name=='oversized-config':path.write_text(' ' * 16385)
  if name=='symlink-config':path.symlink_to(official/'big.toml')
  prev={p.name:(p.readlink().as_posix()if p.is_symlink()else sha(p.read_bytes()))for p in official.iterdir()}
  q=subprocess.run([str(o.reader),'inspect-daemon-config','--cpus=4','--fd-limit=8192','--','--configfile',str(path)],cwd=official,env={},capture_output=True,text=True,timeout=10);d=json.loads(q.stdout);assert q.returncode==2 and d['error']==error and not d['daemon_started']
  assert {p.name:(p.readlink().as_posix()if p.is_symlink()else sha(p.read_bytes()))for p in official.iterdir()}==prev
  results.append(dict(case=name,rc=2,actual=d,expected_original={'error':error},typed_original_method_reference=False,files_unchanged=True));no_network()
 z=dict(scope='bounded original kaspad argument/config/resource inspection only; compiled exact original methods over minimal stand-ins plus fatal-sentinel original Clap controls; no daemon startup',isolation=isolation,blood_reader_sha256=sha(o.reader.read_bytes()),original_binary_sha256=sha(o.original.read_bytes()),compiled_original_reference_sha256=sha(o.reference.read_bytes()),native_cases=results,original_parser_controls=lex,semantic_reference_cases=sum(x['typed_original_method_reference']for x in results),native_valid=sum(x['rc']==0 for x in results),native_refused=sum(x['rc']!=0 for x in results),all_native_files_unchanged=True,daemon_started=False,network_active=False,database_written=False,reference_scope_only=True)
 o.receipt.write_text(json.dumps(z,indent=2)+'\n');print('all',len(results),'native CLI cases,',z['semantic_reference_cases'],'compiled-original method comparisons,',len(lex),'actual original parser-only controls; no daemon',flush=True)
if __name__=='__main__':main()
