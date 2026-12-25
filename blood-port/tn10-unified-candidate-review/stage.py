"""Install one additional real command into the reviewed unified node stage."""
from pathlib import Path
import sys,hashlib,importlib.util,shutil
H=Path(__file__).resolve().parent
def stage(source,ws):
 d=H.parent/'next-acquisition-integration'
 for name,pin in [('stage.py','5a847d93402280a4a2024d33611efc3608e5cd9874d8af1b32f00bb4e0ae4733'),('locator.blood','8781a52f7a922c56f9759e591a4530e29fce1d7455cb41a14aaeae9320bc0056'),('locator_tests.blood','fedc5f4934488ae7460d2da2a553b177ac4e8f35858a3e8237a88282e172716c')]:
  if hashlib.sha256((d/name).read_bytes()).hexdigest()!=pin:raise RuntimeError('Unexpected locator stage input '+name)
 s=importlib.util.spec_from_file_location('locator_stage',d/'stage.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
 m.stage(source,ws);ac=ws/'native-acquire';shutil.copyfile(H/'review.blood',ac/'candidate_review.blood')
 m.replace(ac/'bridge.blood',' if cmd==.Some("locator-review")',' if cmd==.Some("candidate-review"){return candidate_review_command()}\n if cmd==.Some("locator-review")')
 m.replace(ws/'native-node/unified_entry.blood',' locator-review FRAME SHA',' candidate-review BLOCK_ID (read only)\\n--offline-acquire <prefix> <roster-file> <roster-sha256> locator-review FRAME SHA')
if __name__=='__main__':stage(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve())
