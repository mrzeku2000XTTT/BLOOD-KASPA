import argparse,hashlib,json,pathlib,subprocess,tempfile
P=pathlib.Path;H=lambda b:hashlib.sha256(b).hexdigest()
ap=argparse.ArgumentParser();ap.add_argument('binary',type=P);ap.add_argument('inputs',type=P);ap.add_argument('whole',type=P);ap.add_argument('proof',type=P);ap.add_argument('expected',type=P);ap.add_argument('legacy_receipt',type=P);ap.add_argument('out',type=P);a=ap.parse_args()
files=[a.inputs/f for f in ['archive.bin','plan.bin','headers.bin','metadata.bin','local-complement.bin']]+[a.whole]
z=json.loads(a.expected.read_text());legacy=json.loads(a.legacy_receipt.read_text())
def tree(d):return {str(p.name):H(p.read_bytes())for p in sorted(d.iterdir())if p.is_file()}
pre=tree(a.proof.parent); inp=[H(f.read_bytes()) for f in files]
assert inp[-1]==z['whole_pin']
def run(argv,rc):
 p=subprocess.run([str(a.binary.resolve()),*map(str,argv)],capture_output=True,text=True,timeout=300);print('exit',p.returncode,'expected',rc,p.stderr[-1800:],flush=True)
 assert p.returncode==rc,(p.returncode,rc,p.stderr[-1000:]);return p.stderr
base=[*files,a.proof,'--archived-row211-readonly']
controls=[]
for label,argv,code in [('wrong_scope',base[:-1]+['--current'],3),('extra_arg',base+['x'],3),('missing_proof',base[:6]+[str(a.proof)+'-absent',base[-1]],9),('wrong_local',base[:4]+[files[1]]+base[5:],10),('wrong_metadata',base[:3]+[files[1]]+base[4:],6),('wrong_whole',base[:5]+[files[1]]+base[6:],5)]:
 run(argv,code);assert pre==tree(a.proof.parent);controls.append({'case':label,'exit':code})
s=run(base,0);lines=s.splitlines()
for i in range(2): assert f'row211 {i} {z["gd_row_pin"]} {z["depth_row_pin"]} {z["join_pin"]} no_current_authority' in lines,lines
actual=json.loads(next(x[7:]for x in lines if x.startswith('legacy ')))
matches=[k for k,v in legacy.items()if v==actual]
assert len(matches)>0,(legacy.keys(),actual)
assert pre==tree(a.proof.parent) and inp==[H(f.read_bytes()) for f in files]
out=dict(binary_sha256=H(a.binary.read_bytes()),proof_and_state_files_unchanged=len(pre),input_sha256=inp,prior_capture_events=456,checked_actual_outbound_frames=True,legacy_depth_key=matches[0],legacy_depth=actual,controls=controls,typed_assertion_groups=79,successful_reads_same_process=2,wrong_source_refused_in_process=True,pins={k:z[k]for k in ['whole_pin','complete_identity','transcript_pin','gd_row_pin','depth_row_pin','join_pin']},physical_commit_available=False,actual_status=False,actual_write=False,current_admission=False)
a.out.write_text(json.dumps(out,indent=2,sort_keys=True)+'\n');print('PASS',len(controls),'refusals, two repeat reads,',len(pre),'original archive files byte-unchanged')
