import hashlib,json,os,pathlib,shutil,subprocess,sys
D=pathlib.Path(__file__).resolve().parent;R=D.parent/'next-tn10-relay-orphan-progression';stage=pathlib.Path(sys.argv[1])
subprocess.run([sys.executable,str(R/'recovery_stage.py'),str(stage)],check=True)
assert hashlib.sha256((stage/'RECOVERED-STAGE.json').read_bytes()).hexdigest()=='5b056afd0dcc4314908c7743ccabe1dc39af54379934744602445c6560fb7b5b'
for k in ['tests.blood','vectors.blood']:(stage/'orphan'/k).unlink()
out=stage/'regression';out.mkdir()
for k in ['package.blood','fixture.blood','tests.blood']:shutil.copyfile(D/k,out/k)
w=stage/'workspace.blood';w.write_text(w.read_text().replace('"orphan"],','"orphan","regression"],'))
pins={str(f.relative_to(stage)):hashlib.sha256(f.read_bytes()).hexdigest()for f in sorted(stage.rglob('*.blood'))}
(stage/'REGRESSION-STAGE.json').write_text(json.dumps(pins,indent=2)+'\n')
print('independent source pins',len(pins))
