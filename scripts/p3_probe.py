from p21_common import *
from collections import Counter
import zlib

pool=Pool(DEFAULT_BODY)
accept=json.loads((HERE/'p21-output/acceptance.json').read_text(encoding='utf-8'))
assert all(accept['acceptance'].values())
source=Path(json.loads((HERE/'p2-output/verification.json').read_text())['files'][0]['source'])
disk=source.read_bytes()
assert sha(disk)==accept['original_sha256']
assert transform(disk[4120:],disk[:4120])==pool.data
intervals=[];empties=[];occurrences=Counter();candidate_keys={}
words={'确定','设置','返回','取消','退出游戏','游戏设置','开始游戏','音量设置','画面设置'}
for key in range(pool.count):
 p,n=pool.location(key);text=pool.get(key)
 intervals.append((p,p+4+max(n,0),key))
 if n<=0:empties.append({'key':key,'offset':p,'length':n})
 if text in words:occurrences[text]+=1;candidate_keys[key]=text
intervals.sort()
end=pool.string_start-pool.base;gaps=[];overlaps=0
for start,stop,key in intervals:
 if start>end:
  gaps.append({'start':end,'end':start,'length':start-end,'zero':not any(pool.data[end:start])})
 elif start<end:overlaps+=1
 end=max(end,stop)
if end<len(pool.data):gaps.append({'start':end,'end':len(pool.data),'length':len(pool.data)-end,'zero':not any(pool.data[end:])})
refs=[];counts=Counter()
for row in mapped(DEFAULT_LANG,pool):
 counts[row['key']]+=1
 if row['key'] in candidate_keys:refs.append(row)
report={'source':str(source),'source_sha256':sha(disk),'size':len(disk),'crc32':f'{zlib.crc32(disk):08x}','count':pool.count,'interval_overlaps':overlaps,'gaps_count':len(gaps),'gap_lengths':dict(Counter(g['length'] for g in gaps)),'free_contiguous_four_bytes':[g for g in gaps if g['length']>=4][:20],'empty_entries':[{**e,'references':counts[e['key']]} for e in empties],'candidates':[{**r,'pool_text_occurrences':occurrences[r['value']],'key_references':counts[r['key']]} for r in refs],'largest_gaps':sorted(gaps,key=lambda g:g['length'],reverse=True)[:10]}
save_json(HERE/'p3-probe.json',report)
emit(report)
