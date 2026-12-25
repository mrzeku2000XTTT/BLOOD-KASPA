import os,pathlib,sys,subprocess,hashlib,json,shutil
D=pathlib.Path(__file__).resolve().parent;P=pathlib.Path(os.environ['BLOOD_RESTORED_PORT_ROOT']);R=D.parent/'next-tn10-ibd-renegotiation-review';d=pathlib.Path(sys.argv[1])
subprocess.run([sys.executable,str(R/'stage.py'),str(d)],check=True)
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
expected=json.loads((R/'STAGE.json').read_text());actual=json.loads((d/'RENEGOTIATION-STAGE.json').read_text());assert actual==expected
for f in ['tests.blood','vectors.blood']:(d/'renegotiation'/f).unlink()
subprocess.run([sys.executable,str(D/'apply_read_views.py'),str(d/'blockserving/serving.blood'),str(d/'renegotiation/review.blood')],check=True)
o=d/'pruningchain';o.mkdir()
for f,w in [('pruning.blood','0245285a1532183ac286f07f7e352a4efafd2f79244f5f3954643ec98b89817f'),('coloring_dependency.blood','915fceeabe27098dcc8c410c78bc40e552b940fccecb66761dd791a9da5d6d35'),('dag_state_dependency.blood','33e2c47ee0d253c18685b492e6b25acaea64f1dd3e8eb433ef38ea2aa957c8c1'),('package.blood','77ca71282d2075dfd62b6b7f41070da07c1b20fb1ca63a4b0024bf1744545a1f')]:
 p=P/'pruning-point-chain'/f;assert sha(p)==w;shutil.copyfile(p,o/f)
o=d/'catchup';o.mkdir()
for f in D.glob('*.blood'):shutil.copyfile(f,o/f.name)
w=d/'workspace.blood';w.write_text(w.read_text().replace('"renegotiation"]','"renegotiation","pruningchain","catchup"]'))
pins={str(f.relative_to(d)):sha(f)for f in sorted(d.rglob('*.blood'))}
(d/'CATCHUP-STAGE.json').write_text(json.dumps(pins,indent=2)+'\n');print('catchup stage',len(pins),'sources')
