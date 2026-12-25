from pathlib import Path
import sys,re,subprocess
H=Path(__file__).resolve().parent;d=Path(sys.argv[1]);engine=sys.argv[2]
subprocess.run([sys.executable,str(H/'materialize.py')],check=True)
src=(H/'source-fixture.blood.native').read_text()
n=2054 if engine=='native' else 7
functions=re.findall(r'^fn src\d+\(\)->kaspa.archive_context.SourceBlock.*?$',src,re.M)
assert len(functions)==2054
text='namespace kaspa.archive_scalable\n'+'\n'.join(functions[:n])+'\n'
text+='fn fixture()->Vec<kaspa.archive_context.SourceBlock>{let v:Vec<kaspa.archive_context.SourceBlock>=[];'+''.join(f'v.push(src{i}())\n' for i in range(1,n+1))+'v}\n'
(d/'continuous/fixture_support_tests.blood').write_text(text)
