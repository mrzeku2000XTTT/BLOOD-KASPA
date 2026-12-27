"""Portable on a Blood 0.0.22 host; only synthetic public templates, local stdio."""
import argparse,hashlib,json,os,pathlib as P,shutil,subprocess as S,tempfile
HERE=P.Path(__file__).resolve().parent
def push(data):
 n=len(data)
 if n<=75:return bytes([n])+data
 if n<=255:return bytes([76,n])+data
 return b'\x4d'+n.to_bytes(2,'little')+data
def count(n):return bytes([0x50+n]) if 1<=n<=16 else bytes([1,n])
def redeem(n,r,width):return count(r)+b''.join(push(bytes([0x10+i])*width) for i in range(n))+count(n)+bytes([0xae if width==32 else 0xa9])
def frame(code,version=0):return version.to_bytes(2,'little')+len(code).to_bytes(4,'little')+code
def payto(data):return frame(bytes([0xaa,32])+hashlib.blake2b(data,digest_size=32).digest()+b'\x87')
def run(src,blood,dir):
 w=dir/'workspace';w.mkdir();t=w/'review';t.mkdir();q=w/'script';q.mkdir()
 for name in ('package','entry','review','tests'):shutil.copyfile(HERE/(name+'.blood'),t/(name+'.blood'))
 pinned={'script':'f5bdfb1aae6b6a16531dcad51b9cbce6c6bbef233722b71347d92e66985a0783','package':'3aa924e2236d5b3a74c51a3a9dd41c174b016b4a1912a88c8eea3ca891f59942'}
 for name,digest in pinned.items():
  path=src/'script-validation'/(name+'.blood')
  if hashlib.sha256(path.read_bytes()).hexdigest()!=digest: raise ValueError(f'unexpected main parser source: {name}')
  shutil.copyfile(path,q/(name+'.blood'))
 (w/'workspace.blood').write_text('Workspace {members:["review","script"],toolchain:"0.0.22"}\n')
 exe=dir/'inspector'; env=dict(os.environ,BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1')
 logs=[]
 for args in [['check'],['lint'],['test','--engine','vm'],['test','--engine','native','--release'],['build','kaspa.template_review.main','--release','-o',str(exe)]]:
  r=S.run([str(blood),'--db',str(dir/'db'),*args],cwd=w,env=env,capture_output=True,text=True,timeout=180)
  if r.returncode:raise RuntimeError(r.stdout+r.stderr)
  logs.append((r.stdout+r.stderr).strip().replace(str(dir),'<scratch>'))
 cases=[]
 def case(label,spk,spend,expected):
  rc=2 if isinstance(expected,str) else 0
  r=S.run([exe,'inspect-public',spk.hex(),spend.hex()],cwd=dir,capture_output=True,text=True,timeout=15); val=json.loads(r.stdout)
  assert r.returncode==rc,(label,r.returncode,val)
  if rc:assert val=={'error':expected},(label,val)
  else:
   n,threshold,width,prefix=expected
   assert val==dict(kind='Schnorr' if width==32 else 'Ecdsa',required=threshold,public_keys=n,prefix_pushes=prefix,redeem_bytes=len(redeem(n,threshold,width)),commitment_matches=True,signatures_checked=False,script_executed=False,current_authority=False),(label,val)
  cases.append(dict(label=label,rc=rc,output=val))
 for n,r,width in [(1,1,32),(4,2,32),(4,2,33),(17,17,32),(20,16,33)]:
  data=redeem(n,r,width);case(f'{r}-of-{n}-{width}',payto(data),b'\x00'+push(data),(n,r,width,1))
 d=redeem(4,2,32);spk=payto(d);witness=push(d)
 case('different committed bytes',payto(d+b'\x51'),witness,'CommitmentMismatch')
 case('trailing Borsh bytes',spk+b'\x00',witness,'MalformedBorsh')
 case('truncated Borsh',spk[:-1],witness,'MalformedBorsh')
 case('big-endian length',spk[:2]+(35).to_bytes(4,'big')+spk[6:],witness,'MalformedBorsh')
 case('nonzero SPK version',b'\x01'+spk[1:],witness,'UnsupportedScriptVersion')
 case('empty final push',spk,b'\x00','NoRedeem')
 case('no pushes',spk,b'','NoRedeem')
 case('truncated push',spk,witness[:-1],'MalformedPush')
 case('prefix opcode',spk,b'\x61'+witness,'NonPushPrefix')
 case('reserved prefix',spk,b'\x50'+witness,'NonPushPrefix')
 case('local prefix cap',spk,b'\x00'*64+witness,'Bounds')
 for label,bad in [('wrong algo',d[:-1]+b'\xa9'),('wrong count',d[:-2]+b'\x53\xae'),('wrong threshold',b'\x55'+d[1:]),('extra tail',d+b'\x51'),('unsupported simple redeem',b'\x51'),('21 keys outside review subset',redeem(21,2,32))]:
  case(label,payto(bad),push(bad),'NotReviewedTemplate')
 return {'blood':'0.0.22','parser_source_sha256':pinned,'scope':'synthetic public scripts, commitment and constructor grammar only; never signs, executes, or authorizes','shell':logs,'native_calls':len(cases),'cases':cases}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--blood',type=P.Path,required=True);p.add_argument('--blood-port',type=P.Path,default=HERE.parent);p.add_argument('--receipt',type=P.Path,required=True);a=p.parse_args()
 with tempfile.TemporaryDirectory() as temp:out=run(a.blood_port.resolve(),a.blood.resolve(),P.Path(temp))
 a.receipt.write_text(json.dumps(out,indent=2)+'\n');print('PASS',out['native_calls'],'process cases')
