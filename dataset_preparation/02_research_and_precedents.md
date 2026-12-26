# Research and precedents

This page summarises six research notes. The notes hold the citations, page numbers and access problems. Statements marked **(reported)** come from a note and were not re-checked by us against the source.

## How earlier work obtained its "clean" reference

| Strategy | Example | What it proves |
|---|---|---|
| Accept the data, measure relative change | [SensorFault-Bench 2026](https://arxiv.org/pdf/2605.10822) | Nothing about native defects, but the comparison is fair |
| Look at the plots | [Sharma et al. 2010](https://doi.org/10.1145/1754414.1754419); [de Bruijn et al. 2016](https://www.scitepress.org/Papers/2016/56379/56379.pdf) | No large or long faults |
| Use a quality-controlled archive | [Graybeal et al.](https://ams.confex.com/ams/pdfpapers/41232.pdf) | Largest errors removed |
| Compare with a second instrument | [Wang et al. 2017](https://arxiv.org/pdf/1707.03682) | No drift relative to that instrument |
| Record under known conditions | [Balaban et al. 2009](https://ntrs.nasa.gov/api/citations/20090033812/downloads/20090033812.pdf) | State of the machine is known |
| Simulate | [Venema et al. 2012](https://cp.copernicus.org/articles/8/89/2012/cp-8-89-2012.pdf) | True by construction, less realistic |

Most work uses the first two. De Bruijn et al., who prepared our Intel and SensorScope files, state that the result is "still not entirely guaranteed to be free of all faulty readings". Wang et al. rejected public deployments for drift work for this reason and built their own testbed.

**What we took from this.** We do not claim clean data. For each defect we ask only whether a native defect *of the same kind* could spoil the label.

## Why an unknown constant error is often harmless

Suppose a sensor always reads 1.5 °C high. We add 3 °C from 14:00 onward. The label "a 3 °C step at 14:00" is still exact.

Suppose instead we shift the whole window and ask the model to compare it with a second station. The answer now depends on the 1.5 °C we did not know about.

So a defect that starts *inside* the window needs a sensor that does not change by itself during the window. A defect present *from the start* needs an independent reference. This one distinction decides most of the eligibility matrix. It is our own derivation, not a published result.

## Precedents per defect

| Strength | Defects | Typical source |
|---|---|---|
| Strong: two or more independent studies on real data | spike, bias, linear drift, scaling, noise, stuck, hard saturation, MCAR, block | Sharma; Balaban; Venema; SensorFault-Bench; [NREL clipping study](https://www.nrel.gov/docs/fy22osti/78954.pdf) |
| Moderate | quadratic, ending and temporary drift; hard-over; soft saturation; MAR; MNAR; shift; jitter; rate change; exact duplicates; several channels missing | [ICU missingness study](https://arxiv.org/pdf/2510.24217); [NREL time-shift study](https://www.nrel.gov/docs/fy23osti/85699.pdf); [Fang et al. 2022](https://vldb.org/pvldb/vol15/p1848-song.pdf) |
| Weak: one study, or synthetic signals only | glitch, bursts, periodic and terminal gaps, whole channel, daylight saving | [Lai et al. 2021](https://datasets-benchmarks-proceedings.neurips.cc/paper_files/paper/2021/file/ec5decca5ed3d6b8079e2e7e7bacc9f2-Paper-round1.pdf); [TSQAgent](https://arxiv.org/pdf/2606.03629) |
| None found | slow clock drift, near-duplicate records, invalid times, splitting bursts into global and contextual | – |

"None found" means our search did not find one. All ratings are **(reported)**.

Formulas not to copy:
- Multiplying a value by 1.5 to make a spike. It does nothing at 0 °C or at night, and depends on the unit.
- The fault files shipped with Intel and SensorScope. Their "bias" is a frozen constant and their "drift" is a noisy step. One ramp reaches +517 °C.

## Critiques that affect our metrics

- Seeded errors give a good detection rate but a poor false-alarm rate, because a flag on an untouched cell may be a real native error ([Durre et al. 2008](https://ncei.noaa.gov/pub/data/ghcn/daily/papers/durre-etal2008.pdf)). Hence the untouched twin of every window.
- Popular benchmarks contain wrong labels ([Wu and Keogh](https://arxiv.org/pdf/2009.13807)).
- Real events cannot be told from faults by shape alone. Every credible study uses outside evidence, such as neighbours or weather records. Hence our confirmed-event list.

## Dataset findings from the literature

| Dataset | Main findings (reported unless we measured them) |
|---|---|
| Eye2Sky | Values are one-minute means stamped at the end of the minute, in UTC. The network paper gives no calibration date or uncertainty. New calibration values were loaded on 1 February 2023. [Note 01](research_notes/01_eye2sky.md) |
| Utrecht | A sensor wired into the inverter's output cable, about one reading per 2 s. The datasheet gives no accuracy. The filter script never interpolates, and needs 21 equal values to call a sensor stuck. The published script is not the exact version that made the files. [Note 02](research_notes/02_utrecht_pv.md) |
| Batch | "Normal" means no anomaly an expert judged relevant. The authors added sensor noise and a 0.02 °C/s ramp in software during some anomalous runs. [Note 03](research_notes/03_batch_distillation.md) |
| Intel | No accuracy guarantee from the publisher. Temperature codes match a Sensirion SHT11-type part. Battery failures come weeks after the week we use. [Note 04](research_notes/04_intel_sensorscope.md) |
| SensorScope | Sensors were compared with reference stations before deployment. No check after it is reported. The ten "clean" stations were chosen because they had many faults (Nguyen et al. 2013). Published fault rates often quoted for "SensorScope" belong to a different deployment in Lausanne. [Note 04](research_notes/04_intel_sensorscope.md) |

## Open questions for data owners

Nobody was contacted. These questions would settle most open points.

- **Eye2Sky (DLR):** Which photodiode unit ran before and after 1 February 2023? Does the 27 February entry concern OLUOL? When was the humidity sensor last calibrated?
- **Batch authors:** Why is the interpolation flag 0 in three binary runs? Where do the FYI702 values in those runs come from? What causes the PDI701 zero offset?
- **Utrecht authors:** How were logger clocks synchronised? Is a meter calibration record available?

## Not accessible

The notes list every source that was blocked or only partly read. The most relevant are Hubbard et al. 2005, McColl et al. 2014 (abstract only), Jan et al. 2017 and Geuder et al. 2012.
