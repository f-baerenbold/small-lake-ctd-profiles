#!/usr/bin/env python3

""" This is an simple example of how to process raw sensor data. """
import os
from functions import load_directories, ProcessCTD, load_metadata

# Inkwilersee
# Geistsee
# Lenkerseeli
# Stockseewli
# Meiefallseeli
# OberesBaenzlauiseeli
# Weiherhus
# LacdeTaney
# LacdeMorgins
# LacduGrandSaintBernard
# LakeAegeri
# LakeMurten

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
    
    # For this dates there was a problem with the timestamp of the instrument. We need the "wrong" date for the file reading, but we need the right one afterwards
    if metadata["Date"][i] == "202208130600":
        metadata["Date"][i] = "202208040700"

    if metadata["Date"][i] == "202207240800":
        metadata["Date"][i] = "202207190720"

    if metadata["Date"][i] == "202207281200":
        metadata["Date"][i] = "202207191305"

    if metadata["Date"][i] == "202207281000":
        metadata["Date"][i] = "202207191115"

    # Compute relative pressure and depth and find the right profile in the datafile
    CTD.compute_pressure_and_depth(metadata["Latitude"], metadata["Patm"][i])
    CTD.extract_profile(metadata["Profile_number"][i])

    # Copy to CTD object and export as Level 1 data
    CTD.rsk_to_CTD(metadata["Profile_number"][i], metadata["Date"][i], "L1")
    CTD.export_to_netcdf(directories["Level1_dir"], "L1", lake, metadata["Date"][i])

    # Compute dissolved O2 from saturation (or vice versa, depending on instrument)
    CTD.compute_o2_sat(files[i], metadata["Latitude"], metadata["Altitude"])

    # Bin-average data (not reasonable here because of rather low vertical resolution of 5-15 cm...)
    #CTD.binaverage_data()

    # Plot data (to identify the correct profile)
    CTD.plot_data()

    # Copy from rsk to CTD object again (O2 calculation and bin-averaging are done within the rsk database), do quality assurance and export as Level 2 data
    CTD.rsk_to_CTD(metadata["Profile_number"][i], metadata["Date"][i], "L2")
    CTD.quality_assurance()
    CTD.mask_data()
    CTD.export_to_netcdf(directories["Level2_dir"], "L2", lake, metadata["Date"][i])

print("Data successfully converted.")
