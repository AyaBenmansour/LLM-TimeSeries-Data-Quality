import sys,site; sys.path.append(site.getusersitepackages())
import pandas as pd,glob
pd.set_option('display.width',260,'display.max_columns',60,'display.max_rows',200)
R=pd.concat([pd.read_csv(f) for f in glob.glob('dataset_preparation/test_results/compat_*.csv')]); R['sub']=R.entity.astype(str).where(R.ds=='eye2sky',R.entity.astype(str).str.split('|').str[1].fillna('') if True else '')
g=R.groupby(['ds','sub','ch']).agg(lambda s:s.median() if s.dtype.kind in 'fi' else s.iloc[0]).drop(columns=['entity']); g['n_ent']=R.groupby(['ds','sub','ch']).size(); g['const_ent']=R.assign(k=R.get('note').notna()).groupby(['ds','sub','ch']).k.sum()
g.to_csv('dataset_preparation/test_results/summary_compat.csv'); g=g.reset_index(); g.index=g.ds.str[:5]+'|'+g['sub'].str[:7]+'|'+g.ch
A=['n_ent','const_ent','scale','S','med','LG','UG','out_fence_native','longest_block','n_win100','eq_prev','v99']; print(g[A].round(3).to_string())
B=['spike_up_s0','spike_up_s1','spike_ok_plaus_s0','spike_ok_plaus_s1','hardover_impossible_s1','mimic_isolated_outside_per1000','local_iqr_zero','glitch_ok_s0','glitch_ok_s1','mimic_glitch','burstG_ok_s0','burstG_ok_s1','burstC_ok_s0','burstC_ok_s1']; print(g[B].round(2).to_string())
C=['mimic_level_L20_s0','mimic_level_L20_s05','mimic_level_L20_s1','mimic_ramp_s0','mimic_ramp_s05','mimic_ramp_s1','scal_noop','scal_mat_up_s0','scal_mat_dn_s1','scal_mat_up_s1','S_res','S_res_std','noise_seg_zero','noise_q_med_s0','noise_q_med_s1','noise_q_in25pct_s1','mimic_noise_q3']; print(g[C].round(3).to_string())
D=['stuck_ok_L5','stuck_ok_L28','stuck_ok_L50','stuck_natural_const_L5','stuck_natural_const_L28','stuck_natural_const_L50','sat_ok_s0','sat_ok_s1','sat_effect_overS_s1','mimic_plateau_at_max','shift6_effect_overS','shift6_invisible','mnar_excursions']; print(g[D].round(3).to_string())
