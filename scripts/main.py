#!/usr/bin/env python3

""" This is an simple example of how to process raw sensor data. """
import os
from functions import load_directories, ProcessCTD, load_metadata

# Inkwilersee, Geistsee, Lenkerseeli, Stockseeli, Meiefallseeli, OberesBaenzlauiseeli, Weiherhus

lake = "OberesBaenzlauiseeli"

# Load directory names
directories = load_directories("directories.yaml", lake)

# Load metadata
metadata = load_metadata(directories["Level0_dir"] + '/' + 'metadata_' + lake + '.yaml')

# Look for available files
#files = os.listdir(directories["Level0_dir"])
#del file_list[-1] # delete metadata file from list of profile files
files = metadata["Files"]

for i in range(len(files)):
    print(os.path.join(directories["Level0_dir"], files[i] + '.rsk'))
    CTD = ProcessCTD()
    CTD.read_data(os.path.join(directories["Level0_dir"], files[i] + '.rsk'), metadata["Date"][i])
    
    # For this date there was a problem with the timestamp of the instrument. We need the "wrong" date for the file reading, but we need the right one afterwards
    if metadata["Date"][i] == "202208130600":
        metadata["Date"][i] = "202208040700"

    # Calculations
    CTD.compute_pressure_and_depth(metadata["Latitude"], metadata["Patm"][i])
    CTD.compute_o2_sat(files[i], metadata["Latitude"], metadata["Altitude"])
    CTD.extract_profile(metadata["Profile_number"][i])

    # Export and quality assurance
    CTD.rsk_to_CTD(metadata["Profile_number"][i], metadata["Date"][i])
    CTD.export_to_netcdf(directories["Level1A_dir"], "L1A", lake, metadata["Date"][i])
    CTD.quality_assurance()
    CTD.export_to_netcdf(directories["Level1B_dir"], "L1B", lake, metadata["Date"][i])
    CTD.mask_data()
    CTD.export_to_netcdf(directories["Level2_dir"], "L2", lake, metadata["Date"][i])

print("Data successfully converted.")
