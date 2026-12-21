#!/usr/bin/env bash

shopt -s nullglob

escape_tag_value() {
  local val="$1"
  val="${val//\\/\\\\}"   # escape backslashes
  val="${val//,/\\,}"     # escape commas
  val="${val// /\\ }"     # escape spaces
  echo "$val" | tr -cd '[:print:]' # remove funny codepoints
}

file_to_process=$1
file_to_store=$2
station_name=$3
#instrument_name=$4
#instrument_tz=$5

instrument_name=mic
intrument_tz=UTC

echo $file_to_process
echo $file_to_store

DT=$(echo ${file_to_process}|sed 's|^.*soundscape_quality_.*_\(.*\)-\(.*\)-\(.*\)_\(.*\)-\(..\)-\(..\).csv|\3-\1-\2T\4:\5:\6Z|')

TS=$(date  -d "$DT" +%s 2>/dev/null)"000000000" || exit 0

cat ${file_to_process} | gawk -v dt="$DT" -v ts="$TS" -v stn="$station_name" -v ins="$instrument_name" '
    BEGIN { FS = "," }
    {
        for (i = 1; i <= NF; i++) {
            gsub(/^[[:space:]]+|[[:space:]]+$/, "", $i)
            if ($i != "") {
                sum += $i
                count++
            }
        }
    }
    END {
        if (count > 0)
            printf "%s,%s,%.1f,%d\n", dt, stn, sum / count, count
            printf "soundscape,installation=REPLACEME,instrument=%s mean=%.2g,count=%d %s\n", ins, sum / count, count, ts
    }
    ' > ${file_to_store}_temp

cat ${file_to_store}_temp | grep -v '^sound' > "${file_to_store}.csv"

station_name_lp=$(escape_tag_value "$station_name")
escaped_stn_name=$(printf '%s' "$station_name_lp" | sed -e 's/[\\&|]/\\&/g')

echo "$station_name_lp"
cat ${file_to_store}_temp | grep '^sound' | sed "s|REPLACEME|${escaped_stn_name}|" > "${file_to_store}.lp"

