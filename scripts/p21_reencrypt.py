import argparse
from p21_common import *
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--src',required=True);p.add_argument('--body',required=True);p.add_argument('--out',required=True);a=p.parse_args();src=Path(a.src).read_bytes();b=Path(a.body).read_bytes();assert len(b)+4120==len(src);result=src[:4120]+transform(b,src[:4120]);save(a.out,result);emit(dict(size=len(result),sha256=sha(result)))
