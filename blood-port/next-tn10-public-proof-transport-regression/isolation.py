"""Independent fixture alias confinement. No external dial, DNS or host route edits.

Only run under fresh user/network/PID namespace. A globally formatted literal is
needed to exercise the real public-endpoint filter, but is assigned to the inner
loopback interface exclusively. No external interface or route is available.
"""
from pathlib import Path
import fcntl,os,re,socket,struct
ALIAS=b'lo:1'
HOST='11.4.5.6'
PORT=16211
def require(ok,msg):
 if not ok:raise RuntimeError(msg)
def interfaces():
 return [row.split(':',1)[0].strip()for row in Path('/proc/net/dev').read_text().splitlines()[2:]]
def ifreq(iface,addr):
 return struct.pack('16sH2x4s8x',iface,socket.AF_INET,socket.inet_aton(addr))
def alias_values(s):
 addr=socket.inet_ntoa(fcntl.ioctl(s.fileno(),0x8915,ifreq(ALIAS,'0.0.0.0'))[20:24])
 mask=socket.inet_ntoa(fcntl.ioctl(s.fileno(),0x891b,ifreq(ALIAS,'0.0.0.0'))[20:24])
 return addr,mask
def check(outer,host=HOST,*,addressed=True):
 inner=os.readlink('/proc/self/ns/net')
 require(os.getpid()==1 and inner!=outer,'refuse without unique PID and network namespace')
 require(interfaces()==['lo'],'unexpected non-loopback interface')
 ip4=Path('/proc/net/route').read_text()
 require(not ip4.splitlines()[1:],'non-empty IPv4 main route table')
 ip6=Path('/proc/net/ipv6_route').read_text()
 zero='0'*32
 for line in ip6.splitlines():
  row=line.split()
  require(len(row)==10 and row[-1]=='lo','IPv6 route is not loopback')
  # Kernel default reject placeholders are not forwarding routes.
  if row[0]==zero and row[1]=='00':
   require(int(row[8],16)&0x200,'IPv6 default route is not reject')
  else:
   require(row[0]==('0'*31+'1')and row[1]=='80','unexpected non-::1 IPv6 route')
 trie=Path('/proc/net/fib_trie').read_text()
 if addressed:
  with socket.socket(socket.AF_INET,socket.SOCK_DGRAM)as fd:
   require(alias_values(fd)==(host,'255.255.255.255'),'fixture alias changed')
  require(re.search(r'\|-- '+re.escape(host)+r'\n\s+/32 host LOCAL',trie)is not None,'alias not /32 local')
 return {'outer_namespace':outer,'inner_namespace':inner,'interfaces':interfaces(),'ipv4_main':ip4,'ipv6_rows':ip6,'local_route_proof':trie,
         'alias':host if addressed else None,'port':PORT,'no_external_routes':True}
def activate(outer,host=HOST):
 # Restrict accepted test address, never allow an arbitrary supplied target.
 require(host==HOST,'test alias unexpected')
 check(outer,host,addressed=False)
 with socket.socket(socket.AF_INET,socket.SOCK_DGRAM)as fd:
  flags=struct.unpack('16sh',fcntl.ioctl(fd.fileno(),0x8913,struct.pack('16sh',b'lo',0))[:18])[1]
  fcntl.ioctl(fd.fileno(),0x8914,struct.pack('16sh',b'lo',flags|1))
  fcntl.ioctl(fd.fileno(),0x8916,ifreq(ALIAS,host))
  fcntl.ioctl(fd.fileno(),0x891c,ifreq(ALIAS,'255.255.255.255'))
 receipt=check(outer,host)
 with socket.socket(socket.AF_INET,socket.SOCK_STREAM)as fd:
  fd.bind((host,PORT))
  require(fd.getsockname()==(host,PORT),'wrong bind')
 receipt['bind_checked']=True
 return receipt
def environment(home):
 home=Path(home)
 home.mkdir(parents=True,exist_ok=True)
 for x in ['data','config','cache','tmp']:(home/x).mkdir(exist_ok=True)
 return {'PATH':'/usr/bin:/bin','HOME':str(home),'XDG_DATA_HOME':str(home/'data'),'XDG_CONFIG_HOME':str(home/'config'),
         'XDG_CACHE_HOME':str(home/'cache'),'TMPDIR':str(home/'tmp'),'LANG':'C','LC_ALL':'C'}
