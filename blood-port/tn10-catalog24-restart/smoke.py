"""Copy the actual independently verified unified-node fixture, then test catalog-only publication.
No writes to input current sync or to original files. Kill only our own fixture child.
"""
import hashlib,json,os,select,shutil,signal,stat,subprocess,sys
from pathlib import Path
exe=Path(sys.argv[1]);d=Path(sys.argv[2]);d.mkdir(exist_ok=False)
o=json.loads(Path(sys.argv[3]).read_text())['generations'];input_prefix=Path(sys.argv[4]).resolve();prefix=d/'node'
sha=lambda b:hashlib.sha256(b).hexdigest()
# Original artifact contains only actual synthetic fixture state; no generic DB access.
src={}
for p in sorted(input_prefix.parent.glob(input_prefix.name+'-*')):
    n=p.name[len(input_prefix.name):]
    assert stat.S_ISREG(p.lstat().st_mode) and len(n)<100 and p.stat().st_size<=16777216
    assert not n.startswith('-catalog24')
    dest=d/('node'+n);shutil.copyfile(p,dest);src[dest.name]=(p,sha(p.read_bytes()),p.stat().st_size)
assert 16<=len(src)<=128
def verify_original():
    for n,(p,digest,length)in src.items():
        assert p.stat().st_size==length and sha(p.read_bytes())==digest
        assert (d/n).stat().st_size==length and sha((d/n).read_bytes())==digest
verify_original()
for j in o:
    assert sha((d/('node-sync-generation-'+j['sync'])).read_bytes())==j['sync']
    assert sha((d/('node-catalog-manifest-'+j['catalog'])).read_bytes())==j['catalog']
assert (d/'node-sync-active').read_bytes()[8:40].hex()==o[-1]['sync']
assert sha((d/'node-catalog-active.manifest').read_bytes())==o[-1]['catalog']
agg=sha(b''.join(n.encode()+b'\0'+bytes.fromhex(v[1])for n,v in sorted(src.items())))
print(f'Copied actual {len(src)} verified unified fixture files; aggregate SHA256 {agg}; source and copy immutable.',flush=True)
marker=d/'node-catalog24-published-active';archive=d/'node-catalog24-archive-active.manifest'
def check_inner():
    assert sha(archive.read_bytes())==o[7]['archive_digest']
    for k,pg in enumerate(o[7]['pages']):
        assert sha((d/f'node-catalog24-page-{k:02x}-active.manifest').read_bytes())==pg['digest']
p=subprocess.Popen([str(exe),'stage',str(prefix)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
try:
    ready,_,_=select.select([p.stdout],[],[],1200);assert ready
    line=p.stdout.readline()
    if line!=b'CATALOG24_FIVE_STAGED_OLD_GLOBAL_NEW_INNER\n':
        raise AssertionError((line,p.poll(),p.stderr.read()if p.poll()is not None else b''))
    assert sha(marker.read_bytes())==o[6]['global_digest'];check_inner();verify_original()
    p.kill();p.wait(timeout=30);assert p.returncode==-signal.SIGKILL
    assert sha(marker.read_bytes())==o[6]['global_digest'];check_inner();verify_original()
    print('SIGKILL after actual final archive/pages advanced, five-staged prior global selection intact; current unified node untouched.',flush=True)
finally:
    if p.poll() is None:p.kill();p.wait(timeout=30)
    p.stdin.close();p.stdout.close();p.stderr.close()
r=subprocess.run([str(exe),'resume',str(prefix)],capture_output=True,timeout=1200)
assert r.returncode==0 and r.stdout==b'CATALOG24_FRESH_ACTIVATE_EXACT_NATIVE_STATUS\n',(r.returncode,r.stdout,r.stderr)
assert sha(marker.read_bytes())==o[7]['global_digest'];check_inner();verify_original()
print('Fresh native process reopened old coherent refs, published exact successor with actual existing native status; 306/49/150.',flush=True)
r=subprocess.run([str(exe),'verify',str(prefix)],capture_output=True,timeout=1200)
assert r.returncode==0 and r.stdout==b'CATALOG24_COLD_306_49_150_ZERO_ADMISSION\n',(r.returncode,r.stdout,r.stderr)
verify_original();print('Second fresh native process independently rebuilt exact archival/current evidence; current authority still zero.',flush=True)
old=marker.read_bytes();bad=bytearray(old);bad[44]^=1;marker.write_bytes(bad)
r=subprocess.run([str(exe),'verify',str(prefix)],capture_output=True,timeout=1200);assert r.returncode!=0 and r.stdout==b''
marker.write_bytes(old)
r=subprocess.run([str(exe),'verify',str(prefix)],capture_output=True,timeout=1200)
assert r.returncode==0 and r.stdout==b'CATALOG24_COLD_306_49_150_ZERO_ADMISSION\n'
verify_original();print('Corrupted selection refused and exact restoration verified. No current state mutation.',flush=True)
