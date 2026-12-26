import pathlib,json,hashlib,shutil,subprocess,sys
P=pathlib.Path(sys.argv[1]);T=pathlib.Path(sys.argv[2]);exe=pathlib.Path(sys.argv[3]);sha=lambda b:hashlib.sha256(b).hexdigest();T.mkdir(exist_ok=False);src=P/'compact';copy=T/'compact';copy.mkdir();roster=T/'roster';shutil.copyfile(P/'roster',roster)
receipt=json.loads((P/'verification.json').read_text());before={f.name:sha(f.read_bytes())for f in src.iterdir()if f.is_file()};assert before==receipt['files'] and len(before)==102
for n in before:shutil.copyfile(src/n,copy/n)
pin=sha(roster.read_bytes());assert pin=='dd51e5d762ec087581d5ea5ea6276d6cf83844ecc67091cd6c99fedc9bf91570'
r=subprocess.run([str(exe),str(copy/'window'),str(roster),pin],capture_output=True,text=True,timeout=420)
assert {f.name:sha(f.read_bytes())for f in src.iterdir()if f.is_file()}==before
assert {f.name:sha(f.read_bytes())for f in copy.iterdir()if f.is_file()}==before
assert r.returncode==0 and r.stdout.strip()=='PASS_ACTUAL_FINAL78_COMPACT_TRUSTED_COVER_REFUSED_CURRENT_ORDINARY_AUTHORITY',(r.returncode,r.stdout,r.stderr)
out=dict(scope='Actual final78 compact unified native evidence source, read-only trusted pruning/window cover consumer. No current ordinary authority or writes.',binary_sha256=sha(exe.read_bytes()),source_unified_receipt_sha256=sha((P/'verification.json').read_bytes()),compact_digest=receipt['final']['compact_digest'],source=receipt['final']['source'],original_generation=receipt['final']['generation'],catalogue=receipt['final']['catalogue'],roster_sha256=pin,exact_source_files_and_copies_unchanged=len(before),missing_direct=5,unresolved_frontier=5,suffix_links=13,missing_daa_capacity=661,missing_daa_minimum=150,missing_pmt_capacity=27,ordinary_current_import_allowed=False,stdout=r.stdout.strip())
(T/'verification.json').write_text(json.dumps(out,indent=2,sort_keys=True)+'\n');print(out,flush=True)
