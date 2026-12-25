"""Check full source hashes and exact pinned upstream configuration/wire facts."""
from pathlib import Path
import hashlib,json,sys
here=Path(__file__).resolve().parent
pin='e14645cb9ff99d0d01ad10f3ac5833a7791ee2ff'
refs={
'network.rs':('consensus/core/src/network.rs','15b73f66d3c0eb29b0a7eb94839cf9179b159c71a7ad767cffa6b635cb88612e'),
'params.rs':('consensus/core/src/config/params.rs','c05c95f2634a741f168ae863b941a5a652fc86ce374e4657fd88d51cfb016e2b'),
'rpc.proto':('rpc/grpc/core/proto/rpc.proto','0527905aee91dd1f65615e2ab1147794d8f1a73f38f0989fafe23618a75dec06'),
'messages.proto':('rpc/grpc/core/proto/messages.proto','d94b75a4b67e7d087353869b94b79a48b503716a54be3edfc6707d344651a31e'),
'rpc-model.rs':('rpc/core/src/model/message.rs','c4cb97cabbcbe9aae906cdc20c19899f172f7b8601aafc20e82a2edb2d54953f'),
'service.rs':('rpc/service/src/service.rs','0b0a85b1f6dd61bcd916d9b4d0f825e0dc586b51c15fb9eb9f258c9a111ce079'),
'convert-message.rs':('rpc/grpc/core/src/convert/message.rs','557290fffcf46ff9103bdf512855c7291d327acffaaa190d70804a33a6639a19'),
}
def main():
    path=Path(sys.argv[1])
    t={}
    for name,(p,s) in refs.items():
        b=(path/name).read_bytes()
        assert hashlib.sha256(b).hexdigest()==s,name
        t[name]=b.decode()
    def has(file,*keys):
        for key in keys:assert key in t[file],(file,key)
    has('network.rs','Some(10) => 16211','Some(14) => 16811','NetworkType::Testnet => 16210','NetworkType::Testnet => 17210','NetworkType::Testnet => 18210','NetworkType::Testnet => Prefix::Testnet','write!(f, "{}-{}", self.network_type, suffix)')
    for suffix,activation in [(10,'never'),(14,'always')]:
        p=t['params.rs'].split(('pub const TESTNET_PARAMS: Params = Params {' if suffix==10 else 'pub const TESTNET14_PARAMS: Params = Params {'))[1].split('};',1)[0]
        assert f'NetworkType::Testnet, {suffix}' in p and f'pq_activation: ForkActivation::{activation}()' in p
    has('params.rs','ForkActivation::NEVER => BLOCK_VERSION','ForkActivation::ALWAYS => BLOCK_VERSION_PQ','Scheduled PQ activation requires QuHash migration support','assert_eq!(TESTNET14_PARAMS.block_version(), 3)')
    has('messages.proto','uint64 id = 101','GetCurrentNetworkRequestMessage getCurrentNetworkRequest = 1001','GetCurrentNetworkResponseMessage getCurrentNetworkResponse = 1002','GetServerInfoRequestMessage getServerInfoRequest = 1092','GetServerInfoResponseMessage getServerInfoResponse = 1093')
    has('rpc.proto','message GetCurrentNetworkResponseMessage','string currentNetwork = 1','message GetServerInfoResponseMessage','string networkId = 4')
    has('rpc-model.rs','pub network: RpcNetworkType','pub network_id: RpcNetworkId')
    has('service.rs','GetCurrentNetworkResponse::new(*self.config.net)','network_id: self.config.net')
    has('convert-message.rs','current_network: item.network.to_string()','network_id: item.network_id.to_string()')
    r={'pinned_upstream':pin,'sources':{local:{'path':p,'sha256':s} for local,(p,s) in refs.items()},'rpc_responses':'offline synthetic wire fixtures, not live','genesis_sources':'../tn14-profile-lab/reference.json and ../core-workspace/header/parser_tests.blood'}
    dest=here/'source-receipt.json';text=json.dumps(r,indent=2,sort_keys=True)+'\n'
    if dest.exists():assert dest.read_text()==text
    else:dest.write_text(text)
    print('verified seven full-file pinned digests and profile/RPC identity facts')
if __name__=='__main__':main()
