#!/bin/bash

file_to_process=$1
file_to_store=$2
station_name=$3
instrument_name=$4
instrument_tz=$5
bucket_name=$6

if [[ x${bucket_name} == x ]]; then
	bucket_name='mitrap006'
fi

if [[ x${instrument_tz} == x ]]; then
	instrument_tz='UTC'
fi

if [[ x${instrument_name} == x ]]; then
	instrument_name='camera'
fi

temp=$(realpath "$0") && BINDIR=$(dirname "$temp")

echo "ENV traffic: $BINDIR $instrument_tz"

python3 i${BINDIR}/traffic_unpickle.py ${file_to_process} ${file_to_store}.jsonl --workers 24

cat traffic.jsonl | python3 ${BINDIR}/traffic.py ${file_to_store}.csv

cat traffic.csv | python3 ${BINDIR}/traffic_lp.py ${station_name} > ${file_to_store}.lp

