"""Build a local, offline plot review for every accepted pilot case."""
import argparse
import json
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT=Path(__file__).resolve().parents[2]
DEFAULT=ROOT/'defect_injection/results/phase1_pilot_verified'

def pairs(t,v):
    return [[round(float(x),4),round(float(y),8) if np.isfinite(y) else None] for x,y in zip(t,v)]

def extract(folder):
    gt=folder/'ground_truth'
    clean=pd.read_parquet(gt/'clean.parquet')
    bad=pd.read_parquet(gt/'corrupted.parquet')
    masks=pd.read_parquet(gt/'masks.parquet')
    cases=pd.read_csv(folder/'cases.csv')
    accepted=cases[cases.outcome=='success'].set_index('case_id')
    groups={c:{k:g for k,g in t[t.sensor_id=='target'].groupby('case_id')} for c,t in [('clean',clean),('bad',bad),('masks',masks)]}
    units={'T703':'°C','T':'°C','temperature':'°C','DHI':'W/m²','GHI':'W/m²','DNI':'W/m²','P_AC':'W'}
    for line in (gt/'episodes.jsonl').open(encoding='utf8'):
        ep=json.loads(line); cid=ep['case_id']; info=accepted.loc[cid]
        a,b,m=[groups[k][cid] for k in ('clean','bad','masks')]
        a=a.sort_values('timestamp'); b=b.sort_values('timestamp')
        origin=a.timestamp.min()
        def time(t):return (pd.to_datetime(t)-origin).dt.total_seconds().to_numpy()/60
        detail=ep['channel_details']['target']; support=detail['scheduled_support']
        lo=(pd.Timestamp(support['onset'])-origin).total_seconds()/60
        hi=(pd.Timestamp(support['end'])-origin).total_seconds()/60
        kind=m.kind.iloc[0]; marks=[]
        if kind=='value':
            q=a[['record_id','timestamp','value']].merge(b[['record_id','value']],on='record_id',suffixes=('_clean','_bad'))
            err=pairs(time(q.timestamp),q.value_bad-q.value_clean); label='Injected error ('+units.get(info.channel,'value units')+')'
        elif kind=='missing':
            err=pairs(time(m.true_timestamp),np.ones(len(m)));label='Injected missingness (1 = removed)'
            marks=pairs(time(m.true_timestamp),m.clean_value)
        elif info.defect=='time_duplicate':
            err=pairs(time(m.true_timestamp),np.ones(len(m)));label='Duplicate copies (1 = added)'
            marks=pairs(time(m.true_timestamp),m.clean_value)
        else:
            err=pairs(time(m.true_timestamp),(m.recorded_timestamp-m.true_timestamp).dt.total_seconds());label='Timestamp displacement (seconds)'
        vals=np.array([y for x,y in err if y is not None and lo<=x<=hi])
        d=detail['achieved']
        yield dict(id=cid,dataset=info.dataset,channel=info.channel,unit=str(info.unit),defect=info.defect,
                   severity=float(info.severity),replicate=int(info.replicate),units=units.get(info.channel,'value'),
                   before=pairs(time(a.timestamp),a.value),after=pairs(time(b.timestamp),b.value),error=err,marks=marks,
                   support=[lo,hi],error_label=label,kind=kind,peak=round(float(np.max(np.abs(vals))),6) if vals.size else None,
                   rms=round(float(np.sqrt(np.mean(vals**2))),6) if vals.size else None,
                   achieved={k:round(float(d[k]),6) for k in ('achieved_ratio','target_ratio','clean_residual_std','corrupt_residual_std') if k in d})

HTML=r"""<!doctype html><html lang="en"><meta charset="utf-8"><title>Phase 1 injection review</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f5f6f8;color:#192b38;font:15px system-ui,sans-serif}main{max-width:1250px;margin:auto;padding:24px}
h1{font-size:25px;margin:0 0 6px}p{margin:5px 0 16px;color:#53636c}.filters,.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}.filters label{font-size:12px;font-weight:650;color:#53636c;display:block}select{width:100%;padding:9px;border:1px solid #cdd5da;border-radius:6px;background:white;color:#192b38;font:inherit}.card{background:white;border:1px solid #dbe2e6;border-radius:9px;padding:14px;margin-top:12px}.card h2{font-size:15px;margin:0 0 6px}canvas{width:100%;height:270px;display:block}.legend{display:flex;gap:16px;flex-wrap:wrap;font-size:13px}.legend span:before{content:"";display:inline-block;width:19px;height:3px;vertical-align:middle;margin-right:6px;background:var(--color)}#metrics{font-size:13px;color:#344d5d;margin-top:12px}button{border:1px solid #cdd5da;background:white;border-radius:6px;padding:8px 16px;cursor:pointer;color:#192b38}button:disabled{opacity:.4;cursor:default}.row{display:flex;gap:8px;align-items:center;margin-top:10px}@media(max-width:760px){main{padding:12px}.filters{grid-template-columns:1fr 1fr}.grid{display:block}}
</style><main><h1>Phase 1 — injection review</h1><p>All accepted training-only pilot cases. Private diagnostic view: not suitable as blind LLM input.</p>
<div class="filters"><label>Dataset / channel<select id="source"></select></label><label>Defect<select id="defect"></select></label><label>Severity<select id="severity"></select></label></div>
<div class="row"><button id="prev">Previous</button><select id="case" aria-label="Case"></select><button id="next">Next</button></div>
<div id="metrics"></div>
<div class="card"><h2>Full observation block</h2><div class="legend"><span style="--color:#586d81">Untouched</span><span style="--color:#c34330">Injected</span><span style="--color:#e7c0b5">Scheduled interval</span></div><canvas id="full"></canvas></div>
<div class="grid" style="grid-template-columns:1fr 1fr"><div class="card"><h2>Affected interval — magnified</h2><canvas id="detail"></canvas></div><div class="card"><h2>Injected change — isolated</h2><canvas id="error"></canvas></div></div></main>
<script id="dataset" type="application/json">__DATA__</script><script>
const data=JSON.parse(document.getElementById('dataset').textContent);
const el=id=>document.getElementById(id), source=el('source'), defect=el('defect'), severity=el('severity'), cases=el('case');
const uniq=a=>[...new Set(a)];const src=x=>x.dataset+' / '+x.channel;
function options(node,values,preferred){node.replaceChildren(...values.map(v=>new Option(v,v)));if(values.includes(preferred))node.value=preferred}
options(source,uniq(data.map(src)).sort(),'batch / T703');
function selectSource(){const d=data.filter(x=>src(x)===source.value);options(defect,uniq(d.map(x=>x.defect)).sort(),defect.value||'drift');selectDefect()}
function selectDefect(){const d=data.filter(x=>src(x)===source.value&&x.defect===defect.value);options(severity,uniq(d.map(x=>String(x.severity))).sort(),severity.value||'0.5');selectSeverity()}
function selectSeverity(){const d=data.filter(x=>src(x)===source.value&&x.defect===defect.value&&String(x.severity)===severity.value);options(cases,d.map(x=>x.id),cases.value);render()}
function draw(canvas,series,xrange,shade,ylab,marks=[],scatter=false){
 const w=canvas.clientWidth,h=canvas.clientHeight,ratio=devicePixelRatio||1;canvas.width=w*ratio;canvas.height=h*ratio;const c=canvas.getContext('2d');c.scale(ratio,ratio);
 const p={l:67,r:15,t:19,b:39}, pw=w-p.l-p.r, ph=h-p.t-p.b;
 const visible=series.flatMap(s=>s.points.filter(q=>q[0]>=xrange[0]&&q[0]<=xrange[1]&&q[1]!==null).map(q=>q[1]));
 if(!visible.length){c.fillText('No available observations in this interval',15,30);return;}
 let ymin=Math.min(...visible),ymax=Math.max(...visible);let pad=(ymax-ymin)*.075||Math.abs(ymax)*.01||1;ymin-=pad;ymax+=pad;
 const X=x=>p.l+(x-xrange[0])/(xrange[1]-xrange[0]||1)*pw,Y=y=>p.t+ph-(y-ymin)/(ymax-ymin)*ph;
 c.font='11px system-ui';c.strokeStyle='#e2e7ea';c.fillStyle='#52636e';c.textAlign='right';
 const num=x=>Math.abs(x)>999?x.toFixed(0):Number(x.toPrecision(4)).toString();
 for(let i=0;i<=4;i++){const y=ymin+(ymax-ymin)*i/4;c.beginPath();c.moveTo(p.l,Y(y));c.lineTo(w-p.r,Y(y));c.stroke();c.fillText(num(y),p.l-6,Y(y)+4)}
 c.textAlign='center';for(let i=0;i<=5;i++){const x=xrange[0]+(xrange[1]-xrange[0])*i/5;c.fillText(num(x),X(x),h-21);c.beginPath();c.moveTo(X(x),p.t);c.lineTo(X(x),p.t+ph);c.stroke()}
 c.fillText('Elapsed minutes',p.l+pw/2,h-5);c.save();c.translate(13,p.t+ph/2);c.rotate(-Math.PI/2);c.fillText(ylab,0,0);c.restore();
 c.save();c.beginPath();c.rect(p.l,p.t,pw,ph);c.clip();
 if(shade){c.fillStyle='#f0ddd7';c.fillRect(X(shade[0]),p.t,X(shade[1])-X(shade[0]),ph)}
 for(const s of series){c.strokeStyle=s.color;c.fillStyle=s.color;c.lineWidth=1.35;c.beginPath();let active=false;for(const [x,y] of s.points){if(y===null){active=false;continue}if(scatter){if(x>=xrange[0]&&x<=xrange[1]){c.beginPath();c.arc(X(x),Y(y),2.3,0,Math.PI*2);c.fill()}continue}if(active)c.lineTo(X(x),Y(y));else c.moveTo(X(x),Y(y));active=true;}if(!scatter)c.stroke()}
 c.strokeStyle='#c34330';c.lineWidth=1;for(const [x,y] of marks){if(y===null||x<xrange[0]||x>xrange[1])continue;let a=X(x),b=Y(y);c.beginPath();c.moveTo(a-3,b-3);c.lineTo(a+3,b+3);c.moveTo(a+3,b-3);c.lineTo(a-3,b+3);c.stroke()}
 c.restore();
}
function render(){const q=data.find(x=>x.id===cases.value);if(!q)return;const a=q.support[0],b=q.support[1],pad=Math.max((b-a)*.12,.02), range=[a-pad,b+pad];
 const all=q.before.concat(q.after), times=all.map(x=>x[0]), full=[Math.min(...times),Math.max(...times)];const s=[{points:q.before,color:'#586d81'},{points:q.after,color:'#c34330'}];
 draw(el('full'),s,full,q.support,q.units,q.marks);draw(el('detail'),s,range,q.support,q.units,q.marks);draw(el('error'),[{points:q.error,color:'#c34330'}],range,q.support,q.error_label,[],q.kind!=='value');
 el('metrics').textContent=q.id+' · '+q.unit+' · '+q.replicate+' of 3 · Support '+(b-a).toFixed(2)+' min · Peak absolute change '+q.peak+' · RMS '+q.rms+(q.achieved.achieved_ratio!==undefined?' · Noise residual ratio '+q.achieved.achieved_ratio+' (target '+q.achieved.target_ratio+')':'');
 el('prev').disabled=cases.selectedIndex<=0;el('next').disabled=cases.selectedIndex>=cases.options.length-1;
}
source.onchange=selectSource;defect.onchange=selectDefect;severity.onchange=selectSeverity;cases.onchange=render;el('prev').onclick=()=>{cases.selectedIndex--;render()};el('next').onclick=()=>{cases.selectedIndex++;render()};window.addEventListener('resize',render);selectSource();
</script></html>"""

def sheet(rows, path, name):
    fig,axes=plt.subplots(len(rows),3,figsize=(14,3.25*len(rows)),layout='constrained')
    axes=np.atleast_2d(axes)
    for q,row in zip(rows,axes):
        lo,hi=q['support']; pad=max((hi-lo)*.12,.02)
        for i,ax in enumerate(row):
            if i<2:
                for key,color,label in [('before','#586d81','Untouched'),('after','#c34330','Injected')]:
                    a=np.asarray(q[key],dtype=float);ax.plot(a[:,0],a[:,1],color=color,lw=1.3,label=label)
                ax.set_ylabel(q['units']);ax.legend(fontsize=8,frameon=False)
            else:
                a=np.asarray(q['error'],dtype=float); ax.plot(a[:,0],a[:,1],color='#c34330',lw=1);ax.axhline(0,color='#73828c',lw=.7)
                ax.set_ylabel(q['error_label'])
            ax.axvspan(lo,hi,color='#e7c0b5',alpha=.24)
            if i>0:
                ax.set_xlim(lo-pad,hi+pad)
                points=np.asarray(q['error'] if i==2 else q['before']+q['after'],dtype=float)
                y=points[(points[:,0]>=lo-pad)&(points[:,0]<=hi+pad),1]; y=y[np.isfinite(y)]
                if len(y):
                    margin=(max(y)-min(y))*.10 or .01; ax.set_ylim(min(y)-margin,max(y)+margin)
            ax.set_xlabel('Elapsed minutes');ax.grid(alpha=.18)
            ax.set_title((q['id']+' · severity '+str(q['severity'])) if i==0 else ('Zoom: affected interval' if i==1 else f"Injected error · peak {q['peak']:.4g}"),fontsize=10,loc='left')
    fig.suptitle(name,fontsize=15,fontweight='bold');fig.savefig(path,dpi=125);plt.close(fig)

def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,default=DEFAULT);a=p.parse_args()
    allrows=[q for folder in sorted(a.out.glob('*/*/ground_truth')) for q in extract(folder.parent)]
    assert len(allrows)==len(pd.read_csv(a.out/'cases.csv').query("outcome=='success'"))
    output=a.out/'diagnostic_plots';output.mkdir(exist_ok=True)
    html=HTML.replace('__DATA__',json.dumps(allrows,separators=(',',':'),allow_nan=False).replace('</','<\\/'))
    (output/'pilot_review.html').write_text(html,encoding='utf8')
    print('Offline gallery:',len(allrows),'cases',flush=True)
    for defect in ('drift','noise'):
        keys=sorted({(r['dataset'],r['channel']) for r in allrows if r['defect']==defect})
        for ds,ch in keys:
            q=[r for r in allrows if (r['dataset'],r['channel'],r['defect'])==(ds,ch,defect)]
            sheet(q,output/f'{ds}_{ch}_{defect}.png',f'{ds} / {ch} — {defect}: all {len(q)} accepted examples')
            print(ds,ch,defect,len(q),flush=True)
    report=[{k:r[k] for k in ('id','dataset','channel','defect','severity','replicate','peak','rms','units')} | r['achieved'] for r in allrows if r['defect'] in ('noise','drift')]
    pd.DataFrame(report).to_csv(output/'drift_noise_metrics.csv',index=False)

if __name__=='__main__':main()
