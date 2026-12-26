#!/usr/bin/env python3
"""Actual native version/health interface from exact recorded receipts.
No archive/current reader process or network acquisition."""
from pathlib import Path
import argparse,hashlib,json,os,re,runpy,subprocess,sys
from types import SimpleNamespace
D=Path(__file__).resolve().parent;P=D.parent;U=P.parent;sys.dont_write_bytecode=True
iso=SimpleNamespace(**runpy.run_path(str(P/'peer-rust-reference-loopback/isolation.py'),run_name='verified_isolation'));sha=lambda x:hashlib.sha256(x).hexdigest()
def no_listeners():
 for n in ('/proc/net/tcp','/proc/net/tcp6'):
  assert not any(len(x.split())>3 and x.split()[3]=='0A'for x in Path(n).read_text().splitlines()[1:])
def main():
 a=argparse.ArgumentParser()
 for n in ('reader','work','receipt'):a.add_argument('--'+n,type=Path,required=True)
 a.add_argument('--outer-namespace',required=True);o=a.parse_args();assert os.getpid()==1;isolation,check=iso.activate(o.outer_namespace);no_listeners()
 source=[P/'unified-native-readiness-status/VERIFICATION.json',P/'archive-scope7-provenance-api/VERIFICATION.json',P/'current-ibd-resume-order-differential/VERIFICATION.json',P/'archive-scope7-sync-lifecycle/VERIFICATION.json'];raw=[p.read_bytes()for p in source];hashes=[sha(x)for x in raw];s,p,b,l=map(json.loads,raw)
 copies=o.work/'pinned';copies.mkdir();paths=[]
 for n,r in zip(('status','provenance','ibd','lifecycle'),raw):
  f=copies/(n+'.json');f.write_bytes(r);f.chmod(0o444);paths.append(f)
 # Independent original source contract, not a made-up live server version.
 cargo=(U/'Cargo.toml').read_text();net=(U/'consensus/core/src/network.rs').read_text();service=(U/'rpc/service/src/service.rs').read_text();ops=(U/'rpc/core/src/api/ops.rs').read_text()
 assert 'version = "2.3.0"'in cargo and '#[serde(rename_all = "lowercase")]'in net and 'pub enum NetworkType {\n    Mainnet,\n    Testnet,'in net
 assert 'Ok(GetCurrentNetworkResponse::new(*self.config.net))'in service and '&& !session.async_is_consensus_in_transitional_ibd_state().await'in service and 'is_sink_recent_and_connected(sink_daa_score_timestamp)'in service
 assert 'pub const RPC_API_VERSION: u16 = 1;'in ops and 'pub const RPC_API_REVISION: u16 = 1;'in ops
 expect_version=dict(implementation='BLOOD-KASPA',implementation_release_mode='read-only experimental native port',blood_compiler_version='0.0.22',rusty_kaspa_reference_version='2.3.0',rusty_kaspa_reference_commit='2607c4629fe3eddad4e957247c6955358fc96e04',reference_rpc_api_version=1,reference_rpc_api_revision=1,live_rpc_version_negotiated=False)
 original=s['actual_cases'][0]['report'];proj=l['independent_projection_results']
 def archive(k,prov,life):
  a=original[k];return dict(revision=a['revision'],row=a['row'],utxos=a['utxos'],selected_height=a['selected_height'],active_generation=a['joint_generation'],root=a['root'],sequence=a['sequence'],provenance_pin=p[prov],lifecycle_pin=proj[life],source_receipt=a['source_receipt'])
 expected=dict(schema_version=1,version=expect_version,configured_network_type='testnet',configured_network_id='testnet-10',network_active=False,public_peers_connected=False,live_rpc_server_running=False,server_version=None,p2p_id=None,mempool_size=None,current_virtual_daa_score=None,current_utxo_indexed=False,live_notification_available=False,health='archival_ready_current_blocked',is_synced=False,archival_ready_snapshot=True,archive_requires_recheck_before_use=True,current_diagnostic_recorded=True,archive_scope=7,archive_network='Custom450 original skip-PoW recorded archive',archive_high=archive('archive_high','high_provenance','high'),archive_inverse=archive('archive_inverse','inverse_provenance','inverse'),current=original['current'],first_ibd_prerequisite='AuthenticatedPredecessorAndPruning',missing_header_frontier_direct=5,missing_header_frontier_higher=41,missing_declared_pruning_point=1,scopes_not_merged=True,current_authority=False,current_state_write=False,current_state_discard=False,provenance_receipt_sha256=hashes[1],readiness_receipt_sha256=hashes[0],current_ibd_receipt_sha256=hashes[2],lifecycle_receipt_sha256=hashes[3])
 def unchanged():
  assert [p.read_bytes()for p in source]==raw and [p.read_bytes()for p in paths]==raw;no_listeners();check()
 results=[]
 def run_case(name,args,want=None,rc=0):
  folder=o.work/name;env=iso.isolated_env(folder);q=subprocess.Popen([str(o.reader),*map(str,args)],cwd=folder,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,stdin=subprocess.DEVNULL);out,err=q.communicate(timeout=20)
  assert q.returncode==rc,(name,q.returncode,out,err)
  if rc==0:
   assert err==b''and json.loads(out)==want,(name,out,err);rec=dict(report=json.loads(out),stdout_sha256=sha(out))
  else:assert out==b'';rec=dict(refused=True,error=err.decode().strip())
  unchanged();results.append(dict(case=name,pid=q.pid,rc=rc,files_unchanged=True,**rec));print('native release projection',name,rc,flush=True)
 args=['release-health',*paths,'--recorded-receipts-only']
 run_case('version',['version'],expect_version)
 run_case('release-health',args,expected)
 for i,name in enumerate(('status','provenance','ibd','lifecycle')):
  f=o.work/('wrong-'+name+'.json');v=bytearray(raw[i]);v[-2]^=1;f.write_bytes(v);x=args.copy();x[i+1]=f;run_case('changed-'+name,x,rc=2);assert f.read_bytes()==v
 swap=args.copy();swap[1],swap[2]=swap[2],swap[1];run_case('cross-receipt-swap',swap,rc=2)
 run_case('no-recorded-scope-marker',args[:-1],rc=3)
 run_case('no-version-extra',['version','unexpected'],rc=3)
 run_case('release-health-repeat',args,expected)
 d=dict(scope='native read-only release interface using exact preserved verified receipts, no child status or full node execution',isolation=isolation,reader_sha256=sha(o.reader.read_bytes()),receipt_sha256=hashes,original_rust_source_sha256={f:sha((U/f).read_bytes())for f in ('Cargo.toml','consensus/core/src/network.rs','rpc/service/src/service.rs','rpc/core/src/api/ops.rs')},actual_cases=results,original_receipts_unchanged=True,copies_unchanged=True,no_prior_native_acquisition_rerun=True,no_prior_archive_replay_rerun=True,no_current_readiness_rerun=True,public_network=False,current_authority=False,current_state_write=False,current_state_discard=False)
 o.receipt.write_text(json.dumps(d,indent=2)+'\n');print('all',len(results),'native version / recorded release-health checks exact',flush=True)
if __name__=='__main__':main()
