#!/usr/bin/env python3
"""Stage only pinned source, no inherited tests or native node build."""
import hashlib,pathlib,subprocess,sys,json,os
here=pathlib.Path(__file__).resolve().parent
prior=(pathlib.Path(os.environ['BLOOD_RESTORED_PORT_ROOT']) if 'BLOOD_RESTORED_PORT_ROOT' in os.environ else here.parent)/'tn10-local-predecessor-authority'
path=prior/'run_tests.sh'
assert hashlib.sha256(path.read_bytes()).hexdigest()=='1ca386014ef0a087dcdbcba9624cca1328a0ff085ab2554f6dae1ddf08f44bb7'
assert hashlib.sha256((prior/'authority.blood').read_bytes()).hexdigest()=='17fb409149836a62db78e1607de2c5c6fa5ff2cdb57e781e1f0d4fa98bb698d8'
s=path.read_text();prefix=s[:s.index('cp "$here"/*.blood "$scratch/node/"')]
prefix=prefix.replace('here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"','here="$2"').replace('scratch="$(mktemp -d "${TMPDIR:-/tmp}/blood-tn10-node.XXXXXX")"','scratch="$1"')
assert 'here="$2"' in prefix and 'scratch="$1"' in prefix
workspace=next(l for l in s.splitlines() if l.startswith("printf 'Workspace"))
prefix+='cp "$here"/{package,authority}.blood "$scratch/node/"\nmkdir -p "$scratch/orphan"\ncp "$3"/*.blood "$scratch/orphan/"\n'+workspace.replace('"node"],','"node","orphan"],')+'\n'
stage=pathlib.Path(sys.argv[1]).resolve();assert stage.is_dir() and not any(stage.iterdir())
subprocess.run(['bash','-c',prefix,'--',str(stage),str(prior),str(here)],check=True)
pins={}
for f in sorted(stage.rglob('*.blood')):
 assert f.is_file()
 pins[str(f.relative_to(stage))]=hashlib.sha256(f.read_bytes()).hexdigest()
(stage/'RECOVERED-STAGE.json').write_text(json.dumps(pins,indent=2)+'\n')
print('Source pins:',len(pins))
print('Stage SHA:',hashlib.sha256((stage/'RECOVERED-STAGE.json').read_bytes()).hexdigest())
