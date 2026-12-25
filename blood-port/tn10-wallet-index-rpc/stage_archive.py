#!/usr/bin/env python3
"""Materialize the exact previous authenticated original archive staging;
add only the read-only secondary index and its source-checked tests."""
from pathlib import Path
import hashlib,json,os,re,shlex,shutil,subprocess,sys
H=Path(__file__).resolve().parent; P=H.parent; U=P/'wallet-unsigned-file-review'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 s=(U/'test.sh').read_text()
 assert sha(U/'test.sh')=='7657e945c8cb61d126e942fa6908a993ccc8d64b4fdddacd2af45d551a76928d'
 cut='"${BLOOD:-blood}" check'
 # Pin and reuse exact preceding staging, not its CLI tests or old release.
 assert s.count(cut)==2
 s=s.split(cut,1)[0]
 old='here="$(cd "$(dirname "$0")" && pwd)";p="$here/.."'
 assert s.count(old)==1
 s=s.replace(old,'here='+shlex.quote(str(U))+';p="$here/.."',1)
 s+='printf "Archive wallet fixture workspace: %s\\nArchive fixture provision binary: %s\\n" "$scratch" "$base/archive-test-provision"\n'
 env=dict(os.environ,KEEP_WALLET_FILE_WORKSPACE='1')
 r=subprocess.run(['bash','-s'],input=s,text=True,capture_output=True,env=env,check=True)
 print(r.stdout,end='');print(r.stderr,end='',file=sys.stderr)
 a=[l.split(': ',1)[1]for l in r.stdout.splitlines()if l.startswith('Archive wallet fixture workspace: ')]
 b=[l.split(': ',1)[1]for l in r.stdout.splitlines()if l.startswith('Archive fixture provision binary: ')]
 assert len(a)==len(b)==1
 root=Path(a[0]);assert root.is_dir()and Path(b[0]).is_file()
 dst=root/'archive-index';dst.mkdir()
 for x in sorted((H/'archive-index').glob('*.blood')):shutil.copyfile(x,dst/x.name)
 subprocess.run([sys.executable,str(H/'generate_archive.py'),'--check','--stage',str(dst),'--source-stage',str(root/'wallet-file')],check=True)
 workspace=root/'workspace.blood';s=workspace.read_text()
 match=re.search(r'members:\s*(\[.*?\])',s);assert match
 members=json.loads(match.group(1))
 assert 'archive-index' not in members
 members.append('archive-index');workspace.write_text('Workspace { members: '+json.dumps(members)+', toolchain: "0.0.22" }\n')
 files=sorted(x for x in root.rglob('*')if x.is_file()and '.blood' not in x.relative_to(root).parts and(x.suffix=='.blood'or x.name=='LICENSE'))
 actual=''.join(f'{sha(x)}  {x.relative_to(root)}\n'for x in files)
 assert actual==(H/'ARCHIVE-STAGED-SHA256.txt').read_text()
 print('Exact staged archive index source files',len(files),flush=True)
 print('Archive address index workspace: '+str(root),flush=True)
 print('Archive address index provision: '+b[0],flush=True)
if __name__=='__main__':main()
