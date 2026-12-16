import concurrent.futures as cf
import requests
from branches import test

def query(p):
 url='https://api.github.com/search/repositories?q=msm8996+leeco+kernel+fork%3Atrue&per_page=100'+p
 res=requests.get(url,timeout=15)
 if not res.ok:return []
 return [(r['full_name'],r['default_branch'],r['default_branch'],'') for r in res.json()['items']]
with cf.ThreadPoolExecutor(12) as ex:
 rows=sum(ex.map(query,['','&page=2','&page=3']),[])
 known={l.split('\t')[0] for l in open('panels.tsv')}
 for row in ex.map(test,sorted(set(r for r in rows if r[0] not in known))):print(*row,sep='\t',flush=True)
