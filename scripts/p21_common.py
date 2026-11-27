"""P2.1 offline pool editing; all outputs confined to this directory."""
from pathlib import Path
import struct, hashlib, json, sys
from Crypto.Cipher import AES
from Crypto.Util.Padding import unpad
HERE=Path(__file__).resolve().parent
AUTHOR=HERE.parent/'_src'/'Azur-Promilia-Chinese-Translation-Script-main'/'CRC工具'/'resource_decode'
sys.path.insert(0,str(AUTHOR))
from vstring_pool import VStringPool as AuthorPool
from parse_language_tables import read_index,read_rows
KEY=bytes.fromhex('c622794f63860f3c6e18132e2f08892aff235ae89110595c1f1e3092c81cf297')
IV=bytes.fromhex('9774562a1898c9f71b4a3a0af29edfeb')
DEFAULT_BODY=HERE/'p2-output/pool-body.bin'
DEFAULT_LANG=HERE/'p2-output/lang-decrypted.mmap'
class Pool(AuthorPool):
 def __init__(self,path=None,data=None):
  if data is None: data=Path(path).read_bytes()
  self.data=data;self.path=path
  self.hash_size=struct.unpack_from('<I',data)[0]
  self.total,self.start,self.offset_start,self.string_start,self.count=struct.unpack_from('<5I',data,self.hash_size)
  self.base=self.start-self.hash_size
  assert self.base==4120 and self.count==1733875
  assert self.hash_size+self.total==len(data)
  assert self.offset_start==self.start+20
  assert self.string_start==self.offset_start+4*self.count
 def location(self,key):
  p,n=super().location(key)
  if p<self.string_start-self.base or p+4>len(self.data) or (n>=0 and p+4+n>len(self.data)): raise ValueError('STRING_BOUNDS')
  return p,n
def sha(data):return hashlib.sha256(data).hexdigest()
def emit(obj): print(json.dumps(obj,ensure_ascii=True,indent=2))
def save(path,data):
 path=Path(path).resolve()
 if not path.is_relative_to(HERE):raise ValueError('OUTPUT_OUTSIDE_MAINTENANCE')
 path.parent.mkdir(parents=True,exist_ok=True)
 with path.open('xb') as f:f.write(data)
def save_json(path,obj):save(path,json.dumps(obj,ensure_ascii=False,indent=2).encode('utf-8'))
def transform(body,header):
 assert len(header)==4120 and struct.unpack_from('<II',header)==(1,4112)
 k=unpad(AES.new(KEY,AES.MODE_CBC,IV).decrypt(header[8:]),16)
 assert len(k)==4096
 period=b''.join(k[k[b]:]+k[:k[b]] for b in range(256))
 off=4120%len(period);mask=period[off:]+period[:off];out=bytearray()
 for pos in range(0,len(body),len(period)):
  part=body[pos:pos+len(period)]
  out.extend((int.from_bytes(part,'little')^int.from_bytes(mask[:len(part)],'little')).to_bytes(len(part),'little'))
 return bytes(out)
def patch(pool,key,text):
 p,n=pool.location(key);b=text.encode('utf-8')
 if n<0 or n!=len(b):raise ValueError('EQUAL_UTF8_LENGTH_REQUIRED')
 if pool.get(key)==text:raise ValueError('NO_CHANGE')
 result=pool.data[:p+4]+b+pool.data[p+4+n:]
 assert len(result)==len(pool.data)
 return result
def diff(a,b):
 assert len(a)==len(b)
 # Chunk equality skips unchanged megabytes; record exact contiguous runs.
 runs=[];count=0
 for start in range(0,len(a),1048576):
  aa=a[start:start+1048576];bb=b[start:start+1048576]
  if aa==bb:continue
  for i,(x,y) in enumerate(zip(aa,bb),start):
   if x!=y:
    count+=1
    if runs and runs[-1][1]==i:runs[-1][1]=i+1
    else:runs.append([i,i+1])
 return {'changed_bytes':count,'runs':runs}
def mapped(lang,pool):
 b=Path(lang).read_bytes()
 if struct.unpack_from('<II',b)==(1,4112):b=b[4120:]
 base,langs,end=read_index(b)
 for language,tables in langs.items():
  for name,off in tables.items():
   for row in read_rows(b,off,pool):yield dict(language=language,table=name,**row)
