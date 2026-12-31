"""Generate and compile the LaTeX edition of the injection discussion.

The document uses the academic layout of the project taxonomy PDF.
Compilation requires Tectonic or a conventional LaTeX installation.
"""
from pathlib import Path
import subprocess
import shutil

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'important_documents' / 'FYP_Open_Questions'
STEM = '04_Injection_Discussion_and_Decisions_Revised'
pages = []

def page(title, subtitle, *blocks):
    pages.append((title, subtitle, blocks))

def h(s): return ('heading',s)
def p(s): return ('paragraph',s)
def b(*items): return ('bullets',items)
def e(tex, plain): return ('equation',tex,plain)
def box(label, s): return ('callout',label,s)
def t(headers, rows, widths=None): return ('table',headers,rows,widths)

page('Injection methodology: decisions & fixes',
     'FYP · LLM-assisted time-series data quality | 31 December 2026',
     p('A consolidated reference for Aya and her binome. It records the discussion of the injector, including why particular constraints change, how the revised mechanisms should work, and what is still open. It is not a new pilot or an amended taxonomy.'),
     h('How to read this document'),
     t(['Status','Meaning'],[
       ('AGREED','Direction explicitly approved by Aya during the discussion; still distinguish implementation from approval.'),
       ('CURRENT','Behavior found in the code, preset or saved training pilot; not necessarily endorsed for final experiments.'),
       ('PROPOSED','Concrete recommendation for review, including numerical choices that have not been validated.'),
       ('OPEN','Decision to make with the binome or to resolve by targeted data analysis.')],[.23,.77]),
     h('Reading map'),
     t(['Pages','Topic'],[
       ('2–6','Universal rules, calibration, context, severity'),
       ('7–10','Spike, glitch and burst: equation, shapes and constraints'),
       ('11–15','Bias, drift, long-term behavior, scaling, noise'),
       ('16–17','Flatlines and saturation'),
       ('18–21','Missingness: eligibility, mechanisms, patterns and rates'),
       ('22–25','Timestamp defects: symptoms, shifts, jitter, drift, copies and DST'),
       ('26–27','Revised pilot checklist, open decisions and evidence')],[.23,.77]),
     box('Scope','Keep this as the implementation reference after today’s review. The earlier taxonomy PDF remains unchanged; several old constraints are explicitly superseded as discussion decisions, not yet code changes.'))

page('01  Preserve realism before injecting',
     'Shared rules for the checker, segment preparation and the injector',
     h('AGREED · Data are not automatically clean or faulty'),
     t(['Category','Interpretation'],[
       ('Normal','Valid, ordinary observed behavior.'),
       ('Genuine anomaly / event','Unusual but valid behavior, or an operational event such as a planned shutdown.'),
       ('Defect','Incorrect/compromised data; natural labels require supporting evidence.'),
       ('Unknown','Evidence is insufficient to attribute a cause or validity.')],[.30,.70]),
     b('Keep original files unchanged; preserve genuine extremes, cloud changes, nights, stable regimes and operational events.',
       'Treat statistical suspicion as an eligibility diagnostic, not a proven natural defect; use publisher, log or literature evidence to assign native causes.',
       'A naturally absent measurement is not automatically a defect. Expected absence is an event; unexplained gaps have unknown mechanism, not MCAR by default.'),
     h('AGREED · Short and long injection supports'),
     b('Do not inject short defects onto interpolated/reconstructed values; a short injection should create a meaningful new perturbation on an original measurement.',
       'Long bias, drift and scaling can traverse native missingness, reconstructed values and other naturally occurring defects. Modify finite reconstructed values if within the long episode, but do not score them as verified original truth; preserve native absences.',
       'Do not split at every small gap or flag. Retain per-channel information. Only separate unresolved clock periods or large gaps under justified preparation rules. Do not join separated periods as continuous observations.'),
     p('The pilot’s 65% recorded-share rule meant at least 65% of slots were original recorded observations, not that the segment was known defect-free. Treat it as a pilot eligibility setting rather than a universal cutoff.'),
     box('Implementation boundary','Current prepared preset already allows native gaps for bias, drift and scaling. Defect-specific restrictions and linked scenarios must still be enforced consistently; long support is not a blanket permission to modify every type of unreliable record.'))

page('02  Reference statistics & time scales',
     'Choose suitable places to inject without pretending to know every native defect',
     h('CURRENT · Reference construction'),
     e(r'S=\frac{Q_3-Q_1}{1.349},\qquad L_G=Q_1-1.5\,\mathrm{IQR},\quad U_G=Q_3+1.5\,\mathrm{IQR}',
       'S = (Q3 − Q1)/1.349;  LG = Q1 − 1.5 IQR;  UG = Q3 + 1.5 IQR'),
     p('S is a robust scale in the channel’s units; global Tukey fences mark statistical unusualness. Local fences [LL, UL] use neighbors around the injection, excluding the target/support. The pilot selected up to six nonoverlapping training reference blocks per target, separate from injection blocks. They need not be adjacent.'),
     h('AGREED · Calibrate with data and context'),
     b('Do not reuse pilot reference blocks as a final universal estimate. Use representative training-only regimes and per-channel statistics, preserving sources and provenance.',
       'Eight neighbors per side and a seven-reading rolling smoother were code defaults, not scientific decisions. Select time scales using acquisition cadence and the physical dynamics of the channel.',
       'Maintain separate hardware limits (documented), physical impossibility, ordinary operating range and statistical fences. Do not derive hardware limits from observed minima, maxima or quantiles.',
       'Solar GHI/DNI can naturally change rapidly with clouds; Intel light is quantized. Frequent look-alikes are a property to calibrate against, not a reason to infer mass corruption or categorically exclude the channel.'),
     t(['Dataset','Nominal cadence in used data','10 readings (approx.)'],[
       ('Batch','1 s','10 s'),('Intel','30 s (selected epochs)','5 min'),('Eye2Sky / Utrecht','60 s','10 min'),('SensorScope','120 s','20 min')],[.34,.38,.28]),
     box('Why it matters','An equal sample count can correspond to very different elapsed times. For irregular data use actual positive elapsed gaps. The example cadences are nominal; use timestamps/acquisition rules for actual duration.'))

page('03  Context: real and simulated',
     'AGREED · Meaningful artificial context is allowed for any defect that needs it',
     p('Some defects cannot be distinguished from physical events using the target alone. A pre-existing bias or whole-series gain error may be invisible without a reference. This is an identifiability problem, not a reason to force an unrealistic injection.'),
     t(['Scenario','Examples of meaningful context'],[
       ('Value / trend faults','Comparable observed sensor, calibrated independent reference, operating mode or control setpoint; e.g. reference temperature varying normally during a stuck reading.'),
       ('Noise / burst / flatlines','Weather regime, expected variability, cloud transitions, operating-state evidence, resolution or plausible hardware range.'),
       ('Missingness','Observed driver, plausible schedule, logger availability or maintenance record; an unexpected gap is not always a lost reading.'),
       ('Timestamp faults','Sampling schedule, independent time reference, plausible synchronization or reboot record; correction may or may not interrupt acquisition.')],[.35,.65]),
     h('How to create synthetic context'),
     b('Define a coherent physical or operational scenario first. Generate only the information a real system could expose; align units, time and coverage to the target.',
       'Use genuine companions where suitable; artificial companions or logs are permitted when needed. Avoid a perfect clean target copy disguised as a neighboring sensor.',
       'Do not write “the sensor is faulty”, reveal onset/type/parameters explicitly, or fabricate a real publisher statement. Mark synthetic provenance privately; distinguish simulated scenario metadata from verified real metadata.',
       'If an explicit clean reference is used, label the experiment oracle-assisted, rather than claiming ordinary LLM input. Include realistic context for genuine events and untouched controls too.'),
     box('Evaluation proposal','Compare matched examples with and without context; use the same evidence access for clean/modified copies. Start with at most two real companion channels if available. User-specified targets/drivers are appropriate; automatic selection is not required.'))

page('04  Severity: simple, separate, categorical',
     'AGREED · No overall or combined severity score',
     h('The injection knob is not the LLM’s answer'),
     e(r'\theta(s)=\theta_{\min}+s(\theta_{\max}-\theta_{\min}),\quad 0\le s\le1',
       'θ(s) = θmin + s(θmax − θmin),  0 ≤ s ≤ 1'),
     p('The code has independent severity_magnitude and severity_duration inputs; both default to the same severity. The earlier pilot used 0.2, 0.5 and 0.8. Keep those cases; no need to exhaustively test every combination or regenerate merely to fill five categories.'),
     t(['Dimension','LLM output'],[
       ('Magnitude','Very low / Low / Moderate / High / Very high'),
       ('Extent','Same five ordinal categories; elapsed duration, affected share or other applicable extent'),
       ('Special status','Not applicable = axis does not apply; Undetermined = insufficient evidence. Neither is a severity category.')],[.31,.69]),
     h('How ground truth is made'),
     b('Select defect/channel-specific ranges for the actual measurable parameter; divide into five ordered bands, initially equal-width in the chosen scale. Internal boundaries go to the higher band; final band includes upper endpoint.',
       'Record both requested and realized physical effects. Assign ground truth from the realized effect using the predefined rubric; keep labels and injected parameters private. Provide the LLM a consistent definition/rubric without revealing answers.',
       'Evaluate each applicable axis separately: categorical accuracy and mean absolute ordinal error. Report undetermined predictions and coverage rather than dropping them silently.'),
     box('Rejected combination','The suggested max(magnitude, extent) rule is a valid worst-axis indicator, but not a justified overall impact measure. It is unnecessary for the core benchmark; no combined LLM label, weighting formula or full factorial severity study.'))

page('05  Severity: concrete worked example',
     'Illustrative bias ranges only; not approved hardware or sensor limits',
     t(['Category','Additive error |b|','Duration'],[
       ('Very low','0.5–1.0 °C','1–3 h'),('Low','1.0–1.5 °C','3–5 h'),('Moderate','1.5–2.0 °C','5–7 h'),('High','2.0–2.5 °C','7–9 h'),('Very high','2.5–3.0 °C','9–11 h')],[.30,.35,.35]),
     h('Inject and evaluate'),
     b('Choose +2.3 °C and 4 h independently. The ground truth is High magnitude and Low extent.',
       'Suppose the LLM predicts Moderate magnitude and Low extent. Magnitude ordinal error = 1; extent error = 0. The combined summary across these two applicable predictions is 1/2 correct and mean ordinal error 0.5, but report each axis separately across the benchmark.'),
     h('Applicable axes by family'),
     t(['Family','Magnitude measure','Extent measure'],[
       ('Spike / glitch','Perturbation, exceedance','N/A: one point'),('Burst / bias / drift','Peak or offset / calibrated rate','Elapsed duration'),('Scaling / noise','Gain / variability ratio','Elapsed duration'),('Stuck / outlier flatline','Stuck: N/A by default; outlier deviation','Hold duration'),('Saturation','Clipping effect / coefficient','Clipped share or duration'),('Missingness / duplicates','N/A by default','Affected fraction; gap extent'),('Clock shift / jitter / drift','Offset / jitter SD / rate','Elapsed support')],[.33,.36,.31]),
     box('Keep it simple','The five-category rubric is the chosen assessment design. Numerical channel-specific boundaries still need calibration; the illustrative table is not a claim of universal physical severity.'))

page('06  Spike and glitch',
     'Taxonomy §§4.1–4.2 · Point-wise outliers',
     h('Spike · retain the original equation'),
     e(r'y_i=x_i+\eta K(s)S,\qquad K(s)=3+4.5s,\quad\eta\in\{-1,+1\}',
       'yi = xi + η K(s) S;   K(s) = 3 + 4.5s;   η = ±1'),
     b('Select one original recorded point inside the global fences. Inject upward/downward; require the corrupted point outside the global fence and a nonzero change after storage precision.',
       'A genuine existing extreme stays in the data; do not create a new spike on an obvious native look-alike for canonical examples.'),
     h('Glitch · approved eligibility fix'),
     e(r'y_i=x_i+\eta (3+3s)S_{\mathrm{loc}}', 'yi = xi + η (3 + 3s) Sloc'),
     t(['Before injection','After injection'],[
       ('Original point inside both global and local fences.','Corrupted point outside local fences but inside global fences.'),
       ('Usable local scale based on neighbors, no known existing target defect.','Exactly one original point changes; local exceedance and physical-unit error stored.')],[.50,.50]),
     p('Current point generator checks the original global interval for spike; the glitch generator does not explicitly require both original intervals. Add that test. A proposal outside the global fence is a spike-like result, not a successful glitch.'),
     box('Why','We need the injection to create the abnormality rather than merely modify an already-abnormal point. Dataset-specific neighborhood time scales matter; do not select points based on later LLM windows.'))

page('07  Burst: precise amplitude equation',
     'Taxonomy §4.3 · Global and contextual bursts share the same error model',
     e(r'y_i=x_i+\eta A\,g_i,\qquad A=K(s_m)S_B,\quad K(s_m)=3+3s_m',
       'yi = xi + η A gi;   A = K(sm) SB;   K(sm) = 3 + 3sm'),
     p('A is a positive peak error magnitude. The sign η is selected separately. g is the normalized shape of the added error, not a replacement signal. Magnitude severity controls K; extent is independent.'),
     h('Two scale options in the taxonomy'),
     e(r'S_B=S\quad\text{or}\quad S_B=\max(S,v^*\Delta t),\qquad v^*=Q_{0.99}\!\left(\frac{|x_i-x_{i-1}|}{t_i-t_{i-1}}\right)',
       'SB = S   or   SB = max(S, v* Δt);   v* = Q99(|xi − xi−1| / (ti − ti−1))'),
     b('Global burst uses global scale and rate reference. Contextual burst uses local scale and rate from unaffected neighbors; a zero local IQR is skipped.',
       'Value-only mode is the preset default. Rate-aware mode currently uses the reference median gap for amplitude; the actual positive onset gap is already used in the acceptance check.',
       'PROPOSED: use actual onset gap in the rate-aware amplitude term, especially for irregular acquisition. For regular sampling it is effectively the nominal gap. The formula alone cannot guarantee fast onset, because the first shape coefficient and native change also matter.'),
     h('Example (illustrative)'),
     p('If S = 0.5 °C, v* = 0.8 °C/min, Δt = 1 min and sm = 0.5, then SB = 0.8 °C; K = 4.5 and A = 3.6 °C. With normalized triangle [0.5, 1, 0.5], the positive error is [1.8, 3.6, 1.8] °C. Add it to the original measurements, then validate the result.'),
     box('Do not artificially enlarge it','Use defensible calibration and retry with recorded reasons. Severity is an input parameter, not permission to increase every failed candidate until it is an obvious anomaly.'))

page('08  Burst: the five actual shapes',
     'All shapes refer to added error; normalize on the actual discrete grid',
     e(r'u_j=\frac{j+1}{n+1},\quad j=0,\ldots,n-1,\qquad g_j=\frac{\tilde g_j}{\max_k|\tilde g_k|}',
       'uj = (j+1)/(n+1), j = 0,…,n−1;   gj = raw gj / max |raw g|'),
     t(['Shape','Raw profile','Normalized example n=3'],[
       ('Triangle','1 − |2u − 1|','0.5, 1, 0.5'),('Half-sine','sin(πu)','0.707, 1, 0.707'),('Fast rise / slow fall','exp(−3j/n)','1, 0.368, 0.135'),('Slow rise / fast fall','(j+1)/n','0.333, 0.667, 1'),('Alternating','(−1)^j','1, −1, 1')],[.31,.34,.35]),
     h('Why normalization?'),
     p('For a four-point triangle, raw values [0.4, 0.8, 0.8, 0.4] become [0.5, 1, 1, 0.5]. This guarantees that the maximum absolute added error is A before storage rounding, not that the first point necessarily crosses a threshold.'),
     h('Shape ambiguity and length'),
     b('The five shapes and the normalization match the taxonomy and code; decay is configurable (default 3). Two-point triangles/half-sines become constant offsets and are rejected as ambiguous.',
       'Rectangle error is temporary bias-like. An unstructured random shape is noise-like. They are not core burst labels, but ambiguity/stress testing remains possible.',
       'An alternating disturbance can resemble oscillatory noise. Do not force classes to differ only in number of samples.'),
     box('AGREED','Remove the arbitrary requirement burst < 20 readings and noise ≥ 20 readings as a class-separation rule. The preset has a configurable burst guard; set it to null in the revised experiment. A minimum needed to estimate noise reliably is a separate statistical issue.'))

page('09  Burst: injection location and acceptance',
     'The original rapid change must not do all the work for the synthetic defect',
     e(r'v_{\rm native}=\frac{|x_i-x_{i-1}|}{t_i-t_{i-1}},\qquad v_{\rm injected}=\frac{|y_i-x_{i-1}|}{t_i-t_{i-1}}',
       'vnative = |xi − xi−1|/Δt;    vinjected = |yi − xi−1|/Δt'),
     t(['Constraint','Decision'],[
       ('At least two consecutive meaningful changes','Retain. Changes must survive sensor precision/tolerance.'),
       ('Fast onset, healthy predecessor, positive gap','Retain actual-gap onset test vinjected > v*. Also measure native onset and added contribution.'),
       ('Coherent nonconstant error','Retain for canonical bursts, with the five normalized profiles.'),
       ('Global subtype','At least one corrupted value outside global fences.'),
       ('Contextual subtype','All corrupted values inside global fences, at least one outside local fences.'),
       ('Recovery / persistence','Default returns to clean signal; optional constant residual becomes a linked bias phase.'),
       ('Integrity','Only intended channels/support change; record shape, onset, length, achieved rates and retry reasons.')],[.42,.58]),
     h('PROPOSED · Canonical location selection'),
     b('Choose a recorded support with suitable context and moderate native onset rather than an already extreme rapid change. Compare native and corrupted onset; expect the added error to contribute materially. Do not treat every genuine rapid change as a defect or exclude it from data.',
       'Calibrate the meaning of “moderate” from training dynamics per channel, not a universal percentile threshold invented today. Keep ambiguous/genuine transitions for later tests.'),
     box('Open','Meaningful physical burst lengths and rate/scale calibration remain dataset-specific. Seven samples in Batch take seconds; seven in SensorScope take minutes. No universal sample-based boundary.'))

page('10  Bias: amplitude and three realistic scenarios',
     'Taxonomy §4.4 · Constant additive error',
     e(r'y(t)=x(t)+b,\qquad b=\eta K(s_m)S,\quad K(s_m)=0.25+2.75s_m',
       'y(t) = x(t) + b;   b = η K(sm) S;   K(sm) = 0.25 + 2.75sm'),
     p('The default signed offset is deterministic given severity, scale and direction; only direction is random by default. A fixed offset leaves the underlying signal shape intact. Example: sm=0.5 gives K=1.625; S=0.8 °C gives |b|=1.3 °C.'),
     t(['Scenario','What the model sees','Injection rule'],[
       ('Persistent onset','A step during recording, never recovered in observed region.','Choose onset with enough remaining physical duration; hold offset through region end.'),
       ('Temporary / recovery','Step, persistence, then correction.','Independent elapsed duration. Recovery may occur immediately or after an interruption.'),
       ('Pre-existing','Bias is already present at first record; no visible step.','Apply from initial observation; independent reference/context especially important.')],[.28,.36,.36]),
     h('AGREED · Duration and realism'),
     b('Do not derive the physical duration from the LLM window or an arbitrary 300-reading reference. The prior pilot temporary bias returned abruptly; that is one possible scenario, not a default for all datasets.',
       'Keep a minimum elapsed duration for persistent defects so onset is not artificially near recording end. Select plausible duration/magnitude ranges using sensor context or justified approximations.',
       'Long supports may include reconstructed values and existing missingness; never fill absent values merely to make the injected episode look continuous.'),
     box('Implementation status','Constant offset and generic temporary/unresolved/whole-channel scheduling exist. Dataset-specific scenario selection, minimum physical duration and linked outage/recovery logic still need work.'))

page('11  Drift: replace length-normalized amplitude with rate',
     'Taxonomy §4.5 · The approved generalization is implemented as an opt-in',
     h('Original equation'),
     e(r'e_{\rm old}(u)=\eta K(s_m)S\left(\frac{u}{L}\right)^p,\quad y=x+e,\quad u=t-t_0',
       'eold(u) = η K(sm) S (u/L)^p;   y = x + e;   u = t − t0'),
     p('The final offset at u=L is ηKS. The same final error is forced across different ramp durations, so the implied rate KS/L can be unrealistic (especially for short-duration high-scale channels). The pilot fixed p=1, hence the very straight additive error.'),
     h('Approved generalized equation'),
     e(r'e_{\rm new}(u)=\eta r L\left(\frac{u}{L}\right)^p,\quad 0\le u\le L,\quad p\ge1',
       'enew(u) = η r L (u/L)^p;   0 ≤ u ≤ L;   p ≥ 1'),
     e(r'r(s_m)=r_{\min}+s_m(r_{\max}-r_{\min}),\quad |e(L)|=rL,\quad\max|e\prime(u)|=pr',
       'r(sm) = rmin + sm(rmax − rmin);   |e(L)| = rL;   max |e′(u)| = pr'),
     p('r is average growth rate (e.g. °C/h), L is actual growing time in hours, p controls shape. For p=1 the rate is constant. For p=2 the rate grows linearly and reaches twice the average. Final offset means the added error at ramp endpoint, not the final measured value.'),
     t(['6 h ramp, r=0.5 °C/h','p=1','p=2'],[
       ('Error at 3 h','1.5 °C','0.75 °C'),('Final offset at 6 h','3 °C','3 °C'),('Endpoint instantaneous rate','0.5 °C/h','1 °C/h')],[.54,.23,.23]),
     box('Current opt-in','average_rate, rate_time_unit, exponent and optional max_instantaneous_rate are implemented. The robust-scale mode remains default until approximate or documented per-channel rates are selected. Numerical examples are illustrative.'))

page('12  Long-term behavior: drift end and repair',
     'Separate growing duration from total active defect duration',
     t(['Scenario','Error profile','Ground truth'],[
       ('Unresolved','Continues growing until observation-region end.','Drift, with actual ramp duration.'),
       ('Drift → bias','Growing phase reaches an offset; error subsequently stays constant.','Drift phase plus linked bias phase.'),
       ('Recovery','Error returns to zero; may be abrupt or gradual depending on scenario.','Drift and recovery, with any linked gap.'),
       ('Pre-existing','Error already nonzero at recording start.','Underlying onset outside record; observed extent only.')],[.31,.38,.31]),
     h('Illustrative linked episode'),
     p('A temperature sensor develops drift for six hours, reaching +3 °C, then remains miscalibrated by that amount for another six hours. The first six hours are drift; the next six hours are bias. Both belong to the same simulated failure episode. This is plausible as a modeling scenario, not a verified event in our data.'),
     h('Recovery without or with interrupted acquisition'),
     b('Automatic resynchronization/recalibration or correction between samples may cause no gap. Manual repair may stop acquisition if the logger or sensor is taken offline; it does not always do so.',
       'If a repair gap is simulated, choose elapsed downtime according to the acquisition context. Keep the gap linked to the repair/defect instead of calling it independent MCAR.',
       'In Batch, a short within-run interval differs from outdoor monitoring over days. Avoid claiming all sensors are repairable within an arbitrary observation block.'),
     box('AGREED','Apply rate constraints for linear and nonlinear drift. Use documented rates if possible; otherwise approximate explicitly, with source, units, uncertainty and rationale. Keep duration independent of windowing. The exact duration/rate ranges and pre-existing onset design remain open.'))

page('13  Scaling: do we preserve the mean?',
     'Taxonomy §4.6 · This question remains open for the binome',
     h('Current mean-centered equation'),
     e(r'y_i=\mu+k(x_i-\mu),\quad k_\uparrow(s_m)=1.25+1.75s_m,\quad k_\downarrow(s_m)=0.75-0.5s_m',
       'yi = μ + k(xi − μ);   k↑ = 1.25 + 1.75sm;   k↓ = 0.75 − 0.5sm'),
     p('Here μ is the original segment mean. The gain changes deviations around the same mean: larger peaks and deeper valleys for k>1, smaller fluctuations for k<1. It preserves the mean over the affected support (before rounding). The current implementation allows segment_mean or an explicit numeric baseline.'),
     h('Alternative physical gain error'),
     e(r'y_i=kx_i\quad\text{or}\quad y_i=c+k(x_i-c)\text{ for a documented baseline }c',
       'yi = k xi   or   yi = c + k(xi − c), for documented baseline c'),
     t(['Original','Centered gain 2, μ=10','Raw gain 2'],[
       ('8, 10, 12','6, 10, 14','16, 20, 24'),('Mean 10','Mean 10','Mean 20')],[.33,.34,.33]),
     p('The raw gain changes the overall level even without an independent additive bias. It is not necessarily a bias fault: the level change is a consequence of multiplicative gain. A mean-centered distortion avoids that consequence but may not match the physical calibration mechanism.'),
     h('Proposed treatment'),
     b('Retain the current taxonomy equation until the team decides; discuss named centered amplitude distortion versus physical gain error. Both need sufficiently moving original signal and realistic long support scenarios.',
       'A gain present from the start may require a comparable channel or reference. Do not force artificial means or introduce independent bias unless intended.'),
     box('OPEN','Which scaling definition is core? Justify the baseline from sensor physics and how the LLM should discriminate gain, bias and genuine operating changes.'))

page('14  Noise: formula, achieved ratio and calibration',
     'Taxonomy §4.7 · Make noise meaningful without artificially amplifying it',
     e(r'\epsilon_i\sim\mathcal N(0,\sigma_{\rm inj}^2),\quad y_i=x_i+\epsilon_i,\quad q=1.5+1.5s_m',
       'εi ~ N(0, σinj²);   yi = xi + εi;   q = 1.5 + 1.5sm'),
     e(r'z_i=x_i-\operatorname{smooth}(x)_i,\qquad \sigma_{\rm inj}=S_{\rm res}\sqrt{q^2-1}',
       'zi = xi − smooth(x)i;   σinj = Sres √(q² − 1)'),
     p('The smoother estimates the slower signal baseline; residuals are the difference. For independent additive noise, variances add. q is the target total residual variability ratio, not the added-noise multiplier: q=2 implies σinj≈1.73 Sres in the simplified reference formulation.'),
     h('CURRENT · Prepared-pilot special case'),
     e(r'd=\operatorname{std}(z),\quad B=\max(d,f),\quad \sigma_{\rm inj}=\sqrt{(qB)^2-d^2},\quad \hat q=\operatorname{std}(z+\epsilon)/B',
       'd = std(z);   B = max(d,f);   σinj = √((qB)² − d²);   q̂ = std(z + ε)/B'),
     p('f is the resolution/storage-step floor: the smallest distinguishable reported step, not a physical measurement limit. When floor dominates, the achieved ratio compares to B, not the original near-zero variation. The code uses the same clean baseline on both sides. No ratio tolerance is enabled by default.'),
     h('PROPOSED · Fix calibration and visualization'),
     b('Use dataset/channel-specific smoothing timescales; a seven-reading window is not equivalent across Batch and SensorScope. Calibrate residual variability by training operating regimes (e.g. cloudy vs clear sky).',
       'Track requested and achieved ratio, absolute noise, rounding and retry frequency; use a justified tolerance if necessary. Inspect a zoomed trace and error residual plot, not only a long full-series overlay.',
       'Preserve subtle noise cases; do not impose the artificial burst/noise duration boundary. A minimum sample count may be required to estimate variability, not to define a fault class.'),
     box('OPEN','Set per-channel noise magnitudes and meaningful physical lengths. A pure-noise replacement variant is optional, not required for core additive noise.'))

page('15  Flatlines: stuck vs outlier flatline',
     'Taxonomy §§4.8–4.9 · Flatness alone is not a fault',
     h('Stuck at a plausible value'),
     e(r'y_i=x_{i_0-1}\quad\text{throughout the hold interval}', 'yi = x(i0−1) throughout the hold interval'),
     b('Repeat the last good reading immediately before onset. Current hold value must be within P5–P95; require original signal to depart from it by at least the configured movement threshold (default 0.5 S).',
       'AGREED: do not inject on an existing genuine plateau or existing stuck-like region. Choose a region where the true signal moves enough to create a meaningful new defect. Preserve real flatlines as untouched data and useful negative examples.',
       'Length severity is the primary dimension for stuck; a fixed amplitude parameter is not meaningful. Choose elapsed hold duration by dataset, not Wref.'),
     h('Outlier flatline (taxonomy: hard-over)'),
     e(r'v=x_{i_0}+\eta [3+4.5s_m]S,\qquad y_i=v', 'v = x(i0) + η(3 + 4.5sm)S;   yi = v'),
     b('A jump to one extreme level which remains held, unlike an isolated spike. Magnitude and elapsed hold duration vary independently.',
       'Current code permits a global extreme or contextual extreme (outside local, inside global). Contextual outlier flatline is an explicit variant; avoid claiming a statistically rare value is physically impossible.',
       'Use genuine documented failure codes or plausible limits when available. Verify that the held value is not already a plateau; require a materialized change after rounding.'),
     box('Why','Natural zero solar output at night, constant controls or coarse sensor quantization can create flat traces without a fault. Companion/context can establish whether the physical signal should be changing. Do not erase those events just to simplify detection.'))

page('16  Saturation: physical vs artificial clipping',
     'Taxonomy §4.10 · Keep the transfer function, not an invented hardware limit',
     e(r'y_i=\min(U_{\rm cap},\max(L_{\rm cap},x_i))', 'yi = min(Ucap, max(Lcap, xi))'),
     e(r'y_i=U_{\rm cap}+\alpha(x_i-U_{\rm cap})\quad (x_i>U_{\rm cap},\ 0\le\alpha<1)',
       'yi = Ucap + α(xi − Ucap) when xi > Ucap;   0 ≤ α < 1 (soft upper clipping)'),
     h('CURRENT · Two cap sources'),
     b('Hardware cap: requires explicitly provided independent per-channel lower/upper limit metadata. Artificial quantile cap: current preset uses upper Q(0.95−0.25s) or lower Q(0.05+0.25s), one-sided by default; soft coefficient 0 is hard clipping.',
       'Validation checks that at least three consecutive original values cross the same cap, and all in-range values follow the original. Actual effect mask covers only changed values.'),
     h('AGREED · Quantile ≠ hardware'),
     p('Never report a training quantile, raw maximum or minimum as the device’s actual limit. A deliberately simulated narrower measurement range is an artificial scenario, named and justified separately.'),
     t(['Evidence in local context','Interpretation'],[
       ('SensorScope design −20 to 60 °C','Nominal station design range; verify deployed sensor configuration. It does not justify checker’s earlier −25 to 30 °C range.'),
       ('Intel light: discrete resolution / reported code range','Relevant to quantization; do not assume a physical environmental limit from reported maxima.'),
       ('Solar irradiance / PV','Fast cloud transitions and inverter clipping may be legitimate. Clear-sky curve is not a hard physical maximum.')],[.43,.57]),
     box('OPEN','Which channels have reliable true limits and enough cap crossing? Use supported hardware scenarios and/or explicitly artificial clipping; do not force saturation on every dataset. No new numeric hardware cap is approved.'))

page('17  Missingness: rate, eligibility and MCAR',
     'Taxonomy §4.11 · Keep the current engine; no complete redesign',
     e(r'K=\lfloor rN_{\rm eligible}+0.5\rfloor,\qquad r(s_m)=0.02+0.28s_m',
       'K = floor(r × Neligible + 0.5);   r(sm) = 0.02 + 0.28sm'),
     p('An eligible target is finite, original/scorable, and not previously erased. Native NaNs, absent records and reconstructed values are not newly injected losses. For pointwise MAR eligibility also requires observed drivers; block/Markov onsets require driver evidence, but outage can continue through driver absence.'),
     h('Example: distinguish the denominators'),
     t(['300 scheduled slots','Count'],[('Already missing','40'),('Reconstructed, not eligible','10'),('Eligible recorded originals','250'),('Artificial loss at r=16%','40 new losses'),('Final missing after injection','80/300 = 26.7% (explicit NaNs)')],[.66,.34]),
     p('If this is pointwise MAR and only 200 of the 250 originals have observed drivers, the current denominator becomes 200, so the 16% request removes 32; report both 32/200 and 32/250.'),
     h('MCAR and point selection'),
     b('Pointwise exact count: select K eligible positions uniformly without replacement; adjacent selected records are allowed.',
       'Isolated: no neighboring synthetic losses and no adjacency to native NaNs within support. Proposed: check neighboring expected slots and support boundaries too.',
       'Block: random onset independent of values, then mask eligible target records through span. Native missingness is preserved; overlapping spans or final truncation can change newly missing count.'),
     box('AGREED','Unknown native missing causes stay unknown. Expected absence (maintenance, before installation, normal planned shutdown) is not automatically a defect. Explicit NaN vs removed record are distinct representations, with original source identity stored privately.'))

page('18  MAR: exact algorithm and driver selection',
     'Conditional dependence on observed information, not automatic discovery of a real cause',
     h('Inputs and score'),
     b('Choose target, observed cause_channel(s), optional positive weights normalized to sum one, cause_sides high/low per driver, slope α, missingness rate and pattern. The target itself is not a MAR driver.',
       'Align observed driver at or before target time (no future lookahead; default max age two median driver intervals). Exclude missing or reconstructed drivers; protect evidence from other injections.'),
     e(r'z_{ij}=\frac{w_{ij}-\bar w_j}{\operatorname{sd}(w_j)},\quad a_i=\alpha\sum_j\lambda_j\eta_j z_{ij}',
       'zij = (wij − meanj)/SDj;   ai = α Σj λj ηj zij'),
     p('Standardize each driver separately on eligible aligned observations. Direction ηj = +1 for high values favoring missingness, −1 for low. Default α = 2; it is specified, not learned automatically. Constant/cancelling scores are rejected; high correlation is diagnostic, not a prohibition.'),
     h('Two rate-control modes'),
     e(r'P_i=\log\!\left(\frac{u_i}{1-u_i}\right)-a_i,\quad u_i\sim U(0,1)', 'Pi = log(ui/(1−ui)) − ai;   ui ~ Uniform(0,1)'),
     p('Exact mode selects the K smallest priorities; larger scores favor selection. There is no intercept calibration. A shared intercept would not change ordering.'),
     e(r'p_i=\max\{\sigma(\beta+a_i),\,f\},\quad \frac{1}{N}\sum_i p_i=r', 'pi = max(sigmoid(β + ai), f);   mean(pi) = r'),
     p('Expected mode solves β by bisection (default MAR floor f=min(0.01,r/2)), then draws each point using its probability. Realized count varies. Optional rejected-sample rate tolerance changes accepted distribution; report retries. Never reshape a dependent mask afterward.'),
     box('Driver review','Saved pilot selected PY23 for Batch, RH for Eye2Sky and humidity for SensorScope; these prove only synthetic association. Choose observed, plausible drivers deliberately and report matched coverage. User-provided or meaningful simulated context is allowed.'))

page('19  MNAR and temporal patterns',
     'Soft value-dependent missingness; TSGap-inspired local implementation',
     e(r'z_i=(x_i-\bar x)/\operatorname{sd}(x),\quad a_i=\alpha z_i\ \text{(upper)},\ -\alpha z_i\ \text{(lower)},\ \alpha|z_i|\ \text{(extreme)}',
       'zi = (xi − mean)/SD;   ai = αzi (upper), −αzi (lower), α|zi| (extreme)'),
     p('Use original target values before masking, then the same exact-count or expected-rate selection as MAR. Default slope α=2, upper tail in the pilot. Current mean/std differs from the taxonomy’s quantile-centered robust-scale form. A center shift alone does not alter exact priority ranks; scale affects dependency strength.'),
     box('AGREED','No mandatory deterministic hardware-limit MNAR. Keep soft default. Legacy threshold mode is explicitly selectable for reproduction; a quantile is an artificial threshold, not a real sensor limit.'),
     t(['Pattern','Current behavior / recommendation'],[
       ('Pointwise / isolated','All mechanisms; exact budgets, pointwise also expected mode. Core. Taxonomy isolated 1–10%, current shared 2–30%; use pattern-specific ranges if justified.'),
       ('Block / recurring random','All mechanisms; score-dependent starts for MAR/MNAR; spans may continue regardless of driver. Core.'),
       ('Markov / Gilbert–Elliott','Markov dependent onset and persistence; G–E value-independent good/bad states. Expected count, optional.'),
       ('Decay / monotone','Time-weighted / terminal tail; value-independent time pattern is not strict MCAR if time is a covariate.'),
       ('Periodic / terminal','Generic scheduler supports periodic and unresolved; mechanism-conditioned variants incomplete. Taxonomy duty cycle / tail 5–30%; defer unless meaningful.'),
       ('Whole / multi-channel','Generic support exists; true synchronized joint blackout requires common physical interval and shared cause. Independent masks are not blackout.')],[.31,.69]),
     p('The code integrates TSGap-inspired pattern ideas in NumPy; it is not a runtime TSGap dependency. Pattern and mechanism must be reported separately. Dependence in block or Markov is on onset, not necessarily every missing point.'))

page('20  Missingness: approved duration and rate fixes',
     'Two final decisions from today; avoid another injection-library redesign',
     h('CURRENT · Coupled parameters'),
     t(['severity','New missing rate','Nominal block length'],[
       ('0.2','7.6%','6 records'),('0.5','16.0%','11 records'),('0.8','24.4%','16 records')],[.26,.37,.37]),
     h('AGREED · Separate rate and block length'),
     b('The rate is the new-loss budget; block duration defines an outage span. Set independently. Increasing rate may require more blocks rather than longer individual outages.',
       'Current block_length maps through magnitude severity in the transform. Setting only severity_duration does not decouple it; expose explicit duration or range controls. block_density is the fraction of new-loss budget assigned to blocks; the remainder is pointwise.',
       'Exact-count patterns respect the new-loss count when feasible; stochastic Markov/Gilbert–Elliott preserve their state evolution and expected rate. Do not trim or add isolated points afterward to force exact counts.'),
     h('AGREED · Physical time'),
     b('Twenty missing expected slots correspond to approximately 20 s in Batch and 40 min in SensorScope. Define meaningful gap durations from actual sampling/acquisition schedule. Irregular streams require physical-time support or a documented expected grid.',
       'Store requested/achieved count, eligible and triggerable denominators, artificial and combined gap lengths, starts, elapsed outage duration and final observed fraction. A masked span can cross native gaps, merge or end early.',
       'Exclude an infeasible request rather than quietly changing mechanism, budget or duration. Do not ban entire high-missing datasets automatically; assess feasible training supports.'),
     box('Recommendation','Core: pointwise, isolated, block. Keep stochastic patterns for optional experiments. Do not spend more time searching libraries or discovering drivers automatically. Mechanism identifiability and missingness localization should be evaluated separately.'))

page('21  Timestamp defects: symptom is not cause',
     'Taxonomy §4.12 · Preserve original identity, true time and acquisition order',
     h('What the checker can actually observe'),
     t(['Observed fact','Possible explanations (not automatic labels)'],[
       ('Explicit NaN','Missing value / invalid recording field / intentionally unavailable measurement.'),
       ('Absent expected timestamp','Missed acquisition, forward clock shift, planned inactivity or acquisition convention.'),
       ('Repeated timestamp','Retransmission, duplicated row, backward clock shift or multiple measurements recorded at same time.'),
       ('Chronological reversal','Wrong file order, clock reset/correction, renewed counter period or ambiguity.')],[.37,.63]),
     b('AGREED: detect observable facts, not inferred causes. For natural data, require external evidence before assigning clock shift or loss mechanism. A gap in timestamps need not mean any observation was lost.',
       'For prepared copies: remove an exact repeated record only when redundancy established; preserve conflicting identities and mark moment ambiguous. Sort only when demonstrably file-order issue; separate unresolved clock periods without deleting their data.',
       'For injected cases: store known generating defect separately from consequences. A clock shift inducing repeats/gaps does not automatically become three independent injected defects.'),
     h('Integrity'),
     p('Timestamp transformations should preserve values and record IDs; true timestamps and acquisition order remain private ground truth. Duplicates add rows. Sorting corrupted output may hide chronological reversals, so preserve explicit acquisition order and evaluate reversal in that order.'),
     box('AGREED','Do not universally reject duplicates or reversals induced by plausible clock steps; permit and label them by scenario. Keep strict ordering and no collisions for variants specifically defined as order-preserving, such as bounded jitter.'))

page('22  Fixed clock shift: onset and constraints',
     'Taxonomy §4.12 · Constant timestamp displacement, unchanged values',
     e(r't_i^\prime=t_i+\eta\Delta,\quad\Delta=(\operatorname{round}(1+9s_m)+0.5)\Delta_{\rm step}',
       'Legacy: ti′ = ti + ηΔ;   Δ = (round(1+9sm) + 0.5) Δstep'),
     t(['Constraint','Decision'],[
       ('Mandatory half-step','REMOVE. Real clocks can shift by integer or fractional multiples. Existing fractional_offset can be 0; pilot still favors half-step.'),
       ('Cap ≤10% of shortest window','REMOVE. Not implemented and not realistic. Choose offsets independently of LLM windows.'),
       ('Median gap for irregular sampling; P95 floor','Median or explicit time offset retained. P95 minimum not implemented; proposal not to impose it universally.'),
       ('Reject collisions/reversals','RELAX for explicit scenarios. Forward shift may create apparent missing times; backward may repeat/reverse times.')],[.38,.62]),
     h('Three realistic onset scenarios'),
     b('Pre-existing clock offset from recording start; independent timing evidence may be needed.',
       'Clock step during collection that persists. E.g. reset, clock synchronization or logging convention change; both signs can occur.',
       'Temporary shift followed by correction. Automatic or manual correction can occur without outage or with a linked interruption. Do not assume every manual correction stops recording.'),
     box('Current vs pending','Fixed shift supports signed and absolute offsets, but prepared pilot uses positive, unresolved shift with default no-collision/no-reorder. Update scenario selection and policy, not merely turn off every validator. Record the true order and actual offset after encoding.'))

page('23  Timestamp jitter and progressive offset',
     'Retain bounded-jitter integrity; calibrate elapsed-time clock rates',
     h('Jitter'),
     e(r't_i^\prime=t_i+d_i,\quad d_i\sim\mathcal N(0,[(0.05+0.4s_m)\Delta_{\rm step}]^2)',
       'ti′ = ti + di;   di ~ N(0, [(0.05 + 0.4sm) Δstep]²)'),
     b('Taxonomy regular bound: |di|≤0.5 step. Irregular: clip to 0.45 times local minimum adjacent gap. Code uses a default 0.45 local bound for both, clip/redraw, encoded change/bound checks. Retain no collisions/reversals for this variant.',
       'Irregular IQR-gap increase ≥1.5× not implemented. PROPOSED: do not universally enforce; zero or already large baseline IQR makes ratio misleading. Report actual displacement and gap variability, accounting for precision.'),
     h('Clock drift'),
     e(r't_i^\prime=t_i+\eta\rho(s_m)(t_i-t_0),\qquad \rho(s_m)=10^{-4+2s_m}',
       'ti′ = ti + ηρ(sm)(ti − t0);   ρ(sm) = 10^(−4 + 2sm)'),
     p('This is drift of recorded time, not measured values. At s=0.5, ρ=0.001 (1000 ppm), so 1000 s produces 1 s offset. Rate is a signed fractional clock error; code supports fractional or ppm units. Choose plausible rates and a meaningful elapsed duration, independent of windows.'),
     h('Time stretching (optional)'),
     e(r't_i^\prime=t_0+f(t_i-t_0),\quad f=1.5+3.5s_m', 'ti′ = t0 + f(ti − t0);   f = 1.5 + 3.5sm'),
     p('Same measurements reassigned in time, appearing slower for f>1. Generator is feature-gated and was not exercised in pilot. Faster variants may be considered with justification. Do not imply new acquisitions or deletion merely from relabeling.'),
     box('Pending','Dedicated duration and rate calibration for drift; validate actual nonzero change after encoding. Smaller rates may require long supports; retain intentionally subtle cases rather than universal observability thresholds.'))

page('24  Timestamp duplicates, near copies and DST',
     'Retain record identity; distinguish true copies from conflicts',
     t(['Variant','Status and action'],[
       ('Exact duplicate','Implemented. Add copied record at same time; fraction r=0.01+0.09s. Prepared pilot enabled. Keep original identity/provenance.'),
       ('Near duplicate','Implemented but not pilot. Offset magnitude default 0.01–0.09× local gap. Taxonomy <0.1 step; enforce after encoding. Configure copy fraction rather than null default copying all selected rows.'),
       ('Conflicting duplicate','AGREED add. Same recorded time, different values. Occurs naturally; generator not implemented. Preserve both identities, specify plausible corruption and mitigation truth.'),
       ('Repeated blocks','Optional extension; no dedicated generator required now.')],[.33,.67]),
     h('Daylight-saving / invalid time'),
     e(r't_i^\prime=t_i+h,\qquad h\in\{-1,+1\}\ \textrm{hour}', 'ti′ = ti + h;   h = −1 or +1 hour'),
     b('Taxonomy optional single event, no severity knob. Code has a feature-gated fixed-hour offset with valid time-zone metadata; does not verify actual transition and did not appear in the saved pilot.',
       'PROPOSED: use DST label only when data’s actual civil-time convention and corresponding transition are applicable (UTC data alone do not prove a DST error). Preserve actual documented offset, not arbitrary severity scaling.',
       'Malformed/impossible date strings are not implemented; defer unless raw encoding and evaluation preserve them. Do not treat ordinary parse errors as a numeric shift.'),
     box('Why exactness matters','For exact/near/conflicting duplicates, evaluate added records and mitigation using original record identities. A near copy that rounds to the same timestamp is no longer a nonzero-offset near copy. Distinguish accidental chronological overlap from intentionally duplicated records.'))

page('25  Revised pilot and implementation plan',
     'Do not regenerate everything until the targeted revisions are ready',
     h('Verified existing pilot (training only)'),
     t(['Mechanism / result','Saved count'],[
       ('All accepted / planned','849 / 873; 24 unavailable'),('MCAR','36 accepted'),('MAR','54 accepted'),('MNAR','36 accepted'),('Exact missing-count checks','126 / 126 match requested count'),('Current injector unit tests (earlier review)','309 / 309 passed')],[.61,.39]),
     p('The earlier pilot has 42 cases per pointwise/isolated/block pattern overall. This proves exact count for those saved examples, not natural realism or correct LLM classification. No missingness cases in Intel or Utrecht in that pilot; not a permanent ban.'),
     h('Priority checklist'),
     b('1. Implement approved eligibility/validator fixes: glitch source range, remove burst/noise artificial guard, restrictions by defect type, timestamp consequence policy and provenance.',
       '2. Decouple missingness rate and elapsed block duration. Integrate boundary checks and realized severity metadata. Keep existing mechanism engine.',
       '3. Calibrate channel-specific reference, local/smoothing timescales, drift rates, magnitude and physical durations; select realistic recovery and context scenarios.',
       '4. Add conflicting duplicates and targeted timestamp/recovery cases. Validate exact or expected rates correctly; run regressions for allowed and forbidden scenarios.',
       '5. Run compact training-only revised pilot with paired untouched/corrupted traces, zoom, residual or offset trace, missingness mask and driver/context. Keep independent splits, no synthetic overlap first, native gaps/events retained. Separate short and long episode rates for later corpus generation.'),
     box('Next research phase','Evaluate detection/localization/classification and mitigation on paired data. Use blind windowing after injection; 300 is an initial LLM window baseline, not an injection duration constraint. Preserve held-out test groups and event controls.'))

page('26  Open choices and evidence register',
     'A short decision agenda, not another full redesign',
     t(['Remaining choice','Concrete next action'],[
       ('Dataset-specific numerical ranges','Train-only calibration; document rates, cadence, resolution, regime and real or estimated provenance. No fabricated physical limits.'),
       ('Scaling definition','Agree centered amplitude distortion vs physical gain (both named if supported).'),
       ('Context generation','Choose meaningful simulated scenarios and matched without-context controls; do not expose labels or clean target.'),
       ('Clock / recovery variations','Decide core subset and justified durations; defer optional DST, repeated blocks and unsupported scenarios.'),
       ('Noise and burst dynamics','Determine timescales and useful diagnostics; preserve ambiguity rather than force arbitrary separations.')],[.35,.65]),
     h('Local evidence consulted'),
     b('Taxonomy_and_Injection_Protocol.pdf: §§2.3, 3.2–3.6, 4.1–4.12; especially printed pp. 9–16. Original source remains unchanged.',
       'dataset_preparation/TEAM_DECISIONS.md; reports/INJECTION_FIXES_REVIEW.md and reports/TIMESTAMP_CONSTRAINT_REVIEW.md (relative to dataset_preparation).',
       'defect_injection/src/tsdq: values.py, value_checks.py, missingness.py, availability.py, composition.py, config.py, scheduler.py; presets/pdf_v1.yaml and prepared_datasets.yaml.',
       'defect_injection/docs/missingness.md, value_defects.md; scripts/run_phase1_pilot.py; results/phase1_pilot_verified/cases.csv, missingness_rate_verification.csv and ground-truth target metadata.',
       'dataset_preparation/dataset_context: local metadata summaries and evidence register. These require validation before treating a nominal specification as a deployed hardware constraint.'),
     box('Final status','This document records discussion through 31 December 2026. Approved directions are recorded in team notes. It does not change the injector, original taxonomy or earlier pilot. All examples of numeric physical limits/ranges are illustrative unless independently supported.'))


def tex_escape(s):
    repl = {'\\':r'\textbackslash{}','&':r'\&','%':r'\%','$':r'\$','#':r'\#','_':r'\_',
            '{':r'\{','}':r'\}','~':r'\textasciitilde{}','^':r'\textasciicircum{}',
            '≤':r'\(\le\)','≥':r'\(\ge\)','≠':r'\(\ne\)','→':r'\(\to\)',
            '×':r'\(\times\)','−':'-','°':r'\textdegree{}','μ':r'\(\mu\)','α':r'\(\alpha\)',
            'β':r'\(\beta\)','π':r'\(\pi\)','Δ':r'\(\Delta\)','η':r'\(\eta\)','ρ':r'\(\rho\)',
            '≈':r'\(\approx\)','–':'--','—':'---','’':"'",'“':'``','”':"''",'·':r'\textperiodcentered{}'}
    repl.update({chr(0x3c3):r'\(\sigma\)',chr(0xa7):r'\S{}','_':r'\_\allowbreak{}','/':r'/\allowbreak{}'})
    return ''.join(repl.get(ch,ch) for ch in s)


def make_tex(path):
    # The supplied taxonomy is a PDF, not an editable .tex template.
    # Reproduce its article typography and academic structure.
    lines = [
        r'\documentclass[11pt,a4paper]{article}',
        r'\usepackage[a4paper,margin=24mm,headheight=14pt,headsep=11pt,footskip=24pt]{geometry}',
        r'\usepackage[T1]{fontenc}',
        r'\usepackage[utf8]{inputenc}',
        r'\usepackage{lmodern,amsmath,amssymb,booktabs,array,longtable,textcomp}',
        r'\usepackage{fancyhdr}',
        r'\usepackage[hidelinks]{hyperref}',
        r'\hypersetup{pdftitle={Time-Series Data-Quality Defects: Injection Review and Revised Protocol}}',
        r'\setlength{\parindent}{0pt}',
        r'\setlength{\emergencystretch}{2em}',
        r'\setlength{\parskip}{4pt plus 1pt minus 1pt}',
        r'\setlength{\tabcolsep}{4pt}',
        r'\setlength{\LTpre}{5pt}',
        r'\setlength{\LTpost}{5pt}',
        r'\renewcommand{\arraystretch}{1.12}',
        r'\setcounter{tocdepth}{2}',
        r'\raggedbottom',
        r'\pagestyle{fancy}\fancyhf{}',
        r'\fancyhead[L]{\small Time-series data-quality defects: injection review and revised protocol}',
        r'\fancyfoot[C]{\thepage}',
        r'\renewcommand{\headrulewidth}{0.4pt}',
        r'\makeatletter',
        r'\renewcommand\section{\@startsection{section}{1}{\z@}{-3.1ex plus -.75ex minus -.2ex}{1.2ex plus .2ex}{\normalfont\large\bfseries}}',
        r'\renewcommand\subsection{\@startsection{subsection}{2}{\z@}{-2.5ex plus -.7ex minus -.2ex}{0.9ex plus .2ex}{\normalfont\normalsize\bfseries}}',
        r'\renewcommand\subsubsection{\@startsection{subsubsection}{3}{\z@}{-1.7ex plus -.4ex minus -.2ex}{0.5ex plus .2ex}{\normalfont\normalsize\bfseries}}',
        r'\makeatother',
        r'\newcommand{\blocktitle}[1]{\subsubsection*{#1}}',
        r'\newcommand{\callout}[2]{\par\medskip\noindent\textbf{#1.}\enspace #2\par}',
        r'\begin{document}',
        r'\hypersetup{pageanchor=false}',
        r'\begin{titlepage}',
        r'\thispagestyle{empty}',
        r'\begin{center}',
        r'\vspace*{0.235\textheight}',
        r'{\LARGE\bfseries Time-Series Data-Quality Defects:\\[0.4em] Injection Review and Revised Protocol\par}',
        r'\vspace{1.8em}',
        r'{\large Consolidated discussion and implementation decisions\par}',
        r'\vspace{1.1em}',
        r'31 December 2026',
        r'\end{center}',
        r'\end{titlepage}',
        r'\pagenumbering{arabic}',
        r'\hypersetup{pageanchor=true}',
        r'\tableofcontents',
        r'\clearpage',
    ]
    major = {
        0: 'Purpose and scope',
        1: 'Common injection and evaluation rules',
        6: 'Point-wise and burst defects',
        10: 'Long-term value defects and noise',
        15: 'Flat-line and saturation defects',
        17: 'Missing values',
        21: 'Timestamp defects',
        25: 'Implementation plan and unresolved decisions',
    }
    for ix,(title,sub,blocks) in enumerate(pages):
        if ix == 26: lines.append(r'\clearpage')
        if ix in major:
            lines.append(r'\section{'+tex_escape(major[ix])+'}')
        if ix:
            lines.append(r'\subsection{'+tex_escape(title.split('  ',1)[-1])+'}')
            lines.append(r'\emph{'+tex_escape(sub)+r'}\par\nopagebreak[4]')
        else:
            # The generated table of contents supersedes the old fixed-page map.
            blocks = [block for i,block in enumerate(blocks) if not (
                (block[0]=='heading' and block[1]=='Reading map') or
                (block[0]=='table' and block[1][0]=='Pages'))]
        for kind,*args in blocks:
            if kind=='heading':
                lines.append(r'\blocktitle{'+tex_escape(args[0])+'}')
            elif kind=='paragraph':
                lines.append(tex_escape(args[0])+r'\par')
            elif kind=='bullets':
                lines.append(r'\begin{itemize}\setlength{\itemsep}{2pt}\setlength{\parsep}{0pt}')
                if ix == 26: lines.append(r'\raggedright')
                lines.extend(r'\item '+tex_escape(x) for x in args[0])
                lines.append(r'\end{itemize}')
            elif kind=='equation':
                eq=args[0]
                # Break long displays at semantic boundaries.
                if len(eq)>100:
                    parts=eq.split(r'\qquad ')
                    if len(parts)==1: parts=eq.split(r'\quad ')
                    if len(parts)>1:
                        eq=r'\begin{gathered}'+r'\\[2pt]'.join(parts)+r'\end{gathered}'
                lines.extend([r'\begin{equation}',eq,r'\end{equation}'])
            elif kind=='callout':
                lines.append(r'\callout{'+tex_escape(args[0])+'}{'+tex_escape(args[1])+'}')
            elif kind=='table':
                headers, rows, widths=args
                widths=widths or [1/len(headers)]*len(headers)
                spec=''.join(r'>{\raggedright\arraybackslash}p{\dimexpr '+f'{w:.4f}'+r'\linewidth-2\tabcolsep\relax}' for w in widths)
                head=' & '.join(r'\textbf{'+tex_escape(v)+'}' for v in headers)+r'\\ \midrule'
                lines.extend([r'\par\smallskip\noindent\begin{minipage}{\linewidth}\small',r'\begin{tabular}{@{}'+spec+r'@{}}',r'\toprule',head])
                lines.extend(' & '.join(tex_escape(v) for v in row)+r'\\' for row in rows)
                lines.extend([r'\bottomrule',r'\end{tabular}',r'\end{minipage}\par\smallskip'])
    lines.append(r'\end{document}')
    path.write_text('\n'.join(lines)+'\n',encoding='utf-8')


if __name__=='__main__':
    OUT.mkdir(parents=True,exist_ok=True)
    source=OUT/(STEM+'.tex')
    make_tex(source)
    tectonic=shutil.which('tectonic')
    if not tectonic:
        raise SystemExit(f'Wrote {source}; compile with a LaTeX engine (e.g. latexmk -pdf).')
    subprocess.run([tectonic, '--outdir', str(OUT), str(source)], check=True)
    print(f'Compiled {source} to PDF.')
