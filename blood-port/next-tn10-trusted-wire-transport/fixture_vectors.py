"""No network. Prior pinned structural fixtures + independent pinned protoc synthetic proof frames."""
from pathlib import Path
import hashlib, json, subprocess, tempfile, re, sys, ast, shutil
D=Path(__file__).resolve().parent;W=D.parent/'next-tn10-trusted-inbound-framing';UP=Path(sys.argv[1]).resolve()
sha=lambda b:hashlib.sha256(b).hexdigest()
assert sha((W/'SHA256SUMS').read_bytes())=='4dacdd10a51a1d576d7de52102634c45ced15075c371d968a8fa73bb1d245d1f'
for line in (W/'SHA256SUMS').read_text().splitlines():
    dig,path=line.split('  ');assert sha((W/path).read_bytes())==dig
meta=json.loads((W/'VECTORS.json').read_text())
values={}
for line in (W/'vectors.blood').read_text().splitlines():
    z=re.fullmatch(r'priv fn v_(\w+)\(\)->Vec<u8> \{ (\[.*\]) \}',line)
    if z:
        value=bytes(ast.literal_eval(z.group(2)));assert sha(value)==meta['vectors'][z.group(1)]['sha256'];values[z.group(1)]=value
assert len(values)==len(meta['vectors'])
src=D.parent/'pruning-point-ibd-coordinator/fixtures.json';prior=json.loads(src.read_text())
point=values['point'];candidate=next(x for x in prior['fixed_synthetic_proofs'] if bytes.fromhex(x['id'])==point)
canonical=bytes.fromhex(candidate['canonical'])
assert hashlib.blake2b(canonical,digest_size=32,key=b'BlockHash').digest()==point
header=bytes.fromhex(prior['vectors']['pp_wire'])
assert header==bytes.fromhex(candidate['header'])
protoc=shutil.which('protoc') or shutil.which('vtkprotoc-pv5.13');assert protoc
with tempfile.TemporaryDirectory(prefix='trusted-wire-proto-') as td:
    t=Path(td);g=meta['upstream']
    for p in ['protocol/p2p/proto/p2p.proto','protocol/p2p/proto/messages.proto']:
        content=subprocess.check_output(['git','-C',str(UP),'show',g+':'+p]);assert sha(content)==meta['upstream_sources'][p]
        (t/Path(p).name).write_bytes(content)
    def protoc_run(mode,kind,raw,schema):
        return subprocess.check_output([protoc,f'-I{t}',f'--{mode}=protowire.{kind}',schema],input=raw)
    ht=protoc_run('decode','BlockHeader',header,'p2p.proto').decode()
    proof=[]
    for lvl in range(250,-1,-1):
        text=f'pruningPointProofChunk {{ chunk {{ {ht} }} level:{lvl} }} response_id:71'
        proof.append(protoc_run('encode','KaspadMessage',text.encode(),'messages.proto'))
    proof.append(protoc_run('encode','KaspadMessage',b'pruningPointProofChunksEnd {} response_id:71','messages.proto'))
keys=['history73','history0','history_bad73','chunk_a73','chunk_b73','meta_end73','pp73','tail73','done73','bad_merkle73','empty_chunk73','real_0']
first=[values[k] for k in ['history73','chunk_a73','chunk_b73','meta_end73','pp73']]+[values[f'tail_batch_{n}'] for n in range(1,99)]
last=[values['tail_batch_99'],values['done73']]
assert len(first)==103 and len(last)==2
def lit(v):return str(list(v))
def vecs(vs):return '['+','.join(lit(v) for v in vs)+']'
text='namespace kaspa.reference\n'
text+=f'priv fn trusted_fixture_point()->Vec<u8>{{{lit(point)}}}\n'
text+=f'priv fn trusted_fixture_canonical()->Vec<u8>{{{lit(canonical)}}}\n'
text+=f'priv fn trusted_fixture_proof()->Vec<Vec<u8>>{{{vecs(proof)}}}\n'
text+=f'priv fn trusted_fixture_first()->Vec<Vec<u8>>{{{vecs(first)}}}\n'
text+=f'priv fn trusted_fixture_last()->Vec<Vec<u8>>{{{vecs(last)}}}\n'
for k in keys:text+=f'priv fn trusted_fixture_{k}()->Vec<u8>{{{lit(values[k])}}}\n'
doc={'scope':'Synthetic singleton proof and synthetic trusted metadata/body framing only. Never valid current proof or authority. No mining, network or key use.', 'prior_manifest':sha((W/'SHA256SUMS').read_bytes()),'prior_synthetic_vectors':sha(src.read_bytes()),'upstream':meta['upstream'],'point':point.hex(),'canonical_sha256':sha(canonical),'proof_frames':[{'bytes':len(x),'sha256':sha(x)} for x in proof],'first_batch':[{'bytes':len(x),'sha256':sha(x)} for x in first],'last_batch':[{'bytes':len(x),'sha256':sha(x)} for x in last]}
if '--verify' in sys.argv:
    assert (D/'fixture_vectors.blood').read_text()==text
    assert json.loads((D/'FIXTURE-VECTORS.json').read_text())==doc
else:
    (D/'fixture_vectors.blood').write_text(text);(D/'FIXTURE-VECTORS.json').write_text(json.dumps(doc,indent=2)+'\n')
print('independent protoc proof',len(proof),'frames;',len(first)+len(last),'synthetic trusted frames')
