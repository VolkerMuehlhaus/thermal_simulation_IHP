# Thermal model for IHP OpenPDK workflow created using setupThermal
import os, sys, subprocess

from gds2palace import *

# get path for this simulation file
script_path = utilities.get_script_path(__file__)
# use script filename as model basename
model_basename = utilities.get_basename(__file__)
# set and create directory for simulation output
sim_path = utilities.create_sim_path (script_path,model_basename,dirname='elmer_model')

# ========================= workflow settings ==========================
# preview model/mesh only, without running solver?
start_simulation = False

# Command to start simulation
run_command = ['ElmerSolver']

# ===================== input files and settings =======================
settings={}
# settings['no_gui'] = True   # no gmsh window, for unattended runs (on Linux without a display, gds2palace 0.10.4 and newer skips it by itself)
settings['unit'] = 1e-06
settings['purpose'] = [0, 20]
settings['cellname'] = 'lo_core'
settings['preprocess_gds'] = True
settings['merge_polygon_size'] = 2.0
settings['fill_factor_correction'] = True
settings['margin'] = 0.0
settings['meshsize_max'] = 100.0
settings['variable_overrides'] = {'total_thickness': 200}
settings['iterative'] = True
settings['device_heat_sources'] = 'coarse'
settings['refined_cellsize'] = 2.0
settings['GdsFile'] = 'thermal_lo_nores_filled.gds'
settings['SubstrateFile'] = '../../../SG13G2_FEM_200um.xml'
settings['elmer_thermal'] = True # create all metals as volumes, enable Elmer thermal output

# ===================== port definitions =======================
thermal_objects = simulation_setup.all_thermal_objects()
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.0016043, source_layernum=202, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.00162396, source_layernum=203, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.00581307, source_layernum=204, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.00952977, source_layernum=205, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.000518904, source_layernum=206, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.000579751, source_layernum=207, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.00050988, source_layernum=208, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.000588527, source_layernum=209, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.00102058, source_layernum=210, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.00102063, source_layernum=211, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.000479851, source_layernum=212, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.000488878, source_layernum=213, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.00581307, source_layernum=214, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.000487661, source_layernum=215, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.00049742, source_layernum=216, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.0096693, source_layernum=217, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.00162143, source_layernum=218, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.0016064, source_layernum=219, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.00195714, source_layernum=220, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.00197519, source_layernum=221, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.00091445, source_layernum=222, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.000945304, source_layernum=223, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.000924404, source_layernum=224, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.000971866, source_layernum=225, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.00205211, source_layernum=226, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.00205361, source_layernum=227, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.000845123, source_layernum=228, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.000866793, source_layernum=229, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.000867776, source_layernum=230, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.000859042, source_layernum=231, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.00196696, source_layernum=232, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.00195804, source_layernum=233, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.00371017, source_layernum=234, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.0036591, source_layernum=235, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.00045816, source_layernum=236, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.00271786, source_layernum=237, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.00529035, source_layernum=238, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.00163607, source_layernum=239, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.000611204, source_layernum=240, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.00525814, source_layernum=241, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.00162304, source_layernum=242, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.0027072, source_layernum=243, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.00310483, source_layernum=244, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.00308118, source_layernum=245, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_consttemp(simulation_setup.constanttemp(temp=298.0, source_layernum=201, target_layername='BACKSIDEGND'))

# ================= read stackup and geometries =================
materials_list, dielectrics_list, metals_list = stackup_reader.read_substrate (settings['SubstrateFile'], variable_overrides=settings['variable_overrides'])
layernumbers = metals_list.getlayernumbers()
layernumbers.extend(thermal_objects.layers)

# read geometries from GDSII
allpolygons = gds_reader.read_gds(settings['GdsFile'], 
	layernumbers,
	cellname=settings['cellname'], 
	purposelist=settings['purpose'], 
	metals_list=metals_list, 
	preprocess=settings['preprocess_gds'], 
	merge_polygon_size=settings['merge_polygon_size'],
	gds_boundary_layers=dielectrics_list.get_boundary_layers())


settings['thermal_objects'] = thermal_objects
settings['materials_list'] = materials_list
settings['dielectrics_list'] = dielectrics_list
settings['metals_list'] = metals_list
settings['layernumbers'] = layernumbers
settings['allpolygons'] = allpolygons
settings['sim_path'] = sim_path
settings['model_basename'] = model_basename


config_name, data_dir = simulation_setup.create_elmer_thermal (settings)

# run after creating mesh and Elmer model files 
if start_simulation:
  try:
      os.chdir(sim_path)
      subprocess.run(run_command, shell=True)
  except:
      print(f'Unable to run Elmer using command ',run_command)
