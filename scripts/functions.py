#!/usr/bin/env python3

""" This file includes the functions to process a CTD profile """

import os
import yaml
import netCDF4
import numpy as np
import pandas as pd
import seawater as sw
import matplotlib.pyplot as plt
import pyrsktools


def load_directories(yaml_path, lake):
    with open(yaml_path, "r") as f:
        directories = yaml.load(f, Loader=yaml.FullLoader)
    for directory in directories.keys():
        directories[directory] = directories[directory].replace("{lake}", lake)
        if not os.path.exists(directories[directory]):
            os.makedirs(directories[directory])
    return directories

# Load metadata
def load_metadata(yaml_path):
    with open(yaml_path, "r") as f:
        metadata = yaml.load(f, Loader=yaml.FullLoader)
    return metadata

# Ambühl formula
def compute_K(temperature):
    return 1.721183 - 0.05413696 * temperature + 0.0011484224 * temperature ** 2 - 0.00001226563 * temperature ** 3


def density(temperature, salinity):
    rho = 1e3 * (
                0.9998395 + 6.7914e-5 * temperature - 9.0894e-6 * temperature ** 2 + 1.0171e-7 * temperature ** 3 -
                1.2846e-9 * temperature ** 4 + 1.1592e-11 * temperature ** 5 - 5.0125e-14 * temperature ** 6 + (
                    8.181e-4 - 3.85e-6 * temperature + 4.96e-8 * temperature ** 2) * salinity)
    return rho

# Function taken from CTD pipeline of James/Tomy
def pressure_correction(T, latitude, altitude):
    mmHg_mb = 0.750061683
    mmHg_inHg = 25.3970886
    standard_pressure_sea_level = 29.92126
    standard_temperature_sea_level = 15 + 273.15
    gravitational_acceleration = gr = sw.g(latitude)
    air_molar_mass = 0.0289644
    universal_gas_constant = 8.31447
    baro = (1. / mmHg_mb) * mmHg_inHg * standard_pressure_sea_level * np.exp(
        (-gravitational_acceleration * air_molar_mass * altitude) / (
                    universal_gas_constant * standard_temperature_sea_level))
    u = 10 ** (8.10765 - 1750.286 / (235 + T))
    press_corr = (baro * mmHg_mb - u) / (760 - u)
    return press_corr

def is_number(n):
    try:
        float(n)
    except ValueError:
        return False
    else:
        return True


class ProcessCTD(object):
    def __init__(self):
        self.water_entry_index = False
        self.submerged_index = False
        self.bottom_of_profile_index = False

        self.general_attributes = {
            "institution": "Eawag",
            "source": "Eawag small lake CTD profiles",
            "references": "Eawag small lake CTD profiles",
            "history": "See history on Renku",
            "conventions": "CF 1.7",
            "comment": "Data from an RBR CTD",
            "title": "Small lake CTD profiles",
        }

        self.dimensions = {
            'Depth': {'dim_name': 'depth', 'dim_size': None}
        }

        self.variables = {
            'time': {'var_name': 'time', 'dim': ('depth',), 'unit': ['seconds since 1970-01-01 00:00:00'],
                     'longname': 'time', "min": 1500000000, "max": 2000000000},
            'depth': {'var_name': 'depth', 'dim': ('depth',), 'unit': ['m'], 'longname': 'depth', "min": 0,
                      "max": 100},
            'press': {'var_name': 'press', 'dim': ('depth',), 'unit': ['dbar'], 'longname': 'pressure', "min": 0,
                      "max": 100},
            'temp': {'var_name': 'temp', 'dim': ('depth',), 'unit': ['degC', 'C'], 'longname': 'temperature', "min": -5,
                     "max": 40},
            'cond': {'var_name': 'cond', 'dim': ('depth',), 'unit': ['mS/cm'], 'longname': 'conductivity', "min": 0,
                     "max": 100},
            'cond20': {'var_name': 'cond20', 'dim': ('depth',), 'unit': ['mS/cm'], 'longname': 'conductivity at 20 °C', "min": 0,
                     "max": 100},
            'salin': {'var_name': 'salinity', 'dim': ('depth',), 'unit': ['PSU', 'ppt'], 'longname': 'salinity',
                      "min": 0, "max": 1000},
            'rho': {'var_name': "rho", 'dim': ('depth',), 'unit': ['kg/m3'], 'longname': "Density",
                      "min": 900, "max": 1100}
        }

        self.data = {}

    def read_data(self, input_file_path, date):
        # Open and read the RSK file
        rsk = pyrsktools.RSK(input_file_path)
        rsk.open()
        start = pd.to_datetime(date)
        print(start)
        if input_file_path.split("\\")[1] == "205750_20230905_1236.rsk":
            print('Special treatment for Meiefallseeli 2023')
            rsk.readdata(t1=pd.to_datetime(date,format='%Y%m%d%H%M'),t2=pd.to_datetime("20230905095200",format='%Y%m%d%H%M%S'))
        else:
            rsk.readdata(t1=pd.to_datetime(date,format='%Y%m%d%H%M'))

        self.rsk = rsk
        self.input_file_path = input_file_path

    def compute_pressure_and_depth(self, lat, patm):
        # Derive sea pressure from total pressure (note that sea pressure is just the relative pressure, i.e. pressure - patm). There is nothing specific to ocean so we use the rsk method
        self.rsk.deriveseapressure(patm=patm)

        # Calculate salinity from conductivity and append the channel to the rsk file. Note that we don't use the method of pyrsktools because the latter is for seawater
        cond20 = compute_K(self.rsk.data["temperature"]) * self.rsk.data["conductivity"] # in mS/cm
        self.rsk.appendchannel(pyrsktools.channels.SpecificConductivity, cond20)
        
        y_cond = 0.90e-3 # According to Wüest et al., 1996 with only calcium carbonates
        salinity = y_cond * cond20 * 1000 # conversion factor mS/cm => uS/cm
        self.rsk.appendchannel(pyrsktools.channels.Salinity, salinity)

        # freshwater density
        rho = density(self.rsk.data["temperature"], salinity)

        # Compute depth.
        depth = 1e4 * self.rsk.data["sea_pressure"] / rho / sw.g(lat)
        self.rsk.appendchannel(pyrsktools.channels.Depth, depth)

        # This method is for sea water
        #rsk.derivedepth(latitude=lat)

    def compute_o2_sat(self, filename, latitude, altitude):
        self.instrument_id = filename.split("_")[0]

        if not self.instrument_id == "060506":
            self.variables['DO_sat'] = {'var_name': 'DO_sat', 'dim': ('depth',), 'unit': ['%'], 'longname': 'oxygen saturation', "min": 0,"max": 250}
            self.variables['DO_conc'] = {'var_name': 'DO_mg', 'dim': ('depth',), 'unit': ['mg/l'], 'longname': 'oxygen concentration',"min": 0, "max": 1000}
        
        # Instrument with optical DO. DO output is given as concentration in umol/L and we compute saturation
        if self.instrument_id == "205750":
            self.rsk.deriveO2(toDerive="saturation")
            self.rsk.data["dissolved_o2_saturation"] = self.rsk.data["dissolved_o2_saturation"]/pressure_correction(self.rsk.data["temperature"], latitude, altitude)
            self.rsk.data["dissolved_o2_concentration"] = self.rsk.data["dissolved_o2_concentration"]/32

        # Instrument with chemical DO. DO output is given as saturation and we compute concentration in mg/L
        elif self.instrument_id == "066131":
            self.rsk.deriveO2(toDerive="concentration", unit="mg/l")
        self.rsk.printchannels()

    def extract_profile(self, profile_number):
        if self.input_file_path.split("\\")[1] == "205750_20230905_1236.rsk":
            print('Special treatment for Meiefallseeli 2023')
            self.rsk.computeprofiles(pressureThreshold=2.0,conductivityThreshold=0.01)
        else:
            self.rsk.computeprofiles(pressureThreshold=0.5,conductivityThreshold=0.0)
        self.rsk.derivevelocity()
        self.rsk.removeloops(direction="down",threshold=0.02)

    def binaverage_data(self):
        self.rsk.binaverage(binBy = "depth", binSize = 0.10, boundary = 0, direction = "down")

    def plot_data(self):
        # Plot to check which profile in the rsk file is the right one (comment "profiles_number" to see all profiles)
        fig, axes = self.rsk.plotprofiles(
            channels=["conductivity", "temperature","velocity"],
            #profiles=profile_number,
            direction="down",
            reference="depth"
        )
        fig.set_size_inches(12, 8,forward=True)
        axes[0].legend(range(0,20))

        plt.show()

    def rsk_to_CTD(self,profile_number, date, level):
        profileIndices = self.rsk.getprofilesindices(direction="down")

        self.data["depth"] = self.rsk.data["depth"][profileIndices[profile_number]]
        self.data["press"] = self.rsk.data["sea_pressure"][profileIndices[profile_number]]
        self.data["temp"] = self.rsk.data["temperature"][profileIndices[profile_number]]
        self.data["cond"] = self.rsk.data["conductivity"][profileIndices[profile_number]]
        self.data["cond20"] = self.rsk.data["specific_conductivity"][profileIndices[profile_number]]
        if level == "L2" and not self.instrument_id == "060506":
            self.data["DO_conc"] = self.rsk.data["dissolved_o2_concentration"][profileIndices[profile_number]]
            self.data["DO_sat"] = self.rsk.data["dissolved_o2_saturation"][profileIndices[profile_number]]
        self.data["salin"] = self.rsk.data["salinity"][profileIndices[profile_number]]
        self.data["rho"] = density(self.data["temp"], self.data["salin"])
        self.data['time'] = pd.to_datetime(date,format='%Y%m%d%H%M').timestamp()*np.ones(len(self.data["depth"]))

    def export_to_netcdf(self, output_directory, level, lake, date):
        filename = level + "_" + lake + "_" + date + ".nc"
        filepath = os.path.join(output_directory, filename)
        ncfile = netCDF4.Dataset(filepath, mode='w', format='NETCDF4')

        # Add global attributes
        for key in self.general_attributes:
            safe_key = key.replace("/"," ")
            setattr(ncfile, safe_key, self.general_attributes[key])

        # Create Dimensions
        for key, values in self.dimensions.items():
            ncfile.createDimension(values['dim_name'], values['dim_size'])

        # Create Variables
        for key, values in self.variables.items():
            if not (level == 'L2' and any(s in key for s in ['qual'])):
                if not (level == 'L1' and ('DO' in key)):
                    var = ncfile.createVariable(values["var_name"], np.float64, values["dim"])
                    var.units = values["unit"][0]
                    var.long_name = values["longname"]
                    var[:] = self.data[key]

        # Close NetCDF file
        ncfile.close()

    def quality_assurance(self):
        variables = self.variables.copy().items()
        for key, values in variables:
            name = key + "_qual"
            self.variables[name] = {'var_name': name, 'dim': ('depth',),
                                    'unit': '0 = nothing to report, 1 = more investigation',
                                    'longname': name, }
            qa_data = []
            d = self.data[key]

            for i in range(len(d)):
                qa = 0
                if self.bottom_of_profile_index and i > self.bottom_of_profile_index:
                    qa = 1
                if self.submerged_index and i < self.submerged_index:
                    qa = 1
                if not is_number(d[i]):
                    qa = 1
                if "min" in values and float(d[i]) < float(values["min"]):
                    qa = 1
                if "max" in values and float(d[i]) > float(values["max"]):
                    qa = 1

                # Conductivity below 2 uS/cm is atmosphere (probably not needed)                    
                if key == "cond":
                    if float(d[i]) < 0.002:
                        qa = 1

                qa_data.append(qa)

            self.data[name] = np.asarray(qa_data)

    def mask_data(self):
        # Replace bad values from Level 1B by NaN
        variables = self.variables.copy().items()
        for key, values in variables:
            if '_qual' not in key:
                key_qual = key + '_qual'

                idx = np.array(self.data[key_qual]) > 0

                masked_data = np.array(self.data[key])
                masked_data[idx] = np.nan

                self.data[key] = masked_data

        variables = self.variables.copy().items()
        # Remove data where depth is nan
        del_ind = []
        for i in range(len(self.data["depth"])):
            if np.isnan(self.data["depth"][i]):
                del_ind.append(i)
        for key, values in variables:
            if '_qual' not in key:
                self.data[key] = np.delete(self.data[key],del_ind)