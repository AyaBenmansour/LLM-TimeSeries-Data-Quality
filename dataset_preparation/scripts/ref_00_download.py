"""Download open official reference station data (no account). usage: outdir. Sources: DWD CDC, MeteoSwiss OGD."""
import sys,os,re,urllib.request as u,concurrent.futures as cf
O=sys.argv[1]; B='https://opendata.dwd.de/climate_environment/CDC/observations_germany/climate/10_minutes/'
def get(url,p):
    if not os.path.exists(p) or os.path.getsize(p)<1000:
        open(p,'wb').write(u.urlopen(u.Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=50).read())
    return p,os.path.getsize(p)
for n,k in (('tu','air_temperature'),('sd','solar')):
    p=f'{O}/dwd/{n}_st.txt'; get(f'{B}{k}/historical/zehn_min_{n}_Beschreibung_Stationen.txt',p)
    tx=open(p,encoding='latin1').read()
    L=[l for l in tx.splitlines() if (m:=re.match(r'\s*(\d+)\s+(\d{8})\s+(\d{8})\s+(-?\d+)\s+([\d.]+)\s+([\d.]+)',l)) and abs(float(m[5])-53.153)<.55 and abs(float(m[6])-8.162)<.9 and int(m[3])>20230401 and int(m[2])<20220401]
    print(k,*L,sep='\n')
print(get('https://data.geo.admin.ch/ch.meteoschweiz.ogd-smn/gsb/ogd-smn_gsb_t_historical_2000-2009.csv',f'{O}/ms/gsb_2000s.csv'))
