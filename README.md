# small_lake_ctd_profiles

CTD profiles from small Swiss lakes

## Project information

This is a git data repository for the RBR CTDO (conductivity, temperature, depth, oxygen) data of the profiles in small lakes within the BAFU temperature monitoring pilote project or from other related projects.
Owner: Swiss Federal Institute of Aquatic Science and Technology (Eawag)
Contact: Fabian Bärenbold (fabian.baerenbold@eawag.ch), Damien Bouffard (damien.bouffard@eawag.ch) or Martin Schmid (martin.schmid@eawag.ch)

## Instruments

The instruments used are RBR concertos with SN 205750 and 066131 from Eawag.
The initial accuracies for temperature and conductivity are +-0.002 °C and 0.003 mS/cm with stabilities of 0.002 °C and 0.010 mS/cm per year respectively.
Accuracy of DO: +-2 %
Note that conductivity is given at the ambient temperature of the respective depth (not specific conductivity!).

## Data

The data can be found in the folder `data`. The data is structured as follows:

- **metadata**: Metadata including coordinates, altitude, file names, start datetime and profile number

- **Level 0**: Raw data in rsk file. One file includes all data which was measured during a campaign (until download and deletion of data from instrument).

- **Level 1A**: Raw data + relative pressure and depth stored to NetCDF file as depth profile (extracted from data file using the user-defined "profile number"). Attributes (such as sensors used, units, description of data, etc.) are added to the data.

- **Level 2**: Dissolved oxygen is computed from O2 saturation (or vice versa) and the data is bin-averaged (to 0.10 m). Quality check is done and the bad data is masked.

## Quality assurance

Quality checks include range validation, data type checking and flagging missing data.

## Data processing

Add the rsk file to the Level0 folder and add the metadata (file name, datetime and profile number) to the existing metadata file. The initial profile number should be 0 (i.e. the first profile in the data file). When running the script, a plot will pop-up and help to decide which profile number is best.
The python processing scripts are stored in the `scripts` folder. The main script can be run (install Python 3.8 or newer) by changing the
lake name and measurement period in the main file and then using the following command:
```bash
python .\main.py
```