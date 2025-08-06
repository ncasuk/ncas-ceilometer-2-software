# ncas-ceilometer-2-software

Software for processing raw data from ncas-ceilometer-2 instrument into NCAS-GENERAL compliant netCDF4 format.

## Requirements
* Python 3.10 +
* ncas_amof_netcdf_template
* netcdf4
* numpy
* pandas

## Usage
Minimal usage is `python process_ceilometer.py <raw_data_file>`. This will use a few default values, which may or may not be useful (for example, no metadata file will be provided).

For all available options, run `python process_ceilometer.py -h`.

### Scripts
A couple of bash scripts are provided to help:
1. `make_netcdf.sh`
* This finds the folder within the overall raw data folder with today's date (in `YYYYmmdd` format), joins all the files within that folder into one file (raw data is saved in hourly files at site), and uses that as the input to `process_ceilometer.py`, along with specifying a few other options.
* Defaults to today's date, but this can be overridden by providing a date as an argument when running the script, e.g. `./make_netcdf.sh 20241117`
* There are a few variables within the script that may need editing:
  * `data_path` - where the raw data is
  * `temp_path` - a folder in which the concatenated file from all the raw data for the given day is made
  * `output_path` - folder to write the netCDF file to
  * `python_path` - the python environment executable to use

2. `make_yesterday_netcdf.sh`
* This passes "yesterday" as the date option to the `make_netcdf.sh` file.
