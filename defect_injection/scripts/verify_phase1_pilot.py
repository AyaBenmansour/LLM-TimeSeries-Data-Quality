"""Audit the actual pilot artifacts without changing data or injection results."""
from pathlib import Path
import argparse
import json
import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[2]
SOURCE=ROOT/'dataset_preparation/data_for_injection/rebuilt'
DEST=ROOT/'defect_injection/results/phase1_pilot_verified'

def rows(path):
    with path.open(encoding='utf8') as f:return [json.loads(line) for line in f]

def compare_visible(visible,private):
    cols=['timestamp','sensor_id','value','case_id']
    assert list(visible.columns)==cols
    pd.testing.assert_frame_equal(visible.reset_index(drop=True),private[cols].reset_index(drop=True),check_dtype=False)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source',type=Path,default=SOURCE)
    p.add_argument('--out',type=Path,default=DEST)
    a=p.parse_args()
    blocks=pd.read_csv(a.source/'pilot_blocks.csv',dtype={'unit':str,'group':str}).set_index('block_id')
    allocations=pd.read_csv(a.source/'splits.csv',dtype={'group':str})
    assert not allocations.duplicated(['dataset','group']).any()
    expected=allocations.set_index(['dataset','group']).split
    for b in blocks[['dataset','group','split']].drop_duplicates().itertuples():
        assert expected[(b.dataset,b.group)]==b.split
    summary=[]; all_missing=[]; warnings=[]
    for folder in sorted(a.out.glob('*/*/ground_truth')):
        cases=pd.read_csv(folder.parent/'cases.csv')
        accepted=cases[cases.outcome=='success']
        good_ids=set(accepted.case_id)
        clean=pd.read_parquet(folder/'clean.parquet')
        corrupt=pd.read_parquet(folder/'corrupted.parquet')
        masks=pd.read_parquet(folder/'masks.parquet')
        provenance=pd.read_parquet(folder/'provenance.parquet')
        train=pd.read_parquet(folder/'calibration.parquet')
        train_provenance=pd.read_parquet(folder/'calibration_provenance.parquet')
        target=json.loads((folder/'target.json').read_text(encoding='utf8'))
        ref_ids=[r['block_id'] for r in target['reference_blocks']]
        for ref in ref_ids:assert blocks.loc[ref].split=='train'
        assert set(accepted.reference_block.str.split(';').explode())==set(ref_ids)
        compare_visible(pd.read_parquet(folder.parent/'observations.parquet'),corrupt)
        compare_visible(pd.read_parquet(folder.parent/'untouched.parquet'),clean)
        assert set(clean.case_id)==set(corrupt.case_id)==set(masks.case_id)==good_ids
        assert not clean.duplicated(['case_id','record_id']).any()
        assert not corrupt.duplicated(['case_id','record_id']).any()
        assert masks.sensor_id.eq('target').all()
        pd.testing.assert_frame_equal(clean[clean.sensor_id!='target'].reset_index(drop=True)[['case_id','record_id','timestamp','value']],
                                      corrupt[corrupt.sensor_id!='target'].reset_index(drop=True)[['case_id','record_id','timestamp','value']],check_dtype=False)
        assert train.record_id.is_unique and set(train.record_id)==set(train_provenance.record_id)
        assert set(train_provenance.block_id.unique())<=set(ref_ids)|{'reference_boundary'}
        assert train.loc[~train.scorable,'value'].isna().all()
        assert set(provenance[['case_id','record_id']].itertuples(index=False,name=None))==set(clean[['case_id','record_id']].itertuples(index=False,name=None))
        merged=clean.merge(provenance,on=['case_id','record_id'],validate='one_to_one')
        assert not merged.loc[merged.scorable,'source_status'].ne(0).any()
        source_rows=merged[(merged.sensor_id=='target')&merged.scorable]
        # Re-read the actual canonical source and verify every scorable target.
        for (path,col),part in source_rows.groupby(['source_path','source_channel']):
            original=pd.read_parquet(a.source/path,columns=['source_row','timestamp',col,'m__'+col]).set_index('source_row')
            match=original.loc[part.source_row.astype(int)]
            assert match['m__'+col].eq(0).all()
            np.testing.assert_allclose(match[col].to_numpy(),part.value.to_numpy(),rtol=0,atol=0)
            np.testing.assert_array_equal(match.timestamp.to_numpy().astype('datetime64[ns]'),part.timestamp.to_numpy().astype('datetime64[ns]'))
        for case in accepted.itertuples():
            b=blocks.loc[case.block_id]
            assert b.split=='train'
            for ref in ref_ids:
                r=blocks.loc[ref]
                if b.path==r.path:
                    assert b.row_stop<=r.row_start or b.row_start>=r.row_stop
        assert not accepted.duplicated(['defect','severity','block_id']).any()
        e=rows(folder/'episodes.jsonl'); w=rows(folder/'windows.jsonl'); manifests=rows(folder/'manifests.jsonl')
        assert len(e)==len(good_ids)==len(manifests)
        assert set(x['case_id'] for x in e)==good_ids
        assert set(x['case_id'] for x in w)==good_ids
        assert all(x['length']==300 and 0<x['actual_length']<=300 for x in w)
        for episode in e:
            detail=episode['channel_details']['target']
            case=episode['case_id']
            pm=masks[masks.case_id==case]
            if episode['family'] not in ('bias','drift','scaling'):assert pm.scorable.all()
            if episode['family']=='missing_values':
                x=detail['achieved']
                assert x['missing_count']==x['target_missing_count']==int(pm.kind.eq('missing').sum())
                assert x['missing_count_error']==0
                all_missing.append(dict(case_id=case,mechanism=episode['subtype'],pattern=x['pattern'],
                        eligible=x['eligible_count'],requested_count=x['target_missing_count'],actual_count=x['missing_count']))
            if episode['subtype']=='duplicate':
                x=detail['parameters']; metrics=detail['achieved']
                expected_count=max(1,int(np.floor(x['target_fraction']*x['eligible_source_count']+.5)))
                assert expected_count==metrics['added_count']==len(pm)
        for m in manifests:
            assert m['training_source']=='external'
            assert m['block']['split']=='train'
            case=accepted[accepted.case_id==m['case_id']].iloc[0]
            if case.defect in ('drift','scaling') and m['companion_coverage'].get('companion_1',0)<.8:
                warnings.append(dict(case_id=m['case_id'],defect=case.defect,coverage=m['companion_coverage'].get('companion_1',0)))
        summary.append(dict(dataset=target['dataset'],channel=target['channel'],unit=target['unit'],
                        planned=len(cases),accepted=len(accepted),unavailable=len(cases)-len(accepted),
                        reference_blocks=len(ref_ids),windows=len(w),modified_rows=len(masks),
                        unscorable_long_changes=int((~masks.scorable).sum())))
        print('Verified',target['dataset'],target['channel'],len(accepted),'cases',flush=True)
    pd.DataFrame(summary).to_csv(a.out/'verification_summary.csv',index=False)
    pd.DataFrame(all_missing).to_csv(a.out/'missingness_rate_verification.csv',index=False)
    pd.DataFrame(warnings,columns=['case_id','defect','coverage']).to_csv(a.out/'context_coverage_warnings.csv',index=False)
    print(pd.DataFrame(summary).to_string(index=False),flush=True)
    print('Exact missingness checks:',len(all_missing),'companion coverage warnings:',len(warnings),flush=True)

if __name__=='__main__':main()
