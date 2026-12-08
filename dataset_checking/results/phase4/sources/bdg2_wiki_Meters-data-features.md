In [meters folder](https://github.com/buds-lab/building-data-genome-project-2/tree/master/data/meters) there are three subfolders:

- [Raw](#raw)
- [Cleaned](#clean)
- [Kaggle](#kaggle)



# Raw <a name="raw"></a>
As the name says, these are the raw data sets, the original data for each meter. All energy meters are in **kWh** and all volume meters in **litres**. There is a data set for each kind of meter: electricity, hotwater, chilledwater, steam, water, irrigation, solar and gas. Each data set contains the <code>timestamp</code> in the format YYYY-MM-DD hh:mm:ss (local timezone) and one column per building with the meter reading. There is a reading per hour. 

# Cleaned <a name="clean"></a>
This folder contains all cleaned meters data sets. The following data was replaced with `NaN`:

- [Outliers](https://github.com/buds-lab/building-data-genome-project-2/blob/master/notebooks/05_Anomaly-detection.ipynb), detected with [Seasonal Hybrid ESD (S-H-ESD)](https://github.com/twitter/AnomalyDetection)
- Zero readings longer than 24 continuous hours: is assumed here that continous zero-readings that long are consequence of a problem in the meter OR that the system is down because of the season.
- Zero readings in electricity: electricity meter reading shouldn't be absolute zero.

In [this notebook](https://github.com/buds-lab/building-data-genome-project-2/blob/master/notebooks/10_Cleaned-dataset.ipynb) can be found the process to create them.

# Kaggle <a name="kaggle"></a>
For the [Kaggle's ASHRAE great energy predictor III competition](https://www.kaggle.com/c/ashrae-energy-prediction) data for electricity, chilled water, hotwater and steam from [selected buildings](https://github.com/buds-lab/building-data-genome-project-2/wiki/BDG-Kaggle-mapping) were used. This energy data was not completely converted to kWh; in the following table can be found the Kaggle competition units and the conversion factors -in brackets- to unify them.<br>
The [`kaggle`](https://github.com/buds-lab/building-data-genome-project-2/tree/master/data/meters/kaggle) data set found in this repository is the data used as public leaderboard for the competition. This is 2017 meter reading data of buildings-meters selected for the competition.

|   Site   | Kaggle Site ID |        chilledwater       |        electricity        |          hotwater         |        steam       |
|:--------:|:---------:|:-------------------------:|:-------------------------:|:-------------------------:|:------------------:|
| Panther  |     0     | kBTU *(1 kWh = kBTU *   0.293071)* | kBTU *(1 kWh = kBTU *   0.293071)* | -                         | -                  |
| Robin    |     1     | -                         | kWh                       | -                         | -                  |
| Fox      |     2     | tons *(1 kWh = tons * 3.51685)*    | kWh                       | mmBTU *(1 kWh = mmBTU * 293.071)*   | -                  |
| Rat      |     3     | -                         | kWh                       | -                         | -                  |
| Bear     |     4     | -                         | kWh                       | -                         | -                  |
| Lamb     |     5     | -                         | kWh                       | -                         | -                  |
| Peacock  |     6     | tons *(1 kWh = tons * 3.51685)*    | kWh                       | -                         | lbs *(1 litre = lbs* 0.305)* |
| Moose    |     7     | MJ *(1 kWh = MJ * 0.277778)*  | MJ *(1 kWh = MJ * 0.277778)*  | -                         | -                  |
| Gator    |     8     | -                         | kWh                       | -                         | -                  |
| Bull     |     9     | tons *(1 kWh = tons * 3.51685)*    | kWh                       | -                         | lbs *(1 litre = lbs* 0.305)* |
| Bobcat   |     10    | kBTU *(1 kWh = kBTU *   0.293071)* | kWh                       | kBTU *(1 kWh = kBTU *   0.293071)* | -                  |
| Crow     |     11    | KWh                       | kWh                       | -                         | -                  |
| Wolf     |     12    | -                         | kWh                       | -                         | -                  |
| Hog      |     13    | tons *(1 kWh = tons * 3.51685)*    | kWh                       | -                         | lbs *(1 litre = lbs* 0.305)* |
| Eagle    |     14    | mmBTU *(1 kWh = mmBTU * 293.071)*   | kWh                       | mmBTU *(1 kWh = mmBTU * 293.071)*   | lbs *(1 litre = lbs* 0.305)* |
| Cockatoo |     15    | tons *(1 kWh = tons * 3.51685)*    | kWh                       | tons *(1 kWh = tons * 3.51685)*    | lbs *(1 litre = lbs* 0.305)* |



