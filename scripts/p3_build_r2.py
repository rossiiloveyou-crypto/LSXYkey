from p21_common import *
from collections import Counter
import zlib,re
sys.path.insert(0,str(AUTHOR.parent/'crc'))
from crcpatch import patch_crc
accept=json.loads((HERE/'p21-output/acceptance.json').read_text(encoding='utf-8'))
source=Path(json.loads((HERE/'p2-output/verification.json').read_text())['files'][0]['source'])
orig=source.read_bytes();assert sha(orig)==accept['original_sha256']
pool=Pool(DEFAULT_BODY);assert transform(orig[4120:],orig[:4120])==pool.data
refs=Counter(r['key'] for r in mapped(DEFAULT_LANG,pool))
key=1727762;newtext='确测';body=patch(pool,key,newtext)
base=orig[:4120]+transform(body,orig[:4120]);crc=zlib.crc32(orig);current=zlib.crc32(base)
free_count=0;attempts=0;selected=None
for i in range(pool.count):
 p,n=pool.location(i)
 if refs[i] or n<4:continue
 free_count+=1
 if selected or n<8 or i==key:continue
 text=pool[i]
 if not re.fullmatch(r'[\u3400-\u9fff\u3040-\u30ffA-Za-z ,.!?，。！？、：；（）「」『』\s-]+',text):continue
 if not any('\u3400'<=c<='\u9fff' or '\u3040'<=c<='\u30ff' for c in text):continue
 attempts+=1;pos=p+4+4120
 # The CRC solver uses only the saved four bytes and tail length.
 candidate=bytearray(base);assert patch_crc(candidate,crc,pos,current_crc=current)
 delta=bytes(candidate[pos+j]^base[pos+j] for j in range(4))
 changed=bytes(body[p+4+j]^delta[j] for j in range(4))+body[p+8:p+4+n]
 try:decoded=changed.decode('utf-8')
 except UnicodeDecodeError:continue
 if not decoded.isprintable():continue
 selected={'key':i,'body_offset':p+4,'file_offset':pos,'length':n,'references':refs[i],'old_text':text,'new_text':decoded};patched=bytes(candidate)
assert selected,'NO_VALID_UTF8_COMPENSATION_CANDIDATE'
newbody=transform(patched[4120:],patched[:4120]);newpool=Pool(data=newbody);changed_keys=[]
for i in range(pool.count):
 assert pool.location(i)==newpool.location(i)
 if pool[i]!=newpool[i]:changed_keys.append(i)
assert sorted(changed_keys)==sorted([key,selected['key']])
assert newpool[key]==newtext and zlib.crc32(patched)==crc and len(patched)==len(orig)
assert newbody[:pool.string_start-pool.base]==pool.data[:pool.string_start-pool.base]
assert source.read_bytes()==orig
out=HERE/'p3-r2';out.mkdir(exist_ok=False)
save(out/'pool-patched.r',patched)
report={'source':str(source),'original_sha256':sha(orig),'patched_sha256':sha(patched),'size':len(patched),'crc32':f'{crc:08x}','target':{'table':'ui_decorate','id':8589934848,'key':key,'old_text':pool[key],'new_text':newtext},'compensation':selected,'language_rows':sum(refs.values()),'referenced_keys':len(refs),'unreferenced_ge4':free_count,'attempts':attempts,'changed_keys':changed_keys,'checked_entries':pool.count,'header_unchanged':patched[:4120]==orig[:4120],'index_unchanged':True,'all_locations_unchanged':True,'valid_utf8':True,'byte_diff':diff(orig,patched),'deployed':False,'limitations':['Zero language-table references does not establish zero references from other runtime consumers.','Visible UI location inferred from table name; human confirmation pending.']}
save_json(out/'validation.json',report);emit(report)
