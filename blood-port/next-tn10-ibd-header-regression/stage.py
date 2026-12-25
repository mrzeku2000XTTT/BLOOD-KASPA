"""Stage only immutable parser source closure and independent tests; no networking."""
import argparse,hashlib,shutil
from pathlib import Path
H=Path(__file__).resolve().parent;P=H.parent
FILES={
'peer-header-transport/transport/wire.blood':('header/wire.blood','5cdfdff84c0e4b2c7a7e863ce6206f905cbfcc5a233be2a0520549b13e0aaf2c'),
'peer-header-transport/deps/header-parser/header.blood':('parser/header.blood','da7fccc284e7e8cd74e39448808ec62fed2935608625af9d930805560a5ca6d5'),
'peer-header-transport/deps/header-parser/hash.blood':('parser/hash.blood','9399adeca8f020d7f8c117e494e36a5cb1ad19fc316ddd022a94ff4e04aff059'),
'peer-header-transport/deps/header-parser/parse.blood':('parser/parse.blood','d131aaf467e494075aa28356a3ebc5aaaa7b4f38eaf502a023cce27256a2a424'),
'peer-message-stream/stream/envelope.blood':('envelope/envelope.blood','dcaf7c0e90fcf3a394c07b6272ee5c2fcf97d2930124b47ee176413db139dbc9'),
'peer-message-stream/deps/grpc-record/record.blood':('record/record.blood','862f803c86f71048a75839c0d65976e5e484e8768bcee1c658fdcbfdc66dc32b'),
'peer-sync-messages/locator.blood':('sync/locator.blood','eb2a7925a81dfc301602f0a0291a5ea91cd94c0d9282b863490ac03493485d1f'),
'peer-sync-messages/payload.blood':('sync/payload.blood','54fe9da51390c411bb172aaa8ce2c5f2bffd1a57946ff7024d07bf40e10c612e')}
PACKAGES={'header':('kaspa_peer_header_transport',['kaspa_header_parser']),
'parser':('kaspa_header_parser',[]),'envelope':('kaspa_peer_message_stream',['kaspa_grpc_record']),
'record':('kaspa_grpc_record',[]),'sync':('kaspa_peer_sync_messages',[]),
'capture':('kaspa_tn10_ibd_header_progression',['kaspa_peer_header_transport','kaspa_peer_message_stream','kaspa_peer_sync_messages']),
'regression':('kaspa_ibd_header_regression',['kaspa_tn10_ibd_header_progression','kaspa_peer_header_transport'])}
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def run(ws,pin):
 ws.mkdir();files=dict(FILES)
 files['next-tn10-ibd-header-progression/capture.blood']=('capture/capture.blood',pin)
 for path,(dest,digest)in files.items():
  p=P/path;assert sha(p)==digest,path
  q=ws/dest;q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,q)
 for name,(package,deps)in PACKAGES.items():
  out=ws/name;out.mkdir(exist_ok=True)
  (out/'package.blood').write_text('Package {name:"'+package+'",src:".",caps:[],deps:['+','.join('Dep{name:"'+x+'"}'for x in deps)+']}\n')
 for name in ('fixture.blood','tests.blood'):shutil.copyfile(H/name,ws/'regression'/name)
 (ws/'workspace.blood').write_text('Workspace {members:['+','.join('"'+x+'"'for x in PACKAGES)+'],toolchain:"0.0.22"}\n')
 print('Staged exact capture SHA',pin,'; all capabilities empty')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('workspace',type=Path);p.add_argument('--capture-pin',required=True);a=p.parse_args();run(a.workspace,a.capture_pin)
