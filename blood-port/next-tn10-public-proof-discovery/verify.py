"""Compare canonical IP parsing and reference routability/bucket/config against
compiled original Rust bodies; fixture-only DNS rosters, zero network effects."""
import argparse,hashlib,json,os,re,shutil,subprocess,tempfile,ipaddress,random
from pathlib import Path
H=Path(__file__).resolve().parent
PIN='2607c4629fe3eddad4e957247c6955358fc96e04'
SOURCES={'consensus/core/src/config/params.rs':'dde48b628f602de112eb999285901257347f74f7c3811caa8e8eb016e2ded233','consensus/core/src/network.rs':'3b9673db515465d0839f99c0771bcd2a5adcd0f2da1731f7b5794e3070e18aa4','kaspad/src/daemon.rs':'aa416939f3bef9f387cae12ed773b70e94ef3e3dc654eda0c0e4deef800c2eb5','components/connectionmanager/src/lib.rs':'94d2a2eba3ec1b42e9b6884971b5b5c11125bd75a2df7c678282820b9678db1b','components/addressmanager/src/lib.rs':'fa0490cf7804d26b6cfaaebf7823be82fe2e0024975b0ff0600da7063ddce98e','utils/src/networking.rs':'4ac9c479aab1d82f99355ed98eea4af1dee63d2d950d21ceef3a2fda36e914ac','protocol/p2p/src/core/connection_handler.rs':'064bbb6935705028b9f306955096388e0d120416ed47e1a402d0c3b5a8ec2f82'}
def run(up,w):
 for p,pin in SOURCES.items():assert hashlib.sha256((up/p).read_bytes()).hexdigest()==pin,p
 util=(up/'utils/src/networking.rs').read_text()
 p=util.index('    pub fn is_publicly_routable');route=util[p:util.index('\n    pub fn prefix_bucket',p)]
 p=util.index('impl From<&IpAddress> for PrefixBucket');bucket=util[p:util.index('\nimpl From<&NetAddress>',p)]
 src=(up/'consensus/core/src/network.rs').read_text();p=src.index('    pub fn default_p2p_port');port=src[p:src.index('\n    pub fn iter()',p)]
 p=(up/'consensus/core/src/config/params.rs').read_text().split('pub const TESTNET_PARAMS:',1)[1];names=re.findall('"([a-z0-9.-]+)"',p[:p.index('    net:')]);assert len(names)==3
 daemon=(up/'kaspad/src/daemon.rs').read_text();p=daemon.index('    let outbound_target = if connect_peers.is_empty()');config=daemon[p:daemon.index('\n\n',p)]
 assert '(seeder, self.default_port).to_socket_addrs()' in (up/'components/connectionmanager/src/lib.rs').read_text()
 assert 'format!("http://{}", peer_address)' in (up/'protocol/p2p/src/core/connection_handler.rs').read_text()
 # Minimal CIDR shim only supplies IpNet::contains with standard library
 # numeric prefix comparison. Exact source method ranges and logic compiled.
 preload='''#![allow(dead_code)]
use std::{str::FromStr, net::IpAddr,io::{self,BufRead}};
struct PrefixBucket(u64);struct IpAddress(IpAddr);
struct IpNet(IpAddr,u32);
impl FromStr for IpNet{type Err=();fn from_str(s:&str)->Result<Self,()>{let (a,b)=s.split_once('/').ok_or(())?;Ok(Self(a.parse().map_err(|_|())?,b.parse().map_err(|_|())?))}}
impl IpNet{fn contains(&self,x:&IpAddr)->bool {match (&self.0,x){
 (IpAddr::V4(a),IpAddr::V4(b)) => (u32::from(*a)>>(32-self.1))==(u32::from(*b)>>(32-self.1)),
 (IpAddr::V6(a),IpAddr::V6(b)) => (u128::from(*a)>>(128-self.1))==(u128::from(*b)>>(128-self.1)),_=>false}}}
impl IpAddress{fn is_loopback(&self)->bool{self.0.is_loopback()}fn is_unspecified(&self)->bool{self.0.is_unspecified()}
'''
 code=preload+route+'}\n'+bucket+'''
enum NetworkType{Mainnet,Testnet,Simnet,Devnet}struct NetworkId{network_type:NetworkType,suffix:Option<u32>}
impl NetworkId{'''+port+'''}
struct Args{outbound_target:u64,inbound_limit:u64,disable_dns_seeding:bool}
struct Config{dns_seeders:&'static [&'static str]}
fn config_gate(manual:bool,no_dns:bool,outbound:u64,inbound:u64)->(u64,u64,bool){
 let args=Args{outbound_target:outbound,inbound_limit:inbound,disable_dns_seeding:no_dns};
 let config=Config{dns_seeders:&["dummy"]};let connect_peers=if manual{vec![1]}else{vec![]};
 '''+config+'''(outbound_target,inbound_limit,!dns_seeders.is_empty())}
fn main(){for line in io::stdin().lock().lines(){let line=line.unwrap();
 if line=="port"{println!("{}",NetworkId{network_type:NetworkType::Testnet,suffix:Some(10)}.default_p2p_port())}
 else if line.starts_with("config "){let t:Vec<&str>=line.split_whitespace().collect();let (o,i,s)=config_gate(t[1]=="1",t[2]=="1",t[3].parse().unwrap(),t[4].parse().unwrap());println!("{o} {i} {s}")}
 else {let a=IpAddress(line.parse().unwrap());println!("{} {}",a.is_publicly_routable(),PrefixBucket::from(&a).0)}}}'''
 (w/'oracle.rs').write_text(code);rustc=os.environ.get('RUSTC','rustc');subprocess.run([rustc,'--edition=2021',w/'oracle.rs','-o',w/'oracle'],check=True)
 ips='0.0.0.0 0.1.2.3 1.2.3.4 10.0.0.1 100.63.255.255 100.64.0.0 100.127.255.255 100.128.0.0 127.0.0.1 169.254.169.254 172.15.0.1 172.16.0.0 172.31.255.255 172.32.0.0 192.0.0.1 192.0.2.1 192.88.99.1 192.168.1.1 198.17.255.255 198.18.0.0 198.19.255.255 198.20.0.0 198.51.100.1 203.0.113.1 223.255.255.255 224.0.0.1 239.255.255.255 240.0.0.1 255.255.255.255 :: ::1 ::2 ::ffff:8.8.8.8 ::8.8.8.8 ::ffff:0:8.8.8.8 2001:db8::1 2002::1 fc00::1 fd12::1 2001::1 2001:10:: 2001:1f::ffff 2001:20::1 fe80::1 fe80:1::1 64:ff9b::1 2001:470::1 2600::1234 ff02::1'.split()
 rng=random.Random(10);ips += [str(ipaddress.ip_address(rng.getrandbits(32)))for _ in range(24)]+[str(ipaddress.ip_address(rng.getrandbits(128)))for _ in range(24)]
 configs=[(m,d,o,i)for m in range(2)for d in range(2)for o,i in [(0,0),(8,32),(1,1),(17,4)]]
 args=ips+['config '+' '.join(map(str,t)) for t in configs]+['port'];res=subprocess.check_output([w/'oracle'],input='\n'.join(args)+'\n',text=True).splitlines();assert len(res)==len(args)
 d=w/'app';d.mkdir();shutil.copyfile(H/'package.blood',d/'package.blood');shutil.copyfile(H/'discovery.blood',d/'discovery.blood');(w/'workspace.blood').write_text('Workspace{members:["app"]}\n')
 lines=['namespace kaspa.tn10_discovery']
 for i,(ip,q) in enumerate(zip(ips,res[:len(ips)],strict=True)):
  a=list(ipaddress.ip_address(ip).packed);route,b=q.split();lines.append(f'test "reference routability and bucket {i}" {{assert reference_public_route({a})=={route};assert prefix_bucket({a})==.Some({b})}}')
 for i,((m,n,o,b),q) in enumerate(zip(configs,res[len(ips):-1],strict=True)):
  x,y,z=q.split();lines.append(f'test "reference daemon connect-peer configuration {i}" {{let a=reference_config({str(bool(m)).lower()},{str(bool(n)).lower()},{o},{b});assert a.automatic_outbound=={x}&&a.inbound_limit=={y}&&a.seeders_enabled=={z}}}')
 lines.append(f'test "actual pinned TN10 seed list and port" {{assert seed_names()=={json.dumps(names)};assert tn10_port()=={res[-1]}}}')
 # Additional deliberately stricter public egress policy is not upstream parity.
 valid=['1.1.1.1','8.8.8.8','223.255.255.254','100.63.255.255','100.128.0.1']
 invalid=['08.8.8.8','8.08.8.8','8.8.8','8.8.8.8.8','8.8.8.256','8.8.8.-1','+8.8.8.8',' 8.8.8.8','8.8.8.8 ','0x08080808','134744072','0.0.0.1','127.0.0.1','169.254.169.254','192.168.0.1','100.64.0.1','192.0.0.1','192.88.99.1','198.18.0.0','224.1.2.3','240.0.0.1','255.255.255.255','8.8.8.8:16211','::ffff:8.8.8.8','dnsseeder-kaspa-testnet.x-con.at','seeder1-tn.kaspad.net']
 for i,a in enumerate(valid+invalid):
  want=('==.Some('+str(list(ipaddress.ip_address(a).packed))+')') if a in valid else '.is_none()'
  lines.append(f'test "strict literal egress policy {i}" {{assert parse_public_ipv4({json.dumps(a)}){want}}}')
 lines+=['priv fn sample()->DnsAnswer {DnsAnswer{seed:"seeder1-tn.kaspad.net",observed_ms:1000,ttl_secs:10,addresses:[[8,8,8,8],[8,8,8,8],[8,8,4,4],[1,1,1,1],[10,0,0,1],[127,0,0,1],[224,0,0,1],Vec.filled(16,0u8)]}}',
  'test "dedup and distinct prefix selection only" {let .Ok(r)=review_candidates("kaspa-testnet-10",[sample()],2000) else{assert false;return};let a=candidates(r);assert a.len()==2&&a[0].ip==[8u8,8,8,8]&&a[1].ip==[1u8,1,1,1]&&duplicates(r)==1&&bucket_repeats(r)==1&&rejected(r)==4;let .Some(s)=select(r,"8.8.8.8",2001) else{assert false;return};assert s.port==16211&&!s.transmission_allowed&&s.seed=="seeder1-tn.kaspad.net";assert select(r,"8.8.4.4",2000).is_none();assert select(r,"8.8.8.8",11000).is_none();assert select(r,"8.8.8.8",1999).is_none()}',
  'test "DNS plan profile or seed refusal" {assert review_candidates("kaspa-testnet-14",[sample()],2000) is .Err(.Network);let a=sample();a.seed="example.invalid";assert review_candidates("kaspa-testnet-10",[a],2000) is .Err(.UnknownSeed);assert review_candidates("kaspa-testnet-10",[sample(),sample()],2000) is .Err(.DuplicateSeed)}',
  'test "DNS plan timing and input caps" {assert review_candidates("kaspa-testnet-10",[sample()],999) is .Err(.Clock);assert review_candidates("kaspa-testnet-10",[sample()],11000) is .Err(.Clock);let a=sample();a.addresses=Vec.filled(65,Vec.filled(4,8u8));assert review_candidates("kaspa-testnet-10",[a],2000) is .Err(.Bounds);let b=sample();b.ttl_secs=3601;assert review_candidates("kaspa-testnet-10",[b],2000) is .Err(.Clock)}']
 (d/'generated.blood').write_text('\n'.join(lines)+'\n')
 env=dict(os.environ,BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1',BLOOD_PKG_CACHE=str(w/'cache'))
 b=os.environ.get('BLOOD','blood')
 for a in [['check','app'],['lint','app'],['test','app','--engine','vm'],['test','app','--engine','native','--release']]:
  subprocess.run([b,*a],cwd=w,env=env,check=True)
 print(json.dumps(dict(source=PIN,sourceSha256=SOURCES,referenceIpCases=len(ips),referenceDaemonConfigCases=len(configs),seedPortCases=1,strictLiteralCases=len(valid)+len(invalid),rosterCases=3,testsPerEngine=len(ips)+len(configs)+1+len(valid)+len(invalid)+3,networkCalls=False)))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('upstream',type=Path);a=p.parse_args()
 with tempfile.TemporaryDirectory(prefix='tn10-discovery-') as t:run(a.upstream,Path(t))
