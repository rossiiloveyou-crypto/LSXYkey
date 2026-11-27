import argparse,itertools
from p21_common import *
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--lang',default=DEFAULT_LANG);p.add_argument('--pool',default=DEFAULT_BODY);p.add_argument('--take',type=int,default=20);a=p.parse_args();emit(list(itertools.islice(mapped(a.lang,Pool(a.pool)),a.take)))
