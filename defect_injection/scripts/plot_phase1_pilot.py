"""Plot paired examples from the verified Phase 1 training-only pilot."""
from pathlib import Path
import argparse
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT=Path(__file__).resolve().parents[2]
SPECIFICATIONS=[('batch','T703','drift'),('batch','T703','time_duplicate'),
    ('eye2sky','GHI','stuck'),('eye2sky','DNI','missing_mar'),
    ('eye2sky','T','missing_mcar'),('eye2sky','T','missing_mnar'),
    ('intel','temperature','noise'),('utrecht','P_AC','scaling')]

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=ROOT/'defect_injection/results/phase1_pilot_verified')
    args=parser.parse_args()
    fig,axes=plt.subplots(4,2,figsize=(13,11),layout='constrained')
    for ax,(dataset,channel,defect) in zip(axes.flat,SPECIFICATIONS):
        folder=args.out/dataset/channel
        cases=pd.read_csv(folder/'cases.csv')
        cases=cases[(cases.outcome=='success')&(cases.defect==defect)&(cases.severity==.5)]
        if cases.empty:
            ax.set_title(f'{dataset} {channel}: no accepted case');continue
        private=folder/'ground_truth'
        masks=pd.read_parquet(private/'masks.parquet')
        if defect=='drift':
            counts=masks[~masks.scorable].groupby('case_id').size()
            cases=cases.assign(n=cases.case_id.map(counts).fillna(0)).sort_values('n',ascending=False)
        cid=cases.iloc[0].case_id
        clean=pd.read_parquet(private/'clean.parquet')
        bad=pd.read_parquet(private/'corrupted.parquet')
        clean=clean[(clean.case_id==cid)&(clean.sensor_id=='target')]
        bad=bad[(bad.case_id==cid)&(bad.sensor_id=='target')]
        m=masks[masks.case_id==cid]
        t0=clean.timestamp.min()
        def elapsed(t):return (t-t0).dt.total_seconds()/60
        ax.plot(elapsed(clean.timestamp),clean.value,color='#6d7a8b',lw=1.5,label='Untouched')
        ax.plot(elapsed(bad.timestamp),bad.value,color='#b84a3a',lw=1,label='Injected')
        if defect.startswith('missing'):
            ax.scatter(elapsed(m.true_timestamp),m.clean_value,s=9,color='#b84a3a',marker='x',label='Removed values')
        elif defect=='time_duplicate':
            ax.scatter(elapsed(m.recorded_timestamp),m.corrupt_value,s=18,facecolors='none',edgecolors='#b84a3a',label='Duplicated')
        else:
            ax.axvspan(elapsed(m.true_timestamp).min(),elapsed(m.true_timestamp).max(),color='#b84a3a',alpha=.1)
        if (~m.scorable).any():
            mm=m[~m.scorable]
            ax.scatter(elapsed(mm.true_timestamp),mm.corrupt_value,s=13,color='#694fa6',marker='x',label='Reconstructed: not scored')
        ax.set_title(f'{dataset} / {channel} — {defect} (0.5)',loc='left',fontsize=10,fontweight='bold')
        ax.set_xlabel('Elapsed minutes',fontsize=8)
        ax.tick_params(labelsize=8)
        ax.grid(alpha=.18)
        ax.legend(loc='best',fontsize=7,ncol=2,frameon=False)
    fig.suptitle('Verified pilot — paired training-only examples',fontsize=15,fontweight='bold')
    fig.savefig(args.out/'pilot_examples.png',dpi=140)
    plt.close(fig)

if __name__=='__main__':main()
