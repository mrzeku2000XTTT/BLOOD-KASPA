"""Exact old config, JSON and wire helpers; public original archival evidence, not copied server output."""
from pathlib import Path
import argparse,gzip,json,hashlib,shutil
H=Path(__file__).resolve().parent;assert __debug__
p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--upstream',type=Path,required=True);p.add_argument('--boot-stage',type=Path,required=True);p.add_argument('--boot-package',type=Path);p.add_argument('--out',type=Path,required=True);a=p.parse_args();M=a.repo.resolve()/'blood-port';U=a.upstream.resolve();B=a.boot_stage.resolve();P=(a.boot_package or M/'archive-configured-cold-boot').resolve();W=a.out.resolve();sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def ledger(r):return ''.join(f'{sha(f)}  {f.relative_to(r)}\n'for f in sorted(r.rglob('*'))if f.is_file())
assert sha(P/'STAGED-SHA256.txt')=='f712e64bfff8f533282c44dfd35c33d56a48842e0dfb65af4c6b3eabc99d6d17' and ledger(B)==(P/'STAGED-SHA256.txt').read_text()
W.mkdir();z=W/'caller';z.mkdir()
for path in ('pkg','daemon-config-pure','service-binding-pure'):shutil.copytree(B/path,W/path)
shutil.copyfile(B/'LICENSE',W/'LICENSE')
for f in ('client.blood','package.blood'):shutil.copyfile(H/f,z/f)
f=B/'dynamic-receiver/configured_binding.blood';assert sha(f)=='a6b11ba51fde8cb45a86a5c96429b16b9568a64641e52614b169479ec5cb99bd'
(z/'configured_binding.blood').write_text(f.read_text().replace('namespace kaspa.archive_dynamic','namespace kaspa.cold_caller'))
# Existing real readiness coordinator's bounded unique JSON parser and
# typed field accessors; lower byte ceiling is defined by caller.
f=M/'unified-native-readiness-status/status.blood';assert sha(f)=='91c212583b4a74d65e58d71461e44c38d1248edf98d3c28c50c2603e51e28fb0';s=f.read_text()
j=s[s.index('priv fn hex32('):s.index('priv fn absolute(')]+s[s.index('priv fn get('):s.index('priv fn arrstr(')]
(z/'json_helpers.blood').write_text('namespace kaspa.cold_caller\n'+j)
f=B/'dynamic-receiver/rpc_wire.blood';assert sha(f)=='3eff241999a22e5ba985d28b0dc5ad6e646d6bdce5cb676b516af9afde680209';s=f.read_text()
q=s[s.index('priv fn qappend('):s.index('priv fn qparse(')]
(z/'wire_helpers.blood').write_text('namespace kaspa.cold_caller\npriv fn cp(a:[u8])->Vec<u8>{let b:Vec<u8>=[];b.push_bytes(a);move b}\n'+q)
# Independent exact original public archive and previous physical/candidate
# oracles. No boot-produced readiness or server-produced wire used.
j=M/'archive-dynamic-joint-replay/oracle.json';c=M/'archive-dynamic-candidate-journal/oracle.json';ar=U/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz'
assert sha(j)=='adc1e6c23597398e2b0559f63194153e80d6acc86804c5753a8d8d9603180055' and sha(c)=='ee2f266660eceb6de57231599d3209f97713f42f3804ea66dc7e681d3fc7c62a' and sha(ar)=='b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970'
D=json.loads(j.read_text());C=json.loads(c.read_text())['generations'][-1];g=D['generations']
with gzip.open(ar,'rt')as f:
 cfg=json.loads(next(f));assert cfg['skip_proof_of_work'];rows=[json.loads(next(f))for _ in range(321)]
s='namespace kaspa.cold_caller\npriv fn original_expected(rev:u64)->Option<ArchiveExpected>{\n'
for i in (1,2):
 z0=g[i];h=rows[z0['row']]['header'];assert h['hash']==z0['id'] and h['utxoCommitment']==z0['root'] and h['acceptedIdMerkleRoot']==z0['sequence']
 d=dict(rev=i,genesis=rows[0]['header']['hash'],generation=z0['jointGeneration'],source=D['source_pin'],checkpoint=z0['checkpointPin'],state=z0['digest'],target=z0['id'],row=z0['row'],root=z0['root'],sequence=z0['sequence'],height=z0['highest'],count=z0['count'],proof=D['archive_proof_identity'],path=z0['pathPin'],candidate=C['digest'],blue=h['blueScore'],daa=h['daaScore'],transcript=C['transcriptPin'],report=C['reportPin'],local_prefix='cd78fbcb5f17bb74fb460153674c20b37ffa57fabe4a9f49be5ef3aa1883ef5e',companion='e7a866f950fd06ff284bfe17403958695efb4af3a46b1ebb29b959e3509775ff')
 assert all(isinstance(v,int) or (len(v)==64 and len(bytes.fromhex(v))==32)for v in d.values())
 s+='if rev=='+str(i)+'{return .Some(ArchiveExpected{'+','.join(k+':'+json.dumps(v)for k,v in d.items())+'})}\n'
(z/'expected.blood').write_text(s+'.None\n}\n')
(W/'workspace.blood').write_text('Workspace{members:["caller","daemon-config-pure","service-binding-pure","pkg/grpc","pkg/http","pkg/proto","pkg/schedule","pkg/tls","pkg/tls/io","pkg/verify"],toolchain:"0.0.22"}\n')
d=ledger(W);f=H/'STAGED-SHA256.txt'
assert f.is_file() and d==f.read_text()
print('Staged exact existing native config/json/transport and independent original source:',len(d.splitlines()),'files; stage ledger',hashlib.sha256(d.encode()).hexdigest())
