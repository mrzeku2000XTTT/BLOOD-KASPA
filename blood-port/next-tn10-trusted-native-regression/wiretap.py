"""Independent bounded loopback H2/gRPC wire observer. No rewriting or external dial."""
import hashlib,os,select,socket,threading,time,zlib
from pathlib import Path
sha=lambda b:hashlib.sha256(b).hexdigest()
PREFACE=b'PRI * HTTP/2.0\r\n\r\nSM\r\n\r\n'
CAP=8*1024*1024
def require(cond,text):
 if not cond:raise RuntimeError(text)
def varint(b,i):
 n=0
 for k in range(10):
  require(i<len(b),'truncated protobuf varint')
  v=b[i];i+=1;n|=(v&127)<<(7*k)
  if v<128:return n,i
 raise RuntimeError('invalid protobuf varint')
def envelope(b):
 """Independent top-level protobuf tags, no trusting Blood's decoded receipt."""
 row={'field':None,'request_id':0,'response_id':0};i=0
 seen=set()
 while i<len(b):
  tag,i=varint(b,i);field=tag>>3;wire=tag&7
  require(field>0 and field not in seen,'duplicate/zero top-level field');seen.add(field)
  if wire==0:
   value,i=varint(b,i)
   require(field in (101,102),'unknown scalar field')
   row['response_id' if field==101 else 'request_id']=value
  elif wire==2:
   n,i=varint(b,i);require(i+n<=len(b),'truncated message field')
   require(row['field'] is None,'duplicate payload');row['field']=field;row['payload_len']=n;i+=n
  else:raise RuntimeError('unsupported top-level field wire')
 require(row['field'] is not None,'missing envelope payload')
 return row
class Observer:
 def __init__(self,direction,events):
  self.direction=direction;self.events=events;self.tcp=bytearray();self.h2=bytearray();self.data=bytearray()
  self.preface=direction!='out';self.stream_ids=set();self.records=[];self.errors=[]
 def feed(self,b):
  self.tcp.extend(b)
  require(len(self.tcp)<=CAP,'capture bound exceeded')
  # Traffic remains unmodified even if an intentionally malformed gRPC/H2
  # frame is observed. Stop parsing in that case, but keep relaying.
  if self.errors:return
  self.h2.extend(b)
  try:
   if not self.preface:
    if len(self.h2)<24:return
    require(self.h2[:24]==PREFACE,'not an H2 client preface');del self.h2[:24];self.preface=True
   while len(self.h2)>=9:
    n=int.from_bytes(self.h2[:3],'big');typ=self.h2[3];flags=self.h2[4];sid=int.from_bytes(self.h2[5:9],'big')&0x7fffffff
    require(n<=CAP,'declared H2 frame exceeds observer bound')
    if len(self.h2)<9+n:return
    payload=bytes(self.h2[9:9+n]);del self.h2[:9+n]
    if typ!=0:continue
    require(sid!=0,'bad data stream id');self.stream_ids.add(sid)
    if flags&8:
     require(payload and payload[0]<len(payload),'bad H2 padding')
     pad=payload[0];payload=payload[1:len(payload)-pad]
    self.data.extend(payload)
    while len(self.data)>=5:
     n=int.from_bytes(self.data[1:5],'big')
     if len(self.data)<n+5:break
     c=self.data[0];wire=bytes(self.data[5:5+n]);del self.data[:5+n]
     require(c in (0,1),'invalid gRPC compression flag')
     raw=wire
     if c==1:
      require(wire.startswith(bytes.fromhex('1f8b08')),'unsupported compressed gRPC format')
      try:
       dec=zlib.decompressobj(31);raw=dec.decompress(wire,CAP+1)
      except zlib.error as e:raise RuntimeError('invalid gzip record')from e
      require(len(raw)<=CAP and dec.eof and not dec.unconsumed_tail and not dec.unused_data,'gzip record bounds or trailing stream')
     rec={'direction':self.direction,'wire_bytes':len(raw),'wire_sha256':sha(raw),'transport_record_bytes':len(wire),'transport_record_sha256':sha(wire),'compressed_gzip':bool(c),'h2_stream_id':sid,'raw':raw}
     try:rec.update(envelope(raw))
     except RuntimeError as e:rec['envelope_error']=str(e)
     self.records.append(rec);self.events.append(rec)
  except RuntimeError as e:self.errors.append(str(e))
 def report(self):
  return {'direction':self.direction,'tcp_bytes':len(self.tcp),'tcp_sha256':sha(self.tcp),
          'grpc_records':len(self.records),'h2_stream_ids':sorted(self.stream_ids),
          'h2_unparsed_bytes':len(self.h2),'grpc_partial_bytes':len(self.data),
          'partial_declared_bytes':int.from_bytes(self.data[1:5],'big')if len(self.data)>=5 else None,
          'observer_errors':self.errors}
class Relay:
 """One native TCP flow, recorded while forwarded byte-for-byte to localhost."""
 def __init__(self,outer,target_port):
  require(os.getpid()==1 and os.readlink('/proc/self/ns/net')!=outer,'fresh isolated network/PID namespace required')
  require([r.split(':',1)[0].strip()for r in Path('/proc/net/dev').read_text().splitlines()[2:]]==['lo'],'not loopback only')
  require(not Path('/proc/net/route').read_text().splitlines()[1:],'unexpected IPv4 route')
  require(1024<=target_port<=65535,'invalid local target')
  self.target_port=target_port;self.outer=outer;self.events=[];self.out=Observer('out',self.events);self.inc=Observer('in',self.events)
  self.count=0;self.error=None;self.stop=threading.Event()
  self.listener=socket.socket(socket.AF_INET,socket.SOCK_STREAM);self.listener.bind(('127.0.0.1',0));self.listener.listen(1);self.listener.settimeout(0.1)
  self.port=self.listener.getsockname()[1];self.thread=threading.Thread(target=self.relay,daemon=True)
 def __enter__(self):self.thread.start();return self
 def __exit__(self,*args):self.stop.set();self.thread.join(4);self.listener.close();require(not self.thread.is_alive(),'relay thread did not terminate')
 def relay(self):
  a=b=None
  try:
   while not self.stop.is_set():
    try:a,addr=self.listener.accept();break
    except socket.timeout:continue
   if a is None:return
   require(addr[0]=='127.0.0.1','non-loopback fixture source');self.count=1
   b=socket.create_connection(('127.0.0.1',self.target_port),timeout=2)
   for s in (a,b):s.settimeout(2)
   readable=[a,b]
   while readable and not self.stop.is_set():
    rr,_,_=select.select(readable,[],[],.1)
    for s in rr:
     target=b if s is a else a
     data=s.recv(65536)
     if not data:
      readable.remove(s)
      try:target.shutdown(socket.SHUT_WR)
      except OSError:pass
      continue
     obs=self.out if s is a else self.inc
     obs.feed(data)
     try:target.sendall(data)
     except (BrokenPipeError,ConnectionResetError):return
  except (OSError,RuntimeError)as e:
   self.error=f'{type(e).__name__}: {e}'
  finally:
   for s in (a,b):
    if s:s.close()
 def report(self):
  public=[]
  for q in self.events:
   rec={k:v for k,v in q.items()if k!='raw'}
   if q.get('direction')=='out' and q.get('field') in (40,48,56):rec['exact_hex']=q['raw'].hex()
   public.append(rec)
  return {'connections':self.count,'relay_error':self.error,'outbound':self.out.report(),'inbound':self.inc.report(),'records':public}
