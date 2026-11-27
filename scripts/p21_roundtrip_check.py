import argparse
from p21_common import *
def check(disk,original,reference,key,text):
 assert len(disk)==len(original)==133622104
 assert disk[:4120]==original[:4120]
 body=transform(disk[4120:],disk[:4120]);pool=Pool(data=body)
 assert transform(original[4120:],original[:4120])==reference.data
 assert pool[key]==text
 changed=[];errors=[]
 for i in range(pool.count):
  try:
   if pool[i]!=reference[i]:changed.append(i)
  except Exception as e:errors.append([i,str(e)])
 assert not errors and changed==[key],(changed,errors[:5])
 p,n=reference.location(key);d=diff(reference.data,body);c=diff(original,disk)
 assert d['changed_bytes']>0
 assert all(p+4<=s<e<=p+4+n for s,e in d['runs'])
 assert all(p+4124<=s<e<=p+4124+n for s,e in c['runs'])
 assert len(d['runs'])==len(c['runs'])==1
 return dict(size=len(disk),count=pool.count,changed_keys=changed,decode_errors=errors,header_unchanged=True,body_diff=d,disk_diff=c,body_sha256=sha(body),disk_sha256=sha(disk),original_sha256=sha(original),text=text)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--disk',required=True);p.add_argument('--src',required=True);p.add_argument('--body',default=DEFAULT_BODY);p.add_argument('--expect-key',type=int,required=True);p.add_argument('--expect-text',required=True);a=p.parse_args();emit(check(Path(a.disk).read_bytes(),Path(a.src).read_bytes(),Pool(a.body),a.expect_key,a.expect_text))
