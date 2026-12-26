# Declared screening of Intel Lab and SensorScope Grand St Bernard (original deployments and the de Bruijn "clean" files)

**Labels.** Text in quotation marks is quoted from the source. LOCAL = computed for this note from the public release or our copy, read-only. Everything under "Inferences" is our reading. "No statement found" means we searched the listed sources and found nothing; it does not mean the step was not done.

| Key | Source | Read |
|---|---|---|
| dB16 | [de Bruijn et al. 2016, SENSORNETS, pp. 185-195](https://www.scitepress.org/Papers/2016/56379/56379.pdf) | full text |
| REL | [Release v3, 55 MB, with readme](https://www.dropbox.com/s/l98aln9g87caatk/datasets-release-v3.zip?dl=0) and [Java injection library](https://www.dropbox.com/s/jx4po6e9ufom1v4/FaultInjection_lib.zip?dl=0) | readme, code (not run) |
| PAGE | [Authors' dataset page, archived 2016-12-18](http://web.archive.org/web/20161218080245/http://tuananh.io:80/datasets/) | full |
| Ng13 | [Nguyen, Bucur, Aiello, Tei 2013, SoICT, pp. 234-241](https://pure.rug.nl/ws/files/2402756/2013ProcSoICTNguyen.pdf) (three of the four dB16 authors) | full text and figures |
| MIT | [Intel Lab Data page](http://db.csail.mit.edu/labdata/labdata.html) | full |
| ZEN | [Sensorscope Data, Zenodo 2654726](https://zenodo.org/records/2654726) | Grand St Bernard archives only |
| WEB | [SensorScope download page, archived 2007](http://web.archive.org/web/20071120015326/http://sensorscope.epfl.ch:80/index.php/Environmental_Data), [deployment page, archived 2007-10-21](http://web.archive.org/web/20071021021717/http://sensorscope.epfl.ch:80/index.php/Grand-St-Bernard_Deployment) | full |
| Ba08 | [Barrenetxea et al. 2008, SenSys](https://gsfr.github.io/pdf/sensys2008.pdf) (PDF page numbers) | relevant sections |
| In10 | [Ingelrest et al. 2010, TOSN 6(2):17](https://gsfr.github.io/pdf/tosn2010.pdf) | relevant sections |
| DD11 | [Dereszynski & Dietterich, TOSN 8(1), 2011, preprint](https://web.engr.oregonstate.edu/~tgd/publications/dereszynski-dietterich-spatiotemporal-models-for-data-anomaly-detection-in-dynamic-environmental-monitoring-campaigns-tosn2010preprint.pdf) (preprint page numbers) | relevant sections |
| Bo16 | [Bosman 2016, PhD thesis, TU Eindhoven](https://pure.tue.nl/ws/files/31668745/20160912_Bosman.pdf) | sections 1.2, 4, 5 |
| Sh10 | [Sharma, Golubchik, Govindan 2010](https://qed.usc.edu/papers/SharmaGG10.pdf) (local PDF used) | relevant sections |
| Ni09 | Ni et al. 2009, TOSN 5(3):25 (local PDF "Sensor Network Data Fault Types.pdf") | relevant sections |
| Ko05 | [Koushanfar & Potkonjak 2005, IEEE Sensors](http://web.cs.ucla.edu/~miodrag/papers/Koushanfar_Sensors_2005.pdf) | full text |
| Re25 | [Restat et al. 2025, Data Cleaning of Data Streams](https://arxiv.org/pdf/2507.20839) | section 5 |
| SHT1x / SHT7x | [SHT1x datasheet v4.1](https://courses.cs.tau.ac.il/0368-4166/docs/TelosB/SHT11.pdf), [SHT7x datasheet](https://www.eol.ucar.edu/isf/facilities/isff/tram/doc/sht75.pdf) | relevant sections |

**Seven new results**

1. The ten SensorScope stations are the ten **faulty** ones. Ng13 selected them because they "suffer from various faulty readings of more than one type"; the other 13 are "almost correct".
2. The value -1.000 °C is a documented fault code: a 0-voltage reading that the conversion stores as -1 (DD11 p.5). Clean files still contain it.
3. The end of each SensorScope clean file is the last sample before the first -1 (eight stations) or -23.7 °C (station 18) fault. Station 9 has a 15-minute gap in between.
4. In Ng13, "bias" means a flat line at -1 and "drift" a plateau near -25 °C. Those labels say nothing about true bias or slow drift.
5. Station 15 runs 1.6-3.6 °C (daily median, up to 5.3 °C in single hours) warmer than other stations from 25 to 28 September, inside its clean file. No source flags it.
6. The dB16 statement that Intel week one was free of long faults "for all nodes" is not true of all 54 motes: mote 15 shows 122.153 °C on 2-3 March. The ten chosen motes are not affected.
7. Station coordinates and altitudes, the monitoring (voltage) files and the injection source code, which were gaps in note 04, are now found.

---

## 1. What did de Bruijn et al. do, and what does "clean" mean?

### Takeaway
"Clean" means: a stretch of data that the authors judged by eye and domain knowledge to be least affected by faults, with a few short faults interpolated by hand. It is not a certified fault-free series, and no calibration, neighbour, reference or timestamp check is described.

### Cited Findings

**Definition**
- "The datasets we publish here have used as clean data some subsets of raw datasets which we have judged, using our own domain knowledge and visual inspection, to have been the least affected by faults in the sensing system, and which thus required minimal manual cleaning and interpolation for missing values." — [dB16 §5, p.194](https://www.scitepress.org/Papers/2016/56379/56379.pdf)
- "Its main limitation lies in the fact that the annotated datasets have been obtained based on cleaned sensor data that is still not entirely guaranteed to be free of all faulty readings." — dB16 §5, p.194
- "This paper does not contribute a data-cleaning methodology". — dB16 §5, p.194
- The process "is error-prone, and may not differentiate [...] between legitimate faults in the data and true anomalous conditions in the environment" (said of such cleaning in general). — dB16 §5, p.194

**Procedure**
- Detection: "We visually inspect the raw data time series to identify the characteristics of correct readings, as well as those of random, malfunction, bias, and drift faults." — dB16 §4.1, p.191
- Intel: "we determined that the first week was free of long-duration faults for all nodes, and thus decided to select the readings from this interval". — dB16 §4.1, p.191
- SensorScope: "a custom interval for each node, up until the first long duration interval is present". — dB16 §4.1, p.191
- Repair: "The short-duration faults are manually removed by interpolating between the correct neighbouring values." Short means "typically less than 10 values". — dB16 §4.1 p.191, §3.1.2 p.189
- Blind spot they name: "low-intensity faults residing in a high-variance phenomenon such as light are much harder to spot". — dB16 §3.1.2, pp.188-189
- Gaps in the second form of the files are filled "in a linear fashion". — dB16 §4.2, p.192

**Why these ten stations**
- "we select 10 sensor nodes which suffer from various faulty readings of more than one type. The 10 analysed nodes are 2, 6, 7, 9, 15, 17, 18, 19, 20, and 29. 13 other sensor nodes are not selected for analysis because their readings are almost correct, with the exception of only few data points which exhibit random faults." — [Ng13 §5.1, pp.238-239](https://pure.rug.nl/ws/files/2402756/2013ProcSoICTNguyen.pdf). These are the same ten stations as in the 2016 release.
- For Intel, no reason for choosing motes 1, 4, 6, 19, 22, 23, 29, 33, 34, 45 was found in dB16, the readme or PAGE.

**Release, code, readme**
- PAGE links two files: "The datasets" and "Java library for the injection tools". Both Dropbox links worked on 2026-12-25 (we used the REL link for the data).
- The readme gives folder structure and label codes (0 none, 1 random, 2 malfunction, 4 bias, 8 drift, 16 polydrift, 32 polydriftnoise). It lists **no repairs, no intervals and no known defects**. Licence: CC BY-SA 4.0. — [REL readme and licence](https://www.dropbox.com/s/l98aln9g87caatk/datasets-release-v3.zip?dl=0)
- LOCAL: all 74 raw and clean files in our copy are byte-identical (SHA-256) to release v3.
- LOCAL: 23 of 24 SensorScope raw files equal the Zenodo files. Station 19 differs only by one added header line. The Zenodo archive has MD5 `d8cee13891e2d0cb4f047bca0507df3e`, the value the SensorScope site published in 2009 ([archived page](http://web.archive.org/web/20090601000000/http://sensorscope.epfl.ch/index.php/Environmental_Data)). In November 2007 the site listed another MD5 and size (12.5 MB, later 12.1 MB), so the owners replaced the archive once; we found no change note.
- LOCAL: Intel raw files 1, 4, 6, 33, 45 have the same rows as the MIT file; files 19, 22, 23, 29, 34 lack 4, 1, 31, 7 and 22 rows. The dates of those rows were not examined.
- The Java code confirms the "bias" rule: `newValue = measurements.get(startIndex) * intensity`, i.e. a constant from the first value, not from the mean as published. — [REL library, Injection.java, injectBias](https://www.dropbox.com/s/jx4po6e9ufom1v4/FaultInjection_lib.zip?dl=0). It contains no cleaning code.

**Later users of the files**
- Restat et al. use the preprocessed Intel version. They report completeness ("17,695 measurement points within seven days. Thus, 87.7% of the expected 20,160"), then inject errors. They report 90 false positives for temperature outliers, 13.22%. They do not discuss whether these are native faults. — [Re25 §5.1.1 and §5.2.7](https://arxiv.org/pdf/2507.20839)
- Semantic Scholar lists 36 citing works. From titles and citation snippets, none reports extra cleaning or remaining errors in the files; most were not read in full. — [citation list](https://api.semanticscholar.org/graph/v1/paper/DOI:10.5220/0005637901850195/citations?fields=title,year,contexts&limit=200)

### Inferences
- What was screened is what is visible on a week-scale plot: large spikes, dropouts, long flat lines, jumps.
- LOCAL evidence shows the working rule for SensorScope: cut at the first persistent fault code.

| Station | Clean file ends | First raw value(s) after it |
|---|---|---|
| 2 | 10-01 10:22 | -1.000 |
| 6 | 09-25 07:39 | -1.000 (97 in a row) |
| 7 | 10-06 23:36 | -1.000 |
| 9 | 09-19 15:34 | gap of 15 min, then -1.000 (59 in a row) |
| 15 | 10-06 22:28 | -1.000 (394 in a row) |
| 17 | 10-06 03:40 | -1.000, intermittent |
| 18 | 09-25 18:55 | -23.66, -23.68, ... |
| 19 | 09-25 15:52 | -1.000 |
| 20 | 09-29 14:31 | -1.000 (2,194 in a row from 14:41) |
| 29 | 10-06 08:45 | -1.000 |

- The 13 unselected stations look like better base series than the ten selected ones. LOCAL: stations 3, 8, 10, 11, 12, 13, 14, 25, 28, 31 and 32 have no run of five or more -1.000 values in the whole deployment. Stations 4 (3,557 values at -1.000, 14-19 September) and 5 (from 6 October) do, so Ng13's "almost correct" is not true of every unselected station. We checked nothing else on these stations.

### Gaps
- No list of repaired points was published. The 51 altered SensorScope values are known only by comparing files.
- dB16 does not say who inspected, how many people, or with what agreement.

---

## 2. What do the original owners declare?

### Takeaway
Intel declares no screening at all and disclaims quality. SensorScope declares a real pre-deployment comparison with reference stations and an automatic range filter on the website, but no per-station results and no quality flags for Grand St Bernard.

### Cited Findings

**Intel Lab**
- "We make no warranties as to the quality or accuracy of any of the data linked from this page." — [MIT](http://db.csail.mit.edu/labdata/labdata.html)
- "There are some missing epochs in this data set. [...] data from some motes may be missing or truncated." — MIT
- "variations in voltage are highly correlated with temperature." — MIT
- The page names "Mica2Dot sensors with weather boards" and TinyDB. We found no statement on calibration, clock synchronisation, time zone or removal of bad values.
- The Crossbow weather board MTS400 carries a Sensirion SHT11 and a TAOS TSL2550; the manual describes the SHT11 as having "a calibrated digital output". The manual lists this board for MICA2, not Mica2Dot. — [Crossbow MTS/MDA manual, ch. 4](https://www.cse.iitd.ac.in/~pulkit/embedded2/docs/pdfs/MTS-MDA%20Series%20User%20Manual%207430-0020-03_A.pdf)

**SensorScope: before deployment**
- "all sensors, once packaged, are tested before deployments, first indoors, then outdoors. Readings are compared to high-precision reference stations over several days, and bad sensors (i.e., correlation coefficient below 0.98) are simply discarded. During these tests, we detected sensors with an offset of more than 2°C". — [Ba08, PDF p.9](https://gsfr.github.io/pdf/sensys2008.pdf); without the threshold in [In10 §6.2.2, p.17:26](https://gsfr.github.io/pdf/tosn2010.pdf)

**SensorScope: after deployment**
- "it is important to repeat the calibration process [...] to detect sensors which have been damaged during the deployment and, consequently, to flag the applicable data". This is advice. We found no result or flag for Grand St Bernard. — Ba08 PDF p.9; In10 p.17:27

**SensorScope: data screening**
- "When the data is requested for download or plotting via the SensorScope Web site, it is filtered automatically by a range checker to remove extreme values associated with sensor malfunctions." — [DD11 p.3](https://web.engr.oregonstate.edu/~tgd/publications/dereszynski-dietterich-spatiotemporal-models-for-data-anomaly-detection-in-dynamic-environmental-monitoring-campaigns-tosn2010preprint.pdf) (users of the data, not the owners)
- The filter misses faults: "malfunctions resulting in flatline values and subtler spikes in temperature readings are not detected by extreme value tests." — DD11 p.6
- "flagging outliers is currently mostly done by hand at EFLUM [...] Developing validity checks and QA/QC algorithms is [...] still work in progress". — Ba08 PDF p.12. No statement that Grand St Bernard files were flagged.
- "The entry NaN designates unavailable data." — [WEB](http://web.archive.org/web/20071120015326/http://sensorscope.epfl.ch:80/index.php/Environmental_Data); same text in [ZEN](https://zenodo.org/records/2654726)
- "the measured data is of variable quality". — In10 §7, p.17:30

**SensorScope: time and losses**
- Nodes stamp their own data; the sink's local time is the network time and the server converts it. Clocks are updated hourly; crystal drift is 120-375 ms per hour. "it is actually better to live with a slight drift, rather than trying to eliminate it". — In10 §4.2, pp.17:10-17:12
- At Grand St Bernard "sometimes packets from all stations were lost simultaneously", because of "a bug in the GPRS drivers"; the GPRS was rebooted "a few times during the deployment". — Ba08 PDF p.10 and Fig. 8

**SensorScope: hardware failures at Grand St Bernard**
- Rain gauge of station 14: false values after 6 October, connector corrosion. — In10 §6.1.2 and Fig. 15. Not a temperature channel.
- "we faced many early sensor failures and node reboots during cold and humid periods". No deployment is named. — Ba08, packaging section

**Site layout (new)**
- ZEN `stbernard-location.zip` gives x, y and altitude for all 23 stations, 2,280-2,466 m. Stations 25, 28, 29, 31 and 32 form a separate group about 2 km west, on the Italian side ([DD11 Fig. 8, p.18](https://web.engr.oregonstate.edu/~tgd/publications/dereszynski-dietterich-spatiotemporal-models-for-data-anomaly-detection-in-dynamic-environmental-monitoring-campaigns-tosn2010preprint.pdf)).
- The owners' deployment page states 23 stations; In10 Table III and Ba08 state 17. The conflict remains unexplained.

**Datasheets**
- SHT1x: supply range 2.4-5.5 V; end-of-battery notice below 2.47 V (±0.05 V). — [SHT1x](https://courses.cs.tau.ac.il/0368-4166/docs/TelosB/SHT11.pdf). SHT7x has the same 2.47 V flag. — [SHT7x](https://www.eol.ucar.edu/isf/facilities/isff/tram/doc/sht75.pdf)
- Other datasheet values (±0.4 °C and < 0.04 °C/year for SHT11, ±0.3 °C for SHT75, 0.01 °C resolution) are in note 04; only the voltage figures were re-read here.

### Inferences
- A correlation test cannot see a constant offset or a gain error, since both leave the correlation unchanged. The owners noticed offsets above 2 °C but state no offset limit for rejection.
- Pre-deployment testing says nothing about drift or damage in the field.
- LOCAL: the published files still contain values such as 101.32 °C, so the range filter either was wide or was not applied to the archive.

### Gaps
- No calibration table, sensor-to-station list or maintenance log was found. Ba08 itself says that, without tags, "it is virtually impossible to determine which values from previous deployments should be double-checked".
- IPSN 2008 (Barrenetxea et al.) and Buonadonna et al. 2005 (TASK) were not obtained.

---

## 3. What native faults do other papers report, on which nodes and dates?

### Takeaway
Intel faults are mainly low-battery noise and constants late in the deployment, plus light clipping. Grand St Bernard faults are mainly the -1 °C flat line and intermittent dropouts, concentrated in the ten stations we use but mostly after the clean windows.

### Cited Findings

**Intel Lab**
- "faulty samples were well correlated with the last few days of the deployment when the lithium ion cells [...] were unable to supply the voltage required by the sensors". Combination of NOISE and CONSTANT, 20-25% of samples. — Sh10 §5.2 p.23, Table VIII
- Six SHORT temperature faults in the whole deployment: motes 2, 4, 14, 17 (one each) and 16 (two). No dates. — Sh10 Table VII, p.25
- "only 50% of the samples [...] were delivered at the basestation". — Sh10 p.24
- Over three weeks "almost 40% of the data was missing and about 8% of the data were faulty". No motes or method per fault type. — [Ko05 p.1](http://web.cs.ucla.edu/~miodrag/papers/Koushanfar_Sensors_2005.pdf)
- 19.9% anomalous over 54 nodes, "predominantly constant anomalies, and relatively few instances of spike and drift". This figure counts gaps: missing samples were filled with the last value "and labeled as anomalous". — [Bo16 §1.2.2 and Table 1.1, PDF p.32](https://pure.tue.nl/ws/files/31668745/20160912_Bosman.pdf)
- Light: maximum "1847.36 for both sensors" (motes 24 and 32), cause "clipping". — Ni09 §5.2.5, Fig. 12, p.25:27
- **New, light offset:** the night "floors" of motes 24 and 32 differ, "a sign of what is likely an offset fault"; also "likely due to a slight calibration error". — Ni09 §5.2.1 and §5.2.5
- Ni09's low-battery example (spike, then stuck) concerns two motes in Fig. 10, pp.25:24-25:25.

**Grand St Bernard**
- **Meaning of -1:** "A flatline in temperature is created by the temperature sensor reporting a 0-voltage value. The conversion algorithm maps this value to -1° value upon storing it into a data base." — [DD11 p.5](https://web.engr.oregonstate.edu/~tgd/publications/dereszynski-dietterich-spatiotemporal-models-for-data-anomaly-detection-in-dynamic-environmental-monitoring-campaigns-tosn2010preprint.pdf)
- Station 17 flat line "days 25 to 33"; station 17 spikes "days 35 to 41"; station 29 missing "days 35 to 42". — DD11 p.25. LOCAL: raw files put station 17's flat line at 8-16 October, so day 0 is 13 September.
- **Suspicious values inside or near our windows:** "suspicious values that we did not pre-flag [...] (for example, sensors 17 and 29 of Grand St. Bernard on days 22 through 25)". — DD11 p.29. That is 5-8 October. Our clean files run to 6 October 03:40 (station 17) and 08:45 (station 29).
- Station 17 is hard to predict from the others: "We could not ultimately discern the reason for station 17's discordant behavior". — DD11 p.20
- "discrete faults (i.e., random and malfunction) occur widely in sensor data, even at the early stages of sensor deployment. On the other hand, continuous faults (bias and drift) do not appear that frequently". — Ng13 p.239
- 5.1% anomalous over 23 nodes, all sensor types together, mostly constant. — Bo16 Table 1.1
- Ng13 fault events over the 43 days (denominators of Table 2, p.240; no dates):

| Station | 2 | 6 | 7 | 9 | 15 | 17 | 18 | 19 | 20 | 29 | Total |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Random | 4 | 4 | 8 | 5 | 1 | 5 | 4 | 4 | 3 | 7 | 45 |
| Malfunction | 53 | 4 | 18 | 17 | 81 | 76 | 15 | 2 | 6 | 51 | 323 |
| "Bias" | 200 | 70 | 103 | 148 | 5 | 157 | 18 | 0 | 73 | 134 | 908 |
| "Drift" | 5 | 0 | 5 | 0 | 0 | 19 | 16 | 46 | 0 | 0 | 91 |

- Reading Ng13 Fig. 2: the "bias" example (station 29) is the flat line at -1; the "malfunction" example is intermittent drops to about -1; the "drift" example (station 19) is a plateau near -25 °C.

**Wrong deployment: do not quote for Grand St Bernard**
- Sh10's "less than 0.01%" is for 64 stations sampled every 30 s; its reference is the Lausanne LUCE project.
- Humidity failures (Ba08 Fig. 5a), wind-counter overflow and station 7's short circuit (In10 Fig. 13) are from Génépi.

**LOCAL checks on the clean files (independent re-count)**

| Defect found in clean data | Where |
|---|---|
| Fault code -1.000 left in | Station 9: 26 rows, 2007-09-18 20:34-21:24, and 09-19 05:26:21. **New:** station 29, 2007-09-26 14:12:03 |
| Altered (repaired) values | 51: station 2 (26, 09-17 21:14-23:10), station 9 (19, 09-19 00:04-05:24), station 29 (6, 09-30 19:48-19:58). Intel: 0 of 123,592 |
| Near-duplicate rows (≤ 5 s, same value) | 46: stations 17 (18), 15 (8), 18 (6), 9 (5), 19 (3), 7 (3), 20 (2), 2 (1) |
| Single-sample jumps above 3 °C | None in the ten SensorScope files |
| Light at 1847.36 | Mote 34: 1,385 rows; mote 45: 70 rows; other eight: 0 |
| Late timestamps, 2 March 2004 | 2,564 rows more than 60 s late, maximum about 49 min; no other day |
| Supply fault | **New:** station 9 primary buffer voltage has median 0.06 V during its clean window; the other nine have medians of 5.0-5.2 V |

- **New, possible native bias.** Daily median of (station minus median of stations 10-14), °C, hourly medians, raw files:

| Station | 24 Sep | 25 Sep | 26 Sep | 27 Sep | 28 Sep | 29 Sep | 30 Sep | 5 Oct |
|---|---|---|---|---|---|---|---|---|
| 15 | 0.4 | 1.6 | 2.1 | 3.4 | 3.6 | 1.6 | 1.3 | 1.7 |
| 20 | 0.7 | 0.7 | 1.3 | 2.0 | 2.5 | 1.7 | - | - |
| 7 | -0.6 | -0.5 | 0.1 | -0.1 | -0.1 | -0.6 | -0.5 | -0.3 |
| 17 | 0.6 | 0.4 | 0.7 | 0.6 | 0.8 | 1.0 | 1.0 | 0.3 |
| 2 | 0.3 | 0.6 | 0.8 | 0.9 | 1.0 | 0.6 | 0.7 | - |

  Stations 7 and 15 are 35 m apart (ZEN coordinates). Station 29 stays within 0.2-0.8 °C (daily medians) of stations 25, 28, 31, 32.
- **New, Intel week one, all motes** (28 Feb-6 Mar): mote 15 has 237 temperatures outside 5-50 °C, reaching 122.153 °C on 2-3 March, with voltages of 2.06-2.28 V in the rows inspected. Mote 20 reads -38.4 °C three times on 28 February. Mote 18 has 795 rows and mote 46 has 137 rows below 2.4 V. Motes 5 and 28 have no rows. Light reaches 1847.36 in 28 of the 54 motes.

### Inferences
- The excursion at station 15 could be local warm air, snow on the shield or a fault. It must not serve as a bias-free or drift-free base.
- With 6.5 °C/km, the altitude difference to the MeteoSwiss GSB station (2,472 m) explains 0.3-1.3 °C of the night offsets in note 04. What remains is within ±0.45 °C for stations 6, 7, 9, 17, 18 and 19, about 0.7-0.8 °C for 2, 20 and 29, and 1.2 °C for 15. Night inversions make this approximate.
- DD11's suspicious days overlap at most the last 1.2-1.4 days of the station 17 and 29 files. In our check both agree with neighbours to about 1.5 °C on 5 October, so the suspicion may concern the later -1 dropouts. Ending both at 2007-10-05 00:00 avoids the question.

### Gaps
- No published list of faults by mote and date exists for the Intel study week.
- Rajasegarar et al. 2007 (IBRL anomalies), Tolle et al. 2005 and the Ramanathan reports were not obtained. Elnahrawy & Nath 2003 "does not use any real world datasets" (Sh10, related work), so it is not evidence here.

---

## 4. Table for Intel Berkeley Lab (motes 1, 4, 6, 19, 22, 23, 29, 33, 34, 45; 29 Feb-6 Mar 2004)

### Takeaway
Only large visible value faults were screened, by eye. LOCAL comparison shows that nothing was actually altered in these ten files.

### Cited Findings
Original owners: no screening declared for any row ("no warranties", [MIT](http://db.csail.mit.edu/labdata/labdata.html)). The columns below concern dB16.

| Defect | (a) Screened? By whom, how | (b) Quote and place | (c) Action | (d) Not covered | (e) Native defects reported |
|---|---|---|---|---|---|
| Spike / glitch | Yes, dB16, by eye | "short-duration faults are manually removed", §4.1 p.191 | Declared: hand interpolation. LOCAL: 0 values changed | Small spikes; light ("much harder to spot") | Sh10: mote 4, one, no date |
| Burst | Only as "malfunction" (high variance), by eye | "random, malfunction, bias, and drift faults", §4.1 p.191 | Interval selection | No criterion for a short raised segment | None found for this week |
| Bias | Named, but in dB16 it means a constant error seen on a plot | Same quote | None | Constant offset between motes; no reference or neighbour check described | Ni09: light offset, motes 24 vs 32 (not ours) |
| Drift | Named, by eye, for long faults | "first week was free of long-duration faults for all nodes", §4.1 p.191 | Interval selection (early data) | Slow small drift | Bo16: "relatively few"; no motes |
| Scaling / gain | No statement found | - | None | Entirely uncovered | None found |
| Noise | As "malfunction", by eye | As for burst | Interval selection | Low-intensity noise | Sh10: last days of deployment |
| Flat line / stuck / saturation | Long ones, by eye | "free of long-duration faults" | Interval selection | **Light saturation left in** | Ni09: 1847.36 on motes 24, 32. LOCAL: 34, 45. Mote 15 hard-over (not ours) |
| Missing values | Known, not removed | "many missing values", §4.2 p.192 | Left in non-interpolated files; linear fill, unflagged, in the others | Cause of loss | MIT: "missing epochs"; Sh10: 50% yield |
| Timestamp errors | No statement found | - | None | Entirely uncovered | LOCAL: 2 March 2004, up to 49 min |

### Inferences
**Can a synthetic defect be injected fairly?** (temperature unless stated)

| Defect | Verdict |
|---|---|
| Spike | Yes |
| Glitch, burst | Yes if clearly larger than local variation; avoid light |
| Bias, onset inside the window | Yes. From the first sample: no, nothing excludes a native offset |
| Drift | Conditional: end value well above normal weekly change |
| Scaling | Conditional: onset inside the window only; never screened |
| Noise | Yes |
| Flat line / hard-over | Yes for temperature. Light: exclude motes 34 and 45 or mask 1847.36, and avoid darkness |
| Missing | Conditional: 11-65% is already missing (note 04); label only our deletions |
| Timestamp | Only outside 2 March 04:00-19:00 |

### Gaps
- Whether dB16 saw the saturation and accepted it, or missed it, is not stated.

---

## 5. Table for SensorScope Grand St Bernard (ambient temperature; stations 2, 6, 7, 9, 15, 17, 18, 19, 20, 29)

### Takeaway
Flat lines, dropouts and large spikes were screened, with traces left at stations 9 and 29. Bias, slow drift and gain were only covered by a correlation test before deployment, and duplicates and timestamps by nobody we could find.

### Cited Findings

| Defect | (a) Screened? By whom, how | (b) Quote and place | (c) Action | (d) Not covered | (e) Native defects reported |
|---|---|---|---|---|---|
| Spike / glitch | Owners: range filter on website. Ng13: script plus manual check. dB16: by eye | "range checker to remove extreme values", DD11 p.3; "we removed the short-duration fault by hand", dB16 §4.1 p.191 | Hand interpolation (LOCAL: part of 51 values) | "subtler spikes [...] are not detected", DD11 p.6 | Ng13: 45 random events, all ten stations |
| Burst | dB16 as "malfunction", by eye | dB16 §4.1 p.191 | Cut before it, or repair | Short warm or cold segments | Ng13: 323 malfunction events, most at 15, 17, 2, 29 |
| Bias | Owners: reference comparison **before** deployment | "correlation coefficient below 0.98 [...] discarded", Ba08 p.9 | Sensor discarded | Offsets do not lower correlation; no post-check found | Ba08: > 2 °C offsets in tests. LOCAL: station 15 (25-28 Sep), station 20 (26-29 Sep) |
| Drift | dB16: visible long faults only | "up until the first long duration interval", §4.1 p.191 | Series cut | Slow drift in the field | Ng13 "drift" = plateau near -25 °C, not slow drift |
| Scaling / gain | Same correlation test, blind to gain | Ba08 p.9 | - | Entirely uncovered | None found |
| Noise | dB16 as "malfunction", by eye | §4.1 p.191 | Series cut | Low-intensity noise | None found inside the windows |
| Flat line / stuck / hard-over | Ng13 and dB16; the main reason for each cut | As for drift; meaning of -1 in DD11 p.5 | Series cut; short runs replaced | **Left in:** station 9 (26 + 1 rows), station 29 (1 row) | DD11: station 17, 8-16 Oct. Ng13: 908 "bias" events |
| Missing values | Known, not removed | "NaN designates unavailable data", WEB | As Intel | Cause | Ba08 Fig. 8: network-wide losses from GPRS bug; no dates in text |
| Timestamp errors | Owners: hourly network synchronisation | In10 §4.2 | - | No check of the published stamps; duplicates | LOCAL: 46 near-duplicate pairs |

### Inferences
**Can a synthetic defect be injected fairly?**

| Defect | Verdict |
|---|---|
| Spike, glitch | Yes, after masking the 51 repaired and 28 leftover -1.000 rows |
| Burst | Yes at 2, 7, 17, 29; avoid 15 |
| Bias, onset inside the window | Yes at 7, 17, 29 and 2, clearly above about 1.5 °C. **Not 15 or 20** |
| Bias from the first sample | Only relative to neighbours; no proof of absence |
| Drift | Same stations; end value above the 1-2 °C day-to-day variation between stations |
| Scaling | Conditional: relative only |
| Noise | Yes |
| Flat line | Yes, except station 9. Never use -1.000 as the frozen value: it is a native fault code |
| Missing | Yes: few native gaps (under 4%, note 04) |
| Timestamp, duplicates | Yes after removing the 46 pairs |

- Station 9 should be dropped altogether: five days, 19 repairs, 27 leftover fault codes and an abnormal supply voltage.
- Stations 6, 18 and 19 are short (5-6 days). Preferred base: **2, 7, 17, 29**.

### Gaps
- No source certifies the absence of small bias, slow drift or gain error at any station.

---

## 6. Status of the claims in note 04

### Takeaway
The main claims hold. Four are corrected and four gaps are closed.

### Cited Findings

| Claim in note 04 | Status |
|---|---|
| Cleaning by eye, hand interpolation, admitted limits | Confirmed, dB16 pp.188-194 |
| "Bias" = constant from the first value | Confirmed in the Java source |
| 51 altered SensorScope values; 0 altered Intel values | Confirmed by a new script |
| Station 9 stuck run of 26 samples; 46 duplicates; 1847.36 counts | Confirmed by a new script |
| Timestamp disturbance on 2 March | Confirmed. 2,564 rows against 2,719: we used another baseline |
| Sh10 SensorScope figures are for Lausanne | Confirmed, reference list of Sh10 |
| Correlation threshold 0.98; offsets above 2 °C | Confirmed, Ba08 PDF p.9 |
| Only station 9 retains -1.000 fault codes | **Corrected:** also station 29, 2007-09-26 14:12:03 |
| -1.000 inferred to be a sentinel | **Strengthened:** documented in DD11 p.5 |
| No later paper uses the de Bruijn files | **Corrected:** Re25 does |
| Station 15 jump on 25 September, unresolved | **Extended:** the offset lasts for days; still unresolved |
| Station difference of 17 versus 23 | **Partly corrected:** the owners' page says 23; the papers say 17 |
| Gap: Java library, station coordinates, SensorScope site, station voltages | **Closed** (REL, ZEN, WEB) |
| -39.46 °C event on 19 October; MeteoSwiss comparison; conversion formulas; TSL2550 infrared effect; Tolle's 2.4-3 V rule | Not re-checked in this pass |

### Inferences
- The strongest new caution is about selection: we work on the ten faultiest Grand St Bernard stations, cut just before they fail.

### Gaps
- LOCAL results come from `ss_check.py`, `ss2.py`, `ss3.py`, `intel_check.py`, `i3.py` and `m.py` in the session scratchpad `<temporary folder>`, a temporary folder. Copy them if the numbers will be cited.
