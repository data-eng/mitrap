import sys
import pandas
import numpy

infile = sys.argv[1]

df = pandas.read_csv( infile, parse_dates=["datetime"] ).set_index( "datetime" )

for idx in df.index:
    stn = sys.argv[2].replace(" ","\\ ")
    ins = sys.argv[3].replace(" ","\\ ")
    val = df.loc[idx,"org_conc"]
    err = df.loc[idx,"org_conc_err"] 
    val_upper = val + err
    val_lower = val - err
    if val_lower < 0: val_lower = 0.0
    print( f"org,installation={stn},instrument={ins} ppcc={val:.3f},ppcc_lo={val_lower:.3f},ppcc_hi={val_upper:.3f} {int(1e9*idx.timestamp())}" )

