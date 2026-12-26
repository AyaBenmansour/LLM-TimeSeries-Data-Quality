# Additional open datasets with trustworthy reference construction

Research date: 2026-12-24. Evidence labels used on every finding:

- **[OPENED]** I opened the data file, API response or document myself.
- **[COMPUTED]** my own calculation on a downloaded sample (small samples only, never the full dataset).
- **[DESCRIBED]** stated by a record page, search summary or abstract that I did not check against the data.
- **[JUDGEMENT]** my own reasoning, no source.

Samples are in `<temporary folder>\candidates_dl` (temporary folder, about 73 MB). The scripts that produced the numbers are in `<temporary folder>\work_scripts`. URLs to rebuild it are in the third section.

## Which datasets best fill the weak spots (ranked shortlist)?

### Takeaway
Five datasets are directly downloadable without an account and each supplies a kind of evidence the current five lack: Logan River (raw + technician-corrected values with dated drift corrections), the KIT power-grid frequency database (GPS-disciplined 1 s sampling at four sites of one grid), NOAA USCRN (three independent thermometers), NREL SRRL BMS (many co-located radiometers, raw millivolts, annual calibration history, 1239 dated quality statements) and NOAA CO-OPS (preliminary vs verified water level, with a measurable backup-sensor offset). No single one covers everything; clock drift remains the least well covered.

### Ranking

| Rank | Dataset | Domain | Sampling | Best use | Account needed? | Main weakness |
|---|---|---|---|---|---|---|
| 1 | Logan River Observatory (pyhydroqc resource) | River water quality | 15 min | Real drift, bias, spikes with a paired corrected series | No [OPENED] | Corrected value is a technician's judgement, not a second instrument |
| 2 | KIT power grid frequency database, `SYNC01` | Electrical grid | 1 s | Clean carrier for clock, bias and gain defects | No [OPENED] | Already cleaned (interpolated points flagged, raw errors not kept) |
| 3 | USCRN triplicate thermometers | Air temperature | 5 min | Bounding native bias/drift | No [OPENED] | Bulk triplicate files for only 2 stations; temperature again |
| 4 | NREL SRRL BMS | Solar, met, pressure, wind | 1 min | Native gain evidence, dated real faults | No [OPENED] | Mostly solar, already covered |
| 5 | NOAA CO-OPS water level | Tides / hydrology | 6 min | Real bias, slight gain, gap filling | No [OPENED] | Backup and primary not both exposed for the same time |
| 6 | SensEURCity | Urban air quality | 1 min | Real low-cost sensor bias, gain, drift vs reference | No [OPENED] | Sensor raw units differ from reference units (nA vs ppb) |
| 7 | NIST campus PV + weather station | PV, solar, met | 1 s and 1 min | Regular sampling with documented clock sync | Portal; bulk file not tested | Solar again |
| 8 | NIST Net-Zero house | HVAC, hot water, power, indoor air | 1 min | Real missing/zero-reading behaviour, new domain | No (direct links seen, file not downloaded) | No redundancy or calibration evidence confirmed |
| 9 | Ocean-bottom seismometers (EMSO-Azores; UPFLOW) | Seismology | high rate | The only real clock-drift evidence found | No | EMSO files are 51-60 GB each; UPFLOW gives corrections only |
| 10 | SURFRAD | Solar | 1 min | Per-value flags | No [OPENED] | Adds little beyond SRRL and Eye2Sky |

### Cited Findings

**1. Logan River Observatory (LRO)**
- Holds raw sensor observations plus technician labels and corrections for six sites; water temperature, specific conductance, pH, dissolved oxygen, turbidity and stage; three columns per variable (raw, `_cor`, `_qual`) [OPENED] — [readme.md](http://www.hydroshare.org/resource/a6ea89ae20354e39b3c9f1228997e27a/data/contents/readme.md)
- Main Street site has calibration-date files with `start`, `end` and `gap`. Dates "were determined from technicians records and field notes"; `gap` is the shift applied by the technician [OPENED] — [readme.md](http://www.hydroshare.org/resource/a6ea89ae20354e39b3c9f1228997e27a/data/contents/readme.md)
- Number of listed drift periods: 45 conductance, 45 pH, 13 dissolved oxygen, spanning 2014 to 2019. Gap ranges: conductance -25.25 to 24.72 µS/cm, pH -0.70 to 0.19, DO -0.40 to 0.26 mg/L [COMPUTED] — [cond](http://www.hydroshare.org/resource/a6ea89ae20354e39b3c9f1228997e27a/data/contents/LRO_data/MainStreet_cond_calib_dates.csv), [ph](http://www.hydroshare.org/resource/a6ea89ae20354e39b3c9f1228997e27a/data/contents/LRO_data/MainStreet_ph_calib_dates.csv), [do](http://www.hydroshare.org/resource/a6ea89ae20354e39b3c9f1228997e27a/data/contents/LRO_data/MainStreet_do_calib_dates.csv)
- In several 2017 periods the correction is a ramp: it starts at 0 and equals about half of `gap` at mid-period (pH gap -0.07, mid -0.035; DO gap -0.25, mid -0.125; conductance gap 1.67, mid 0.834). Other periods overlap or carry extra offsets and do not follow this simply [COMPUTED] — [MainStreet2017.csv](http://www.hydroshare.org/resource/a6ea89ae20354e39b3c9f1228997e27a/data/contents/LRO_data/MainStreet2017.csv)
- MainStreet2017: 35,019 rows; 35,002 steps of 15 min, 14 of 30 min, one of 60 and one of 75 min; no zero or negative step in the listing [COMPUTED] — [MainStreet2017.csv](http://www.hydroshare.org/resource/a6ea89ae20354e39b3c9f1228997e27a/data/contents/LRO_data/MainStreet2017.csv)
- In 2017 the corrected value differs from raw in 14 temperature rows, 30,473 conductance rows, 31,752 pH rows and 8,888 DO rows [COMPUTED] — [MainStreet2017.csv](http://www.hydroshare.org/resource/a6ea89ae20354e39b3c9f1228997e27a/data/contents/LRO_data/MainStreet2017.csv)
- Licence CC BY 4.0, total 1.7 GB, yearly CSVs of 1-5 MB [DESCRIBED licence and total; OPENED file sizes] — [HydroShare record](https://www.hydroshare.org/resource/a6ea89ae20354e39b3c9f1228997e27a/)

**2. KIT power grid frequency database**
- Each recorder uses a GPS receiver and its pulse-per-second signal to align samples to UTC [OPENED] — [Jumar et al., arXiv 2006.01771](https://arxiv.org/pdf/2006.01771)
- "The timestamps are guaranteed to be regular, so they are equidistant with one second spacing and unique" [OPENED] — [Jumar et al.](https://arxiv.org/pdf/2006.01771)
- Corrupted points, e.g. after loss of GPS reception, are linearly interpolated and marked. Quality indicator: 0 = OK, 1 = invalid (synchronous campaign only, filled with zeros), 2 = interpolated [OPENED] — [Jumar et al.](https://arxiv.org/pdf/2006.01771)
- Two recorders side by side for about 10 h: mean error -34 nHz, RMSE 78 µHz, maximum 443 µHz [OPENED] — [Jumar et al.](https://arxiv.org/pdf/2006.01771)
- `SYNC01.csv` holds Karlsruhe, Oldenburg, Lisbon and Istanbul on one timestamp over 41 days (2019-07-09 to 2019-08-18). Bad data: 0.00 %, 0.05 %, 4.42 %, 0.01 % respectively [OPENED] — [OSF by5hu](https://osf.io/by5hu/)
- On a 145,182 s slice (2019-07-22 14:22 to 2019-07-24 06:42), Oldenburg vs Karlsruhe: offset -0.0011 mHz, slope 1.0002, r 0.99971, RMS difference 0.455 mHz. Agreement is best at lag 0; shifting by 1 s raises the RMS difference to about 1.19-1.21 mHz [COMPUTED] — [SYNC01.csv](https://osf.io/download/p5xyr/)
- Same slice: Lisbon slope 1.0002, RMS 1.90 mHz; Istanbul slope 0.9967, RMS 3.12 mHz; both best at lag 0 [COMPUTED] — [SYNC01.csv](https://osf.io/download/p5xyr/)
- Licence CC BY 4.0; `SYNC01.csv` is 228.9 MB [OPENED] — [OSF API](https://api.osf.io/v2/nodes/by5hu/)
- The project also holds a folder named for the 2026 solar eclipse in Mallorca (4.1 MB CSV with `freq,QI`, no timestamp column) [OPENED] — [ES_PM_solar_eclipse_2026.csv](https://osf.io/download/n6s32/)

**3. USCRN** (access details in the next section)
- Each station has three platinum resistance thermometers in separate aspirated shields; instruments are calibrated annually [OPENED via fetch] — [NCEI measurements page](https://www.ncei.noaa.gov/access/crn/measurements.html), [NCEI instruments page](https://www.ncei.noaa.gov/access/crn/instruments.html)
- Ingest QC flags a thermometer (DELTA) when it differs from both others by more than 0.3 °C. Scientists keep a bad-sensor list with date ranges that is applied retroactively [OPENED] — [CRN Ingest Functional Spec](https://www.ncei.noaa.gov/pub/data/uscrn/documentation/program/CRN_Ingest_Functional_Spec.pdf)
- Eight station-months examined (Gadsden AL and Crossville TN, July of 2006, 2012, 2019, 2025): monthly mean pair differences between -0.113 and +0.069 °C; largest single difference 0.6 °C [COMPUTED] — [GSRN history folder](https://www.ncei.noaa.gov/pub/data/uscrn/products/gsrn/history/)
- July 2025 is badly incomplete in those files: 1,719 of 8,916 rows valid at Crossville and 3,294 of 8,928 at Gadsden; the 2006-2019 months have over 99 % valid [COMPUTED] — [GSRN history folder](https://www.ncei.noaa.gov/pub/data/uscrn/products/gsrn/history/)
- Station local standard time is always used regardless of daylight saving; UTC and LST are both given [OPENED] — [subhourly01 readme](https://www.ncei.noaa.gov/pub/data/uscrn/products/subhourly01/readme.txt)

**4. NREL SRRL Baseline Measurement System** (laboratory pages now under nlr.gov)
- One day (2024-06-15) returned 1,440 one-minute rows, 2.19 MB, including raw millivolt signals beside W/m² for many radiometers [OPENED] — [MIDC API](https://midcdmz.nlr.gov/apps/data_api.pl?site=BMS&begin=20240615&end=20240615)
- That day, daytime totals relative to the ventilated CMP22: second CMP22 1.0036, third CMP22 1.0058, CMP11 1.0075, SR25 1.0000, LI-200R 1.0049, MS-80 1.0083 (659 minutes above 200 W/m²) [COMPUTED] — [MIDC API](https://midcdmz.nlr.gov/apps/data_api.pl?site=BMS&begin=20240615&end=20240615)
- The calibration database lists 18 calibrations of CMP22 serial 080017 from 2008 to 2025. Outdoor responsivity at 45° ranged from 10.316 to 10.630 µV/(W/m²) [OPENED] — [calibration record](https://midcdmz.nlr.gov/apps/fmpxml.pl?type=calib;find=080017)
- 1,239 dated Data Quality Statements exist. Examples: station pressure 20-25 mbar low on 2026-08-02/03 (connector); a silicon sensor about 200 W/m² low from 2026-02-12 to 2026-05-19 [OPENED] — [DQS database](https://midcdmz.nlr.gov/apps/fmpxml.pl?type=dqs;site=BMS)
- Documented real scale error: irradiances from 2020 to 2021-12-15 were increased by 0.675 % after a revised calibration report. The archive has already been corrected [OPENED] — [DQS, Global PSP](https://midcdmz.nlr.gov/apps/fmpxml.pl?type=dqs;find=%3D%3DGlobal%20PSP;site=BMS)
- Cleaning/maintenance records since November 2004 and known problems since September 1998 are linked per instrument [OPENED] — [instrument histories](https://midcdmz.nlr.gov/apps/html.pl?site=BMS;page=instruments)
- Monthly quality-assessed files with SERI_QC flags are offered as ZIPs [page OPENED, ZIP not downloaded] — [historical data page](https://midcdmz.nlr.gov/apps/html.pl?site=BMS;page=historical)

**5. NOAA CO-OPS water level**
- The preliminary six-minute product carries platform number, sensor ID (A1 acoustic, B1 backup, N1/NT/T1 pressure, Y1 microwave), standard deviation of the 1 s samples, outlier count, and flat / rate-of-change / limit flags [OPENED] — [IOOS_Raw_Water_Level metadata](https://opendap.co-ops.nos.noaa.gov/erddap/info/IOOS_Raw_Water_Level/index.html)
- The preliminary product "ha[s] not been subjected to the National Ocean Service's quality control"; a separate verified six-minute product exists; information on the server is in the public domain unless annotated otherwise [OPENED] — [same metadata](https://opendap.co-ops.nos.noaa.gov/erddap/info/IOOS_Raw_Water_Level/index.html)
- The Battery (8518750), March 2018: preliminary data came from backup sensor B1. All 7,440 values differ from verified: mean -0.158 m, SD 0.011 m, slope 0.9938 [COMPUTED] — [ERDDAP raw](https://opendap.co-ops.nos.noaa.gov/erddap/tabledap/IOOS_Raw_Water_Level.html), [ERDDAP verified](https://opendap.co-ops.nos.noaa.gov/erddap/tabledap/IOOS_SixMin_Verified_Water_Level.html)
- Wilmington (8658120), March 2018, also B1: mean -0.074 m, SD 0.012 m, slope 1.0080 over 7,438 values [COMPUTED] — same two products
- July 2018, primary sensor A1: The Battery preliminary and verified are identical in all 7,440 rows. Wilmington differs in 192 rows between 12 and 29 July, by up to 0.582 m [COMPUTED] — same two products
- Backup sensor specification: ±0.02 m or ±0.05 m per individual measurement, depending on the sensor type [OPENED] — [CO-OPS Measurement Spec](https://tidesandcurrents.noaa.gov/publications/CO-OPS_Measurement_Spec.pdf)
- Analysts review each month and fill gaps and remove spikes; most raw points become the verified points unchanged [DESCRIBED] — [NOAA InPort 64567](https://www.fisheries.noaa.gov/inport/item/64567)

**6. SensEURCity**
- 85 sensor systems in Antwerp, Oslo and Zagreb, 2020-2021, with raw sensor data and co-located reference data; version 3.0.0 (2025-12-09), CC BY 4.0, 5.7 GB zip [DESCRIBED; version, licence and size OPENED on the record] — [Zenodo 17858205](https://zenodo.org/records/17858205)
- Version 3 adds the OX_A431 ozone channel for all units and corrects sensor temperature/humidity headers, so earlier versions should not be used [DESCRIBED] — [Zenodo 17858205](https://zenodo.org/records/17858205)
- Most units have a first co-location, a deployment and a second co-location. Example 4047E7: 2020-04-02 to 06-15, then 2021-02-26 to 04-15 at the same reference station [OPENED] — `metadata_dates.csv` inside [the v3 zip](https://zenodo.org/api/records/17858205/files/senseurcity_data_v03.zip/content)
- Each row is one minute with raw sensor values, a flag column per sensor and reference columns (NO, NO2, O3, CO, CO2, PM, T, RH, P). Gas sensors are in nA [OPENED, first rows of one unit] — same zip
- Flags: empty = valid; `W` = warm-up; `Low_values`/`High_values`; `OutliersMin`/`OutliersMax`; `Inv` = manual (moves, reference maintenance, sensor faults). `Inv` can mark correct sensor data when only the reference was being calibrated [OPENED] — [Van Poppel et al. 2023](https://doi.org/10.1038/s41597-023-02135-w)
- Gas analysers were routinely calibrated with daily checks; reference stations follow EU directive objectives and EN ISO/IEC 17025. All units run in UTC [OPENED] — [Van Poppel et al. 2023](https://doi.org/10.1038/s41597-023-02135-w)

**7. NIST campus PV and weather station**
- Two redundant GHI pyranometers, two redundant pyrheliometers and two redundant diffuse pyranometers on separate loggers; thermopile pyranometers replaced yearly with newly NREL-calibrated units [OPENED] — [NIST TN 1913](https://nvlpubs.nist.gov/nistpubs/TechnicalNotes/NIST.TN.1913.pdf)
- Loggers synchronise with an internet time server every day just after midnight, staying within 0.5 s of each other; local standard time is always used to avoid DST [OPENED] — [NIST TN 1913](https://nvlpubs.nist.gov/nistpubs/TechnicalNotes/NIST.TN.1913.pdf)
- 1 min averages and 1 s values for 2015-2018 from three arrays (73-217 kW) and the weather station [DESCRIBED] — [data.gov record](https://catalog.data.gov/dataset/nist-campus-photovoltaic-pv-arrays-and-weather-station-data-sets), DOI [10.18434/M3S67G](https://doi.org/10.18434/M3S67G)
- Numeric uncertainties are deliberately not given in the technical note [OPENED] — [NIST TN 1913, section 7](https://nvlpubs.nist.gov/nistpubs/TechnicalNotes/NIST.TN.1913.pdf)

**8. NIST Net-Zero Energy Residential Test Facility**
- Nearly 400 channels in 11 subsystems, minute data, direct CSV links per subsystem, two one-year periods (2013-07 to 2014-06, 2015-02 to 2016-01) [page OPENED, CSV not downloaded] — [NIST data page](https://pages.nist.gov/netzero/data.html)
- Known issues are listed: minutes missing around midnight after a daily logger reset; all data missing 2-6 August 2013; failed sensors often read zero and "such readings have not been removed" [OPENED] — [NIST data page](https://pages.nist.gov/netzero/data.html)

**9. Ocean-bottom seismometers (clock drift)**
- EMSO-Azores 2012-2013: raw and drift-corrected data are both published, with the correction in a header field of each miniSEED record; four stations, 51-60 GB each, open access [page OPENED, files not downloaded] — [SEANOE 10.17882/48330](https://doi.org/10.17882/48330)
- UPFLOW: per-station clock-drift polynomials (order 2-3) from deployment to recovery, CC BY 4.0, files of a few kB [OPENED] — [Zenodo 13893650](https://zenodo.org/records/13893650)

**10. SURFRAD**
- Daily files, UTC, 1 min (or 3 min) averages of 1 s samples, an integer QC flag after every value; bad data are deleted, questionable data only flagged. Missing minutes are left out, not filled [OPENED] — [README_SURFRAD.txt](https://gml.noaa.gov/aftp/data/radiation/surfrad/Boulder_CO/README_SURFRAD.txt), [sample day](https://gml.noaa.gov/aftp/data/radiation/surfrad/Boulder_CO/2024/tbl24167.dat)

### Inferences
- [JUDGEMENT] If only two are added, choose Logan River and `SYNC01`. Together they add two new physical domains, real documented drift, and a verified clock. They also play opposite roles: Logan River is a natural-defect test set, `SYNC01` a clean injection carrier.
- [JUDGEMENT] `SYNC01` is the strongest carrier for timestamp shift and clock drift: all four sites measure the same grid frequency, so a 1 s displacement is visible against a neighbour. This excludes native whole-second shifts in the slice tested, not sub-second ones.
- [JUDGEMENT] The larger Lisbon and Istanbul differences probably reflect real inter-area grid dynamics, not sensor error. Use Karlsruhe-Oldenburg for bias/gain checks and do not label distant-site differences as defects.
- [JUDGEMENT] The CO-OPS March 2018 offsets look like real backup-sensor bias with slight gain error, since the offsets exceed the ±0.02-0.05 m specification. The verified series was presumably built from the primary sensor; the files do not say so.
- [JUDGEMENT] Triplicate agreement in USCRN bounds independent errors to roughly 0.1 °C in monthly means for the months examined. It cannot exclude an error shared by all three sensors (common calibration bath, common site).
- [JUDGEMENT] In SRRL, some large ratios are physics: `Global RG780 PSP` read 0.41 of the reference because it is a different spectral band.

### Gaps
- SRRL and USCRN: I found no document stating how station clocks are synchronised.
- SRRL: no explicit licence text found; the station page asks for citation with DOI [10.5439/1052221](https://doi.org/10.5439/1052221).
- SRRL file quirk: the 2024-06-15 header has 257 names but rows have 229 values. Names and values looked aligned for the early columns I used; the trailing columns must not be trusted without checking.
- Logan River: numeric qualifier codes (1, 2, 4, 5, 8, 10) are not defined in the parts of the readme I read. No clock-synchronisation statement found.
- CO-OPS: in every station-date tested, only one sensor was returned, so simultaneous primary/backup comparison was not possible.
- NIST PV: the portal shows a "Bulk Download" button, but I did not obtain a data file.
- NIST Net-Zero: redundancy, calibration and uncertainty not confirmed; the paper (PMC7339755) could not be fetched.
- UPFLOW: units and time origin of the polynomials are not stated in the text I read. Check [10.1093/gji/ggae354](https://doi.org/10.1093/gji/ggae354) before use.

## Do public USCRN products expose the three individual thermometers?

### Takeaway
Yes, but not in the standard product files. The standard 5-minute files give only the derived temperature. The three readings are public through three other routes, and one of them is a ready-made bulk CSV for two stations.

### Cited Findings
- Standard `subhourly01` files have one `AIR_TEMPERATURE` column, "calculated using multiple independent measurements". There is no flag: bad derived values are simply missing [OPENED] — [subhourly01 readme](https://www.ncei.noaa.gov/pub/data/uscrn/products/subhourly01/readme.txt)
- **Route A, bulk CSV.** The GSRN folder has monthly files with `Temp1`, `Temp2`, `Temp3` for WMO 72238 (Gadsden 19 N, AL) and 72433 (Crossville 7 NW, TN) only [OPENED] — [GSRN history folder](https://www.ncei.noaa.gov/pub/data/uscrn/products/gsrn/history/)
- Coverage: 258 months for 72238 (from 2005-05) and 262 for 72433 (from 2005-01), to October 2026. The May 2005 Gadsden file is hourly; the July 2006 and later files examined are 5-minute. Resolution 0.1 °C, about 2.7 MB per 5-minute month, missing value 999999 [OPENED / COMPUTED] — [GSRN history folder](https://www.ncei.noaa.gov/pub/data/uscrn/products/gsrn/history/)
- **Route B, web page, any station.** The sensor page accepts a past date and shows 5-minute Sensor #1, #2, #3 and Calculated for one hour, plus three precipitation-gauge wires. Confirmed for Asheville 8 SSW on 2012-07-15 [OPENED] — [sensor page example](https://www.ncei.noaa.gov/access/crn/sensors.htm?siteId=1026&date=2012-07-15+1200+Local)
- **Route C, raw satellite messages.** Undecoded transmissions are public; the folder listing started on 2026-12-09 when read on 2026-12-24, so about 15 days are kept. One message inspected has three groups of twelve 5-minute values consistent with three thermometers [OPENED] — [subhourly-tx folder](https://www.ncei.noaa.gov/pub/data/uscrn/operations/subhourly-tx/)
- Raw datalogger files are catalogued as a public CC0 dataset, with format documentation needed to read them [DESCRIBED] — [data.gov record](https://catalog.data.gov/dataset/united-states-climate-reference-network-uscrn-raw-observations-from-datalogger)

### Inferences
- [JUDGEMENT] Use Route A. It gives about 20 years of regular 5-minute triplicate data in one simple format.
- [JUDGEMENT] The 0.1 °C rounding hides drift smaller than that in single readings; monthly means of pair differences are the better statistic.

### Gaps
- No public list of calibration dates or sensor swaps per station was found. A step in pair differences would show a swap but not prove it.
- I did not test how the raw datalogger files are ordered or whether that needs contact with NCEI.

## Exact URLs to download the samples again

### Takeaway
All links below returned data on 2026-12-24 with plain `curl`, no account or key.

### Cited Findings

**Logan River** (`logan/`)
- Data: http://www.hydroshare.org/resource/a6ea89ae20354e39b3c9f1228997e27a/data/contents/LRO_data/MainStreet2017.csv (4,957,790 bytes). Other sites/years: replace the file name, e.g. `FranklinBasin2018.csv`.
- Calibration dates: same folder, `MainStreet_cond_calib_dates.csv`, `MainStreet_ph_calib_dates.csv`, `MainStreet_do_calib_dates.csv`
- File list: https://www.hydroshare.org/hsapi/resource/a6ea89ae20354e39b3c9f1228997e27a/files/?page_size=100

**USCRN** (`uscrn/`)
- https://www.ncei.noaa.gov/pub/data/uscrn/products/gsrn/history/W_GSRN_KWBC_20261101100001_I_72433_20190701000000_20190801000000.csv (2,702,820 bytes). The first date in the name is a generation stamp that changes, so read the folder listing first.
- Standard 5-minute files (14.2 MB per station-year): https://www.ncei.noaa.gov/pub/data/uscrn/products/subhourly01/2024/

**SRRL** (`srrl/`)
- https://midcdmz.nlr.gov/apps/data_api.pl?site=BMS&begin=20240615&end=20240615 (2,193,893 bytes per day). The old `nrel.gov` host no longer resolved.

**CO-OPS** (`coops/`), March 2018 at The Battery, about one month per request:
- Preliminary: https://opendap.co-ops.nos.noaa.gov/erddap/tabledap/IOOS_Raw_Water_Level.csv?STATION_ID%2CDCP%2CSENSOR_ID%2Ctime%2CWL_VALUE%2CSIGMA%2CO%2CF%2CR%2CL&STATION_ID=%228518750%22&DATUM=%22STND%22&BEGIN_DATE=%2220180301%22&END_DATE=%2220180331%22
- Verified: https://opendap.co-ops.nos.noaa.gov/erddap/tabledap/IOOS_SixMin_Verified_Water_Level.csv?&STATION_ID=%228518750%22&DATUM=%22STND%22&BEGIN_DATE=%2220180301%22&END_DATE=%2220180331%22

**Grid frequency** (`gridfreq/`)
- https://osf.io/download/p5xyr/ (`SYNC01.csv`, 228,872,819 bytes). The sample is bytes 80,000,000-90,000,000 (`curl -L -r`), so its first and last lines are cut.
- Bad-data summaries: https://osf.io/download/gt5pq/ , https://osf.io/download/4n623/ , https://osf.io/download/7yh9x/ , https://osf.io/download/qmj4w/

**SensEURCity** (`senseurcity/`)
- https://zenodo.org/api/records/17858205/files/senseurcity_data_v03.zip/content (5,703,882,048 bytes). The server accepts range requests, so single units can be extracted; those listed are 38-108 MB compressed. Only metadata and the first 60 kB of one unit were taken.

**Others**
- SURFRAD: https://gml.noaa.gov/aftp/data/radiation/surfrad/Boulder_CO/2024/tbl24167.dat (351,412 bytes)
- UPFLOW: https://zenodo.org/api/records/13893650/files/ref.txt/content

### Inferences
- [JUDGEMENT] The scratch folder can be cleared at any time. Keep the URLs, not the folder, as the record.

### Gaps
- The full `SYNC01.csv` and full SensEURCity unit files were not downloaded (over the 20 MB limit).

## Which defects would each dataset strengthen?

### Takeaway
Bias, gain and drift are now well covered by at least two independent kinds of evidence each. Clock errors gain a verified clean carrier but almost no convenient natural examples.

### Cited Findings
This matrix is [JUDGEMENT] built on the cited findings above. **C** = suitable clean carrier for injection. **N** = documented natural examples. **E** = independent evidence that native error is small. Blank = no evidence found, not evidence of absence.

| Defect | Logan River | Grid freq. | USCRN | SRRL | CO-OPS | SensEURCity | Other |
|---|---|---|---|---|---|---|---|
| Spike / glitch | N | C | C | N | N possible | N (outlier flags) | |
| Burst | | C | C | | | | |
| Bias | N | C, E | C, E | N, E | N | N | |
| Drift | N (dated) | C | C, E | E | | N (two co-locations) | |
| Gain / scale | | C, E | | N (0.675 %), E | N (slight) | N | |
| Noise | | C, E | C, E | N | | N | |
| Stuck | | | | | flat flag | | Net-Zero (zeros) |
| Hard-over / saturation | N possible | C | C | N | limit flag | N (High/Low flags) | |
| Missing | N | C | N (2025) | N | N | N | Net-Zero (midnight, outages) |
| Timestamp shift / jitter | | C, E | | | | | NIST PV (C, E) |
| Clock drift | | C, E | | | | | EMSO, UPFLOW (N) |
| Duplicates / DST | | C (unique UTC) | C (UTC and LST) | | | | NIST PV (C) |

### Inferences
- [JUDGEMENT] Missing-data mechanism: Net-Zero midnight gaps follow the clock (a reset), a known cause unrelated to the measured value but not random in time. They should not be called MCAR.
- [JUDGEMENT] Real events that must not be called defects: tidal and storm surge in CO-OPS, runoff pulses in Logan River conductance and turbidity, cloud-edge ramps in SRRL, and frequency excursions in the grid data.
- [JUDGEMENT] For SensEURCity gases, "gain" and "bias" exist only after converting nA to concentration. The PM channels share units with the reference and are easier.

### Gaps
- No event catalogue (storms, grid disturbances) was linked to any of these datasets here.
- No dataset found with natural duplicate or DST errors that are documented as such.

## Which leads were set aside, and why?

### Takeaway
Several leads have excellent evidence but fail on access, regular sampling or size. Others were not investigated in this pass and should not be read as rejected on evidence.

### Cited Findings
- **ARM**: a free user account is needed to access data [OPENED] — [arm.gov/data](https://www.arm.gov/data/). Its Data Quality Reports can include equations to adjust data [DESCRIBED] — [ARM data quality reporting](https://arm.gov/data/data-quality-program/data-quality-reporting). The report service was in maintenance on the research date.
- **NEON triple aspirated air temperature**: published values are 1 and 30 min averages derived from three 1 Hz sensors. The product log records wrong calibration information applied at some sites from 2018-01 to 2018-10 [OPENED] — [NEON product API](https://data.neonscience.org/api/v0/products/DP1.00003.001). Anonymous file requests returned "403 Access Denied" for the months tried.
- **WHOTS mooring**: clocks checked with an ice-bag temperature spike before deployment and after recovery, no drift beyond the sampling interval; post-recovery temperature offsets not above 0.0025 °C; conductivity drift often non-linear [OPENED] — [Santiago-Mandujano et al. 2016](https://www.soest.hawaii.edu/whots/docs/os2016WHOTSMicroCats.pdf). University of Hawaii data access goes through a [registration page](https://www.soest.hawaii.edu/whots/register4data.php).
- **Argo**: original salinity (PSAL) and delayed-mode adjusted salinity (PSAL_ADJUSTED) are both kept, with flag 3 or 4 on drifting data [DESCRIBED] — [Argo salinity notice](https://argo.ucsd.edu/?p=4785). It is profile data, not a regular time series.

### Inferences
- [JUDGEMENT] WHOTS conductivity is the best real example of non-linear drift found, so it is worth citing when justifying drift shapes even if the data are not used.
- [JUDGEMENT] Argo and WHOTS can support the choice of realistic drift models without entering the benchmark.

### Gaps
Not investigated in this pass, so no claim is made about them: BSRN, ICOS, FLUXNET, USGS streamflow, NDBC, OOI data access, IMOS data access, PMU datasets, LIGO, SKAB, SMAP, HAI, SWaT, BLOND, ACS-F2, UK-DALE, REFIT, Pecan Street, GEFCom, PVDAQ, C-MAPSS, UCI hydraulic rig, Building Data Genome 2.
