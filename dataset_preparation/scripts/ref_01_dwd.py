import sys,re,os,urllib.request as u,concurrent.futures as cf
O=sys.argv[1]+'/dwd/'; B='https://opendata.dwd.de/climate_environment/CDC/observations_germany/climate/10_minutes/'
g=lambda x:u.urlopen(u.Request(x,headers={'User-Agent':'Mozilla/5.0'}),timeout=50).read()
def one(a):
    k,L,st,fn=a; p=O+fn
    if not os.path.exists(p): open(p,'wb').write(g(B+k+'/historical/'+fn))
    return fn,os.path.getsize(p)
jobs=[]
for k in ('air_temperature','solar'):
    l=set(re.findall(r'href="(10minutenwerte_[^"]+zip)"',g(B+k+'/historical/').decode('latin1')))
    for st in ('01503','00044','00691'):
        for f in l:
            m=re.search(r'_(\d{5})_(\d{8})_(\d{8})_hist',f)
            if m and m[1]==st and m[2]<='20230401' and m[3]>='20220401': jobs.append((k,l,st,f))
with cf.ThreadPoolExecutor(6) as e: print(*e.map(one,jobs),sep='\n')
