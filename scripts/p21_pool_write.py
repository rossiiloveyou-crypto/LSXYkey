import argparse
from p21_common import *
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--body',default=DEFAULT_BODY);p.add_argument('--key',type=int,required=True);p.add_argument('--text',required=True);p.add_argument('--out',required=True);a=p.parse_args();pool=Pool(a.body);b=patch(pool,a.key,a.text);d=diff(pool.data,b);save(a.out,b);emit(dict(key=a.key,before=pool[a.key],after=a.text,sha256=sha(b),diff=d))
