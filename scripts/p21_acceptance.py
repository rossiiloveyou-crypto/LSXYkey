from p21_common import *
from p21_pool_read import inspect
from p21_roundtrip_check import check
import re,itertools
import argparse
parser=argparse.ArgumentParser();parser.add_argument('--out-dir',type=Path,default=HERE/'p21-output');args=parser.parse_args()
out=args.out_dir.resolve();assert out.is_relative_to(HERE);out.mkdir(exist_ok=True)
pool=Pool(DEFAULT_BODY);sample=inspect(pool);full=inspect(pool,full=True)
assert sample['nonempty']>=190 and sample['cjk']>0 and full['errors']==0
rows=list(mapped(DEFAULT_LANG,pool));assert len(rows)>=20 and all(r['value'] for r in rows[:20])
save_json(out/'read.json',dict(sample=sample,full=full));save_json(out/'language-sample.json',rows[:20])
# Use a known Chinese phrase, not merely shared Han characters.
candidates=[r for r in rows if r['value']=='确定']
assert candidates,'NO_CONFIRMED_CHINESE_CANDIDATE'
selected=None
for row in candidates:
 for replacement in ['测试','验证','改写','样例']:
  body=patch(pool,row['key'],replacement)
  if len(diff(pool.data,body)['runs'])==1:selected=(row,replacement,body);break
 if selected:break
assert selected,'NO_SINGLE_RUN_CANDIDATE'
row,text,body=selected
src_record=next(x for x in json.loads((HERE/'p2-output/verification.json').read_text())['files'] if x['name']=='pool')
source=Path(src_record['source']);original=source.read_bytes();assert sha(original)==src_record['sha256']
assert sha(pool.data)=='7cf254a614921f68637ea7b3dccda64f7439f0ab206cbf2bd8260c210b835c3c'
assert sha(Path(DEFAULT_LANG).read_bytes())=='5e24283e1bd1cbaa3d3644d3a036c8a2f2ae8b16694e5a5c6a1704e25766480f'
disk=original[:4120]+transform(body,original[:4120]);result=check(disk,original,pool,row['key'],text)
assert Pool(data=transform(disk[4120:],disk[:4120]))[row['key']]==text
# Negative cases must fail before producing output.
negative=[]
for k,t in [(-1,text),(pool.count,text),(row['key'],'x'),(row['key'],row['value'])]:
 try:patch(pool,k,t)
 except (ValueError,IndexError):negative.append(True)
 else:negative.append(False)
assert all(negative)
assert source.read_bytes()==original and Path(DEFAULT_BODY).read_bytes()==pool.data
save(out/'pool-body-patched.bin',body);save(out/'pool-patched.r',disk)
result.update(selected=row,new_text=text,sample=sample,full=full,language_rows=len(rows),negative_tests=negative,source_unchanged=True,acceptance={k:True for k in ['A-01','A-02','A-03','A-04','A-05','A-06']})
save_json(out/'acceptance.json',result)
manifest=[]
for f in sorted(out.iterdir()):
 if f.is_file():manifest.append(dict(path=str(f.relative_to(HERE)),bytes=f.stat().st_size,sha256=sha(f.read_bytes())))
save_json(out/'manifest.json',manifest);emit(result)
