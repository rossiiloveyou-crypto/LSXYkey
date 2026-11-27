import argparse,random,re
from p21_common import *
def inspect(pool,sample=200,full=False):
 keys=range(pool.count) if full else random.Random(2101).sample(range(pool.count),min(sample,pool.count))
 result=dict(count=pool.count,base=pool.base,tested=0,nonempty=0,empty=0,errors=0,cjk=0,samples=[])
 for key in keys:
  result['tested']+=1
  try:text=pool[key]
  except (UnicodeError,ValueError,IndexError,struct.error):result['errors']+=1;continue
  result['nonempty' if text else 'empty']+=1
  if text and re.search('[\u3040-\u30ff\u3400-\u9fff]',text):result['cjk']+=1
  if text and len(result['samples'])<5:result['samples'].append(dict(key=key,text=text))
 return result
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--body',default=DEFAULT_BODY);p.add_argument('--sample',type=int,default=200);p.add_argument('--full',action='store_true');a=p.parse_args();emit(inspect(Pool(a.body),a.sample,a.full))
