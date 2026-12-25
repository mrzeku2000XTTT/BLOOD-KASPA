// Bounded one-shot official TN10 RPC read only, never a P2P connection.
// No signer/wallet object constructed. No new connections after the first.
const fs=require('node:fs'); const path=require('node:path'); const crypto=require('node:crypto');
const sdk=process.argv[2],out=process.argv[3]; if(!sdk||!out)throw new Error('SDK directory and report path required');
const expected={'kaspa.js':'743a066a35e002f6094577b5e5f2313a9812e929dade0e58fa5002d33f85e452','kaspa_bg.wasm':'a0e2f48d05519b438e4248d8c8728010af6049af0d41290c1d01c674efcd5eff'};
for(const [n,pin] of Object.entries(expected)){if(crypto.createHash('sha256').update(fs.readFileSync(path.join(sdk,n))).digest('hex')!==pin)throw new Error('SDK bytes not pinned v2.3.0')}
const MAX=2*1024*1024;
const original=globalThis.WebSocket;let dialing=0;
const report={scope:'Single official readonly TN10 wRPC session; header requests only, no P2P or proof generation',resolver:'https://jake.kaspa.green',publishedRelease:'v2.3.0',queries:[],messageLimitBytes:MAX,startUTC:new Date().toISOString()};
const serial=x=>JSON.stringify(x,(_,v)=>typeof v==='bigint'?v.toString():v);
function save(){fs.writeFileSync(out,JSON.stringify(report,null,2)+'\n')}
function safeUrl(s){const u=new URL(s);if(u.protocol!=='wss:'||u.username||u.password||!u.pathname.includes('/testnet-10/')||!u.pathname.endsWith('/wrpc/borsh')||!['kaspa.stream','kaspa.red','kaspa.green','kaspa.blue'].some(d=>u.hostname.endsWith('.'+d)))throw Error('Unexpected resolver node URL');return u.toString()}
globalThis.WebSocket=class extends original{
 constructor(url,...args){
  if(++dialing>1)throw Error('Only one RPC connection allowed');
  super(safeUrl(String(url)),...args);
  this.addEventListener('message',e=>{
   const z=e.data;const n=typeof z==='string'?Buffer.byteLength(z):z?.byteLength??z?.size??MAX+1;
   if(n>MAX){report.resourceRefused=true;save();e.stopImmediatePropagation();this.close(1009,'bounded input limit')}
  })
 }
};
function deadline(p,ms,label){return new Promise((res,rej)=>{const t=setTimeout(()=>rej(Error(label+' timed out')),ms);p.then(x=>{clearTimeout(t);res(x)},e=>{clearTimeout(t);rej(e)})})}
async function query(method,args,fn){const obs={method,args,at:new Date().toISOString()};report.queries.push(obs);try{const x=await deadline(fn(),6000,method);const text=serial(x);if(Buffer.byteLength(text)>MAX)throw Error('Oversize decoded JSON');obs.result=JSON.parse(text);obs.ok=true;return x}catch(e){obs.ok=false;obs.error=String(e);return null}finally{save()}}
(async()=>{
 const {Resolver,RpcClient,Encoding,ConnectStrategy}=require(path.join(sdk,'kaspa.js'));let rpc;
 try{
  const resolver=new Resolver({urls:[report.resolver],tls:true});
  const raw=await query('Resolver.getUrl',{networkId:'testnet-10',encoding:'borsh'},()=>resolver.getUrl(Encoding.Borsh,'testnet-10'));
  if(!raw)return;
  report.rpcUrl=safeUrl(raw);
  rpc=new RpcClient({url:report.rpcUrl,networkId:'testnet-10',encoding:Encoding.Borsh});
  await deadline(rpc.connect({strategy:ConnectStrategy.Fallback,blockAsyncConnect:true,timeoutDuration:6000}),6500,'RPC connect');
  const dag=await query('GetBlockDagInfo',{},()=>rpc.getBlockDagInfo());
  const info=await query('GetServerInfo',{},()=>rpc.getServerInfo());
  if(!dag||!info||!['testnet-10','kaspa-testnet-10'].includes(dag.network)||info.serverVersion!=='2.3.0'||!info.isSynced){report.refused='Wrong or unverified network, version, or synchronization';return}
  const g='f896a3034873be1739fc4359236899fd3d65d2bc94f9780df0d0da3eb1cc4370';
  await query('GetBlock',{hash:g,includeTransactions:false},()=>rpc.getBlock({hash:g,includeTransactions:false}));
  await query('GetHeaders',{startHash:g,limit:'2',isAscending:true},()=>rpc.getHeaders({startHash:g,limit:2n,isAscending:true}));
  const r=await query('GetBlocks',{lowHash:g,includeBlocks:false,includeTransactions:false},()=>rpc.getBlocks({lowHash:g,includeBlocks:false,includeTransactions:false}));
  if(r&&Array.isArray(r.blockHashes)&&r.blockHashes[0]===g&&r.blockHashes.length<=512){
   for(const hash of r.blockHashes.slice(1,3)){
    if(!/^[0-9a-f]{64}$/.test(hash))break;
    const candidate=await query('GetBlock',{hash,includeTransactions:false},()=>rpc.getBlock({hash,includeTransactions:false}));
    const h=candidate?.block?.header;
    if(h?.parentsByLevel?.[0]?.length===1&&h.parentsByLevel[0][0]===g&&h.hash===hash){
     await query('GetBlock',{hash,includeTransactions:true},()=>rpc.getBlock({hash,includeTransactions:true}));break;
    }
   }
  }
 }catch(e){report.error=String(e)}finally{if(rpc)try{await deadline(rpc.disconnect(),1000,'disconnect')}catch{}report.connectionAttempts=dialing;report.endUTC=new Date().toISOString();save();process.exit(0)}
})()
