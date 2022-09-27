#!/usr/bin/env python3

""" This is an simple example of how to process raw sensor data. """
import os
from functions import load_directories, ProcessCTD, load_metadata

lakes = {"Inkwilersee": {"lat": 47.198, "long": 7.664, "alt": 461},
         "Geistsee": {"lat": 46.762, "long": 7.535, "alt": 660},
         "Lenkerseeli": {"lat": 46.449, "long": 7.443, "alt": 1065},
         "Stockseewli": {"lat": 46.600, "long": 8.325, "alt": 1620},
         "Meiefallseeli": {"lat": 46.587, "long": 7.585, "alt": 1899},
         "Oberes Baenzlauiseeli": {"lat": 46.693, "long": 8.287, "alt": 2216},
         "Waldweiher": {"lat": 47.048, "long": 8.285, "alt": 553},
         "Weiherhus": {"lat": 47.041, "long": 8.219, "alt": 475}}

lake = "Lenkerseeli"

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
    CTD.read_data(os.path.join(directories["Level0_dir"], files[i] + '.rsk'))

    # Calculations
    CTD.compute_pressure_and_depth(metadata["Latitude"], metadata["Patm"][i])
    CTD.compute_o2_sat()
    CTD.extract_profile(metadata["Profile_number"][i])

    # Export and quality assurance
    CTD.rsk_to_CTD(metadata["Profile_number"][i])
    CTD.export_to_netcdf(directories["Level1A_dir"], "L1A", lake, metadata["Date"][i])
    CTD.quality_assurance()
    CTD.export_to_netcdf(directories["Level1B_dir"], "L1B", lake, metadata["Date"][i])
    CTD.mask_data()
    CTD.export_to_netcdf(directories["Level2_dir"], "L2", lake, metadata["Date"][i])

print("Data successfully converted.")
