"""Verify actual native process output against independent public archive receipt."""
import json, subprocess, sys
from pathlib import Path
binary=Path(sys.argv[1]).resolve(strict=True)
def run(*args):
    return subprocess.run([str(binary),*args],capture_output=True,text=True,timeout=180)
assert run('--version').returncode==0
assert run('--help').returncode==0
for args in [(),('run',),('testnet',),('--offline-lab',),('--offline-lab','replay-first-spend','bad')]:
    assert run(*args).returncode==2
p=run('--offline-lab','replay-first-spend')
assert p.returncode==0,p.stderr
got=dict(x.split('=',1) for x in p.stdout.strip().splitlines())
expected={
'scope':'CustomArchiveSkipPowOnly','source_row':'212','child_row':'214',
'before_utxos':'205','after_utxos':'211',
'signed_transaction':'457f02f71dd3e213297f52d816fba5415e0cda2303f5fbb205b3185cf192b69a',
'fee_sompi':'1','coinbase_payout0':'44000000001','coinbase_payout1':'44000000000',
'prestate':'bb50eae8c724445d5dcbab5df505b986d47fbdec9b4339d4e8315dc547e9023a',
'after_coinbase':'bcb22e56799f17891f956a848cf7f52a464c451e5c0107b587af6caeb2c3ec9f',
'result_state':'147704e523eb3aec34d20df7cb608d7a504bfd6b84287014f905732fa9e9caa8',
'sequence_commitment':'48819e63d44cb7ad38e367467fd3d30e8d389b1d28919d4eb77a8fc01e9d4c99',
'live_consensus':'false'}
assert got==expected,(got,expected)
print(p.stdout,end='')
print('8 native executable cases passed')
