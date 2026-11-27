from p21_common import *
import zlib
sys.path.insert(0,str(AUTHOR.parent/'crc'))
from crcpatch import patch_crc
report=json.loads((HERE/'p3-probe.json').read_text(encoding='utf-8'))
orig=Path(report['source']).read_bytes();pool=Pool(DEFAULT_BODY)
assert sha(orig)==report['source_sha256']
key=1727762;text='确测'
body=patch(pool,key,text)
cipher=bytearray(orig[:4120]+transform(body,orig[:4120]))
free=pool.location(0)[0]+4120
assert report['empty_entries'][0]['references']==0
assert patch_crc(cipher,zlib.crc32(orig),free)
newbody=transform(cipher[4120:],cipher[:4120])
newlength=struct.unpack_from('<i',newbody,free-4120)[0]
result={'candidate_key':key,'old_text':pool[key],'new_text':text,'free_key':0,'free_file_offset':free,'old_length':-1,'new_length':newlength,'crc_equal':zlib.crc32(cipher)==zlib.crc32(orig),'length_equal':len(cipher)==len(orig),'deployed':False}
if newlength<0:
 updated=Pool(data=newbody);changed=[]
 for i in range(pool.count):
  if updated[i]!=pool[i]:changed.append(i)
 result['changed_keys']=changed
 result['all_entries_checked']=pool.count
 result['valid']=changed==[key]
 # A negative sentinel other than -1 lacks runtime format evidence. Preserve candidate only as diagnostic, never deploy.
 result['sentinel_exact_preserved']=newlength==-1
else:
 result['valid']=False
 result['reason']='CRC bytes turn unreferenced negative-length entry into a nonnegative string length'
save_json(HERE/'p3-candidate-check.json',result)
emit(result)
