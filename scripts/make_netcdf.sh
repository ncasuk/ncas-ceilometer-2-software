#!/bin/bash
#
# make netcdf files for ncas-ceilometer-2 for given date. Default is today.

data_date=${1:-today}
data_date=$(date -u -d ${data_date} +%Y%m%d)

data_path=/smb/nas-WAO_data_backup/WAO/raw_data/ncas-ceilometer-2/${data_date}
temp_path=/opt/scripts/ncas-ceilometer-2-software/tmp
output_path=/data/netcdf/ncas-ceilometer-2/L0/${data_date}
python_path=/home/earjham/miniforge3/envs/netcdf/bin/python

mkdir -p ${temp_path}
mkdir -p ${output_path}

cat ${data_path}/C_${data_date}*.txt > ${temp_path}/all_data.txt

${python_path} ../process_ceilometer.py ${temp_path}/all_data.txt -o ${output_path} -m ../metadata.csv
