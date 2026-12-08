########################################################################
#
# Copyright 2025–2026 IHP Authors / Volker Muehlhaus (workflow patterns)
#
# Licensed under the GNU General Public License, Version 3.0
#
########################################################################

# Default EMStudio template: Elmer thermal (steady-state heat)

import os
import sys
import subprocess

from gds2palace import *

# Model comments
# Steady-state thermal simulation for Elmer FEM.
# Define heat sources / constant-temperature boundaries below (Thermal tab).

# ======================== workflow settings ================================

start_simulation = False
run_command = ['./run_elmer']

# ===================== input files and path settings =======================

gds_filename = 'thermal_route_row6.gds'
cellname = 'row6'
XML_filename = '../../../SG13G2_FEM_200um.xml'

preprocess_gds = True
merge_polygon_size = 2.0

script_path = utilities.get_script_path(__file__)
model_basename = utilities.get_basename(__file__)
sim_path = utilities.create_sim_path(script_path, model_basename, dirname='elmer_model')
print('Simulation data directory: ', sim_path)

modelDir = os.path.dirname(os.path.abspath(__file__))
os.chdir(modelDir)

# ======================== simulation settings ================================

settings = {}

settings['unit'] = 1e-6
settings['margin'] = 0.0
settings['refined_cellsize'] = 2.0
settings['meshsize_max'] = 100.0
settings['elmer_thermal'] = True
settings['heat_flux_output'] = False  # True: heat flux + temperature gradient in results (gds2palace ≥ 0.13)
settings['no_gui'] = True
settings['fill_factor_correction'] = True
settings['iterative'] = True
settings['device_heat_sources'] = 'coarse'

# Thermal objects from GDSII marker layers (filled by EMStudio Thermal tab)
thermal_objects = simulation_setup.all_thermal_objects()
thermal_objects.add_heatsource(simulation_setup.heatsource(power=1e-05, source_layernum=202, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=1e-05, source_layernum=203, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=1e-05, source_layernum=204, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=1e-05, source_layernum=205, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=1e-05, source_layernum=206, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=1e-05, source_layernum=207, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_consttemp(simulation_setup.constanttemp(temp=298.0, source_layernum=201, target_layername='BACKSIDEGND'))

# ======================== simulation ================================

variable_overrides = {'total_thickness': 750}

materials_list, dielectrics_list, metals_list = stackup_reader.read_substrate(
    XML_filename, variable_overrides=variable_overrides)

layernumbers = metals_list.getlayernumbers()
layernumbers.extend(thermal_objects.layers)

allpolygons = gds_reader.read_gds(
    gds_filename,
    layernumbers,
    purposelist=[0, 20],
    metals_list=metals_list,
    preprocess=preprocess_gds,
    merge_polygon_size=merge_polygon_size,
    cellname=cellname)

########### create model ###########

settings['thermal_objects'] = thermal_objects
settings['materials_list'] = materials_list
settings['dielectrics_list'] = dielectrics_list
settings['metals_list'] = metals_list
settings['layernumbers'] = layernumbers
settings['allpolygons'] = allpolygons
settings['sim_path'] = sim_path
settings['model_basename'] = model_basename

config_name, data_dir = simulation_setup.create_elmer_thermal(settings)

if start_simulation:
    try:
        os.chdir(sim_path)
        subprocess.run(run_command, shell=True)
    except Exception:
        print('Unable to run Elmer using command ', run_command)
