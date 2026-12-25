import pathlib,sys,subprocess,hashlib,json,shutil
D=pathlib.Path(__file__).resolve().parent;L=D.parent/'next-tn10-orphan-tx-dependency-review';d=pathlib.Path(sys.argv[1])
subprocess.run([sys.executable,str(L/'stage.py'),str(d)],check=True)
p=json.loads((d/'ORPHAN-TX-STAGE.json').read_text())
assert p['orphantx/orphan_dependency.blood']=='fc91a1f168f7c5799e88ddaafb22d19d4fea8cc1ec1b4cdec9d0cc304521972f'
# Preserve original durable base; deterministic source-only overlay.
f=d/'orphantx/orphan_dependency.blood';subprocess.run([sys.executable,str(D/'apply_orphan_provenance.py'),str(f),str(f)],check=True)
for name in ['tests.blood','vectors.blood']:(d/'orphantx'/name).unlink()
w=d/'workspace.blood';w.write_text(w.read_text().replace('"orphantx"],','"orphantx","revalidation"],'))
out=d/'revalidation';out.mkdir()
for f in D.glob('*.blood'):shutil.copyfile(f,out/f.name)
pins={str(f.relative_to(d)):hashlib.sha256(f.read_bytes()).hexdigest()for f in sorted(d.rglob('*.blood'))}
(d/'REVALIDATION-STAGE.json').write_text(json.dumps(pins,indent=2)+'\n')
print('orphan revalidation staged',len(pins),'sources')
