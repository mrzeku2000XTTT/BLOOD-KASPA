#!/usr/bin/env python3
"""Exact source-only projection of existing parity wire helpers + Reply type.
Default just verifies tiny projection in memory; --out only on future serial
approved hard-capped scratch. This is a private pure test workspace, not an
RPC package/server or a new notification authority.
"""
import hashlib,json,argparse,pathlib as P,re
H=P.Path(__file__).resolve().parent;sha=lambda b:hashlib.sha256(b).hexdigest()
PARENT_MANIFEST='102e2fd3cb52fe6c4f0921d0522484f94c4c83cc5e3abd252f1078f5f07b4500'
PARITY='4a5a12fe3a2431649c62e635fdad9d8d3834de940390d65411454a5404337b36'
REPLY='e992ae76cf8fd6f19310bc3605b2f1d8bc9046176659d2f7c06a287a0c1165ee'
LICENSE='fb06b99a835c4cdade7f2f180fd87c0198d552cf1e0cd14c34716411b009a92f'
PARITY_PATH='node-rpc-genesis-parity/app/parity.blood';REPLY_PATH='node-grpc-readonly-loopback/app/protocol.blood'
ENTRY=b'Workspace { members: ["reply-shape", "notify-pure"], toolchain: "0.0.22" }\n'
REPLY_MANIFEST=b'Package { name: "kaspa_rpc_reply_shape_pure", src: ".", caps: [] }\n'
TEST_MANIFEST=b'Package { name: "kaspa_rpc_notify_controls_pure", src: ".", caps: [], deps: [Dep { name: "kaspa_rpc_reply_shape_pure", caps: [] }] }\n'
TESTS=('notify_controls.blood','notify_state_tests.blood','notify_wire_tests.blood')
def pin(path,h):
 assert path.is_file() and not path.is_symlink();b=path.read_bytes();assert sha(b)==h,path;return b
def cut(b,start,end):
 assert b.count(start)==1 and b.count(end)==1
 a=b.index(start);z=b.index(end);assert a<z;return b[a:z]
def one_line(b,line):
 assert b.count(line)==1;return line

def derive(bp,proposal):
 ledger=pin(proposal/'PACKAGE-SHA256.txt',PARENT_MANIFEST)
 pins={n:h for h,n in (l.split('  ',1) for l in ledger.decode().splitlines())};assert len(pins)==8
 all_prior={n:pin(proposal/n,h) for n,h in pins.items()}
 parity=pin(bp/PARITY_PATH,PARITY);reply=pin(bp/REPLY_PATH,REPLY)
 # Retain exact byte slices from the original *actual* existing owner.
 # No substitute parser, no rewritten protobuf envelope, no network owner.
 # Drop ONLY helpers/declarations that the pure controls never reference.
 projection=(one_line(parity,b'namespace kaspa.rpc_parity\n')+
    one_line(parity,b'const MAX_MESSAGE:u64=4096\n')+
    cut(parity,b'@derive(Copy)\nstruct Var {value:u64,next:u64}\n',b'priv fn strbytes(')+
    cut(parity,b'priv fn hx(',b'priv fn f64field(')+
    cut(parity,b'priv fn wrap(',b'pub fn initialize('))
 names=[n.decode() for n in re.findall(rb'(?m)^priv fn ([a-z0-9_]+)\(',projection)]
 assert names==['cp','hx','vr','request','var','scalar','bytes','wrap']
 reply_shape=one_line(reply,b'namespace kaspa.rpc_lab\n')+one_line(reply,b'pub enum Reply { Message(Vec<u8>), Malformed, Unsupported }\n')
 # Explicit absence of any current effect authority or runtime entry.
 assert b'pub fn initialize' not in projection and b'pub fn dispatch' not in projection and b'std.sys.' not in projection
 assert b'needs {' not in projection and b'provide {' not in projection and b'pub fn' not in reply_shape
 for n in TESTS:
  source=all_prior[n];assert b'needs {' not in source and b'provide {' not in source and b'std.sys.' not in source
 files={'workspace.blood':ENTRY,'LICENSE':pin(bp.parent/'LICENSE',LICENSE),
  'reply-shape/package.blood':REPLY_MANIFEST,'reply-shape/reply.blood':reply_shape,
  'notify-pure/package.blood':TEST_MANIFEST,'notify-pure/existing_parity_wire.blood':projection}
 files.update({f'notify-pure/{n}':all_prior[n] for n in TESTS})
 assert sum(1 for n in files if n.endswith('/package.blood'))==2 and len(files)==9
 assert sum(b.count(b'test "') for n,b in files.items() if n.endswith('_tests.blood'))==6
 assert b'caps: []' in REPLY_MANIFEST and b'caps: []' in TEST_MANIFEST
 result={'status':'PURE_SOURCE_PROJECTION_UNCOMPILED_UNMATERIALIZED','packages':2,'test_blocks':6,'source_files':len(files),'source_bytes':sum(map(len,files.values())),
  'source_sha256':{n:sha(data)for n,data in sorted(files.items())},
  'original_blood_owner_source_sha256':{PARITY_PATH:PARITY,REPLY_PATH:REPLY},'original_repo_license_sha256':LICENSE,
  'frozen_notification_proposal_manifest_sha256':PARENT_MANIFEST,'exact_parity_helper_symbols':names,'observed_original_event':False,'actual_blood_tested':False,
  'current_notification_registration':False,'runtime_entry':False,'capabilities':[],'native_rpc_listener':False,
  'original_official_shape_comparisons_retained':18,'original_block_toggle_cases':4,'original_virtual_transition_cases':12,'strict_malformed_request_cases':8,
  'official_control_pair_cases':7,'authentic_archive_endpoint_format_cases':3}
 return files,result

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--blood-port',type=P.Path,required=True);p.add_argument('--proposal',type=P.Path,required=True);p.add_argument('--emit-plan',action='store_true',help='Source-only print canonical expected plan, no write');p.add_argument('--out',type=P.Path,help='Future explicitly approved private capped stage only');a=p.parse_args()
 files,result=derive(a.blood_port,a.proposal);expected=json.dumps(result,sort_keys=True,indent=2)+'\n'
 if a.emit_plan:
  assert a.out is None;print(expected,end='');return
 assert (H/'PURE-PROJECTION.json').read_text()==expected
 if a.out is not None:
  dest=a.out;assert dest.parent.is_dir() and not dest.exists() and not dest.is_symlink()
  # Only an actual private tmpfs mounted by authorized serial runner allowed.
  s=__import__('os').statvfs(dest.parent);assert s.f_blocks*s.f_frsize==256*1024**2
  assert (s.f_bavail*s.f_frsize)-result['source_bytes']>=200*1024**2
  dest.mkdir()
  for n,data in files.items():
   p=dest/n;p.parent.mkdir(parents=True,exist_ok=True)
   with p.open('xb') as f:f.write(data)
  assert {str(f.relative_to(dest)):sha(f.read_bytes())for f in dest.rglob('*')if f.is_file()}==result['source_sha256']
 print('PASS pure projection source pins:',result['packages'],'no-cap packages',result['source_files'],'files',result['source_bytes'],'bytes',result['test_blocks'],'test blocks; no authority or compiled test'+(' (fresh private future test stage materialized)' if a.out else ' (in memory only)'))
if __name__=='__main__':main()
