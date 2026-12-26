"""Consistency check. Run from the repository root: python -I dataset_preparation/scripts/validate.py [scratch]"""
import sys,site; sys.path.append(site.getusersitepackages())
import pandas as pd,yaml,re,os,glob; from urllib.parse import unquote
P='dataset_preparation/'; out=[]; bad=0
def ck(n,ok,d=''):
    global bad; bad+=not ok; out.append(f"{'PASS' if ok else 'FAIL'}  {n}  {d}")
Y=lambda p:yaml.safe_load(open(p,encoding='utf8')); T=Y(P+'defect_suitability/taxonomy.yaml')['subtypes']; ids=[t['id'] for t in T]; M=pd.read_csv(P+'defect_suitability/eligibility_matrix.csv').fillna(''); E=pd.read_csv(P+'EVIDENCE_REGISTER.csv').fillna('')
ck('every subtype has a protocol section',all(t.get('section') for t in T)); ck('taxonomy ids unique',len(set(ids))==len(ids),len(ids))
v=M[['dataset','variable']].drop_duplicates(); ck('matrix is complete',len(M)==len(v)*len(ids) and not M.duplicated(['dataset','variable','defect']).any(),f'{len(v)} variables x {len(ids)}'); ck('matrix defects equal taxonomy',set(M.defect)==set(ids))
ck('statuses valid',set(M.status)=={'eligible','conditional','unverified','excluded'}); ck('every row has a reason',(M.reason!='').all()); ck('every conditional row has a condition',(M[M.status=='conditional'].conditions!='').all(),M[(M.status=='conditional')&(M.conditions=='')][['variable','defect']].values.tolist()[:5])
used=set(' '.join(M.evidence).split()); ck('evidence numbers exist',used<=set(E.id),used-set(E.id)); ck('evidence script and result files exist',all(os.path.exists(P+f.strip()) for r in E.itertuples() for f in (r.source_or_script+';'+r.result_file).split(';') if re.match(r'\s*(scripts|results|masks|research_notes)/',f)))
ck('usable rows point to a window file',all(os.path.exists(P+x) for x in set(M[M.status.isin(['eligible','conditional'])].window_source)))
seg={'eye2sky':'eye','batch':'bat','intel':'int','sensorscope':'ssc'}
for d,k in seg.items():
    s=pd.read_csv(P+f'exclusions_and_splits/{k}_segments.csv'); need=set(M[(M.dataset==d)&M.status.isin(['eligible','conditional'])].variable); ck(f'{d}: windows exist for each usable variable',need<=set(s.channel),need-set(s.channel)); ck(f'{d}: segment length and order',bool((s.n>=100).all() and (s.end>=s.start).all()) if d!='batch' else bool((s.n>=100).all()))
b=pd.read_csv(P+'exclusions_and_splits/bat_segments.csv'); ck('no ethanol run in batch windows',not b.entity.str.contains('binary').any()); ck('FYI702 absent in op001 and op035',not ((b.channel=='FYI702')&b.entity.str.contains('water/operating_point_0(?:01|35)')).any())
x=pd.read_csv(P+'exclusions_and_splits/eye_segments.csv',parse_dates=['start','end']); e=pd.read_csv(P+'exclusions_and_splits/exclusions_eye2sky.csv',parse_dates=['start','end']); hit=0
for r in e[e.blocks_injection==1].itertuples():
    q=x if r.channel=='all' else x[x.channel.isin(r.channel.split(','))]; hit+=int(((q.start<=r.end)&(q.end>=r.start)).sum())
ck('Eye2Sky windows avoid exclusions',hit==0,hit); i=pd.read_csv(P+'exclusions_and_splits/int_segments.csv',parse_dates=['start','end']); ck('Intel windows avoid 2 March',not ((i.start<'2004-03-03')&(i.end>='2004-03-02')).any())
s=pd.read_csv(P+'exclusions_and_splits/ssc_segments.csv',parse_dates=['start','end']); z=s[(s.entity==9)&(s.start<='2007-09-18 21:24')&(s.end>='2007-09-18 20:34')]; ck('SensorScope node 9 frozen run excluded',len(z)==0)
S=pd.read_csv(P+'exclusions_and_splits/splits.csv').fillna(''); g=S[(S.dataset=='batch')]; op=g.unit.str.rsplit('/',n=1).str[0]; ck('batch operating points not shared between splits',g.groupby(op).split.nunique().max()==1); u=S[(S.dataset=='utrecht')&(S.split!='held_out_event')]; ck('Utrecht systems in one split',not u.unit.duplicated().any())
ban=['exclu','eligib','bias of','reads high','2004-03-02','2 march','18 september','drift by','stuck run','frozen','eclipse','interpolation flag','normal_002','defective','split','severity','wref','iqr']
for f in glob.glob(P+'dataset_context/*/llm_input_context_NO_LABELS.yaml'):
    t=open(f,encoding='utf8').read(); t='\n'.join(l for l in t.split('\n') if not l.startswith('#')).lower(); y=Y(f); n=f.replace('\\','/').split('/')[-2]; h=[w for w in ban if w in t]; ck(f'{n}: model context free of audit content',not h,h)
    full=[p for p in glob.glob(os.path.dirname(f)+'/*_context.yaml')]; F=Y(full[0]); d={'eye2sky_oluol':'eye2sky','utrecht_pv':'utrecht','batch_distillation':'batch','intel_lab':'intel'}.get(n,n); m=M[M.dataset==d]; ck(f'{n}: team context matches matrix',sum(len(l) for q in F['eligibility'].values() for l in q.values())==len(m) and all(set(F['eligibility'][a].get(st,[]))==set(h2.defect) for (a,st),h2 in m.groupby(['variable','status']))); ck(f'{n}: audit report present',os.path.exists(os.path.dirname(f)+'/CONTEXT_AND_AUDIT.md'))
miss=[]
for f in glob.glob(P+'*.md')+glob.glob(P+'dataset_context/*/*.md')+glob.glob(P+'exclusions_and_splits/*.md'):
    for l in re.findall(r'\]\(([^)#]+)(?:#[^)]*)?\)',open(f,encoding='utf8').read()):
        if not l.startswith('http') and not os.path.exists(os.path.join(os.path.dirname(f),unquote(l))): miss.append((f,l))
ck('all report links resolve',not miss,miss[:5]); c=M.status.value_counts(); r=open(P+'README.md',encoding='utf8').read(); ck('README counts match matrix',f"{c.eligible} are eligible, {c.conditional} conditional, {c.unverified} unverified and {c.excluded} excluded" in r)
out.append(f'{len(out)-bad} passed, {bad} failed'); open(P+'test_results/validation.txt','w',encoding='utf8').write('\n'.join(map(str,out))); print('\n'.join(out))
