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
settings['refined_cellsize_override'] = [['source_208', 0.208], ['source_209', 0.085], ['source_210', 0.095], ['source_211', 0.095], ['source_216', 0.095], ['source_217', 0.095], ['source_220', 0.125], ['source_222', 0.125], ['source_223', 0.16], ['source_224', 0.16], ['source_228', 0.208], ['source_229', 0.085], ['source_232', 0.125], ['source_233', 0.125], ['source_238', 0.139], ['source_239', 0.139], ['source_244', 0.139], ['source_245', 0.139], ['source_246', 0.125], ['source_249', 0.125], ['source_252', 0.125], ['source_253', 0.0938], ['source_254', 0.0938], ['source_257', 0.125], ['source_260', 0.111], ['source_261', 0.125], ['source_262', 0.125], ['source_263', 0.125], ['source_265', 0.125], ['source_267', 0.125], ['source_268', 0.111], ['source_269', 0.125], ['source_270', 0.125], ['source_271', 0.125], ['source_273', 0.25], ['source_274', 0.125], ['source_275', 0.125], ['source_276', 0.125], ['source_277', 0.125], ['source_278', 0.125], ['source_279', 0.25], ['source_280', 0.125], ['source_282', 0.25], ['source_283', 0.125], ['source_284', 0.125], ['source_287', 0.125], ['source_288', 0.125], ['source_290', 0.0663], ['source_291', 0.129], ['source_294', 0.125], ['source_295', 0.125], ['source_297', 0.125], ['source_298', 0.125], ['source_299', 0.25], ['source_301', 0.25], ['source_302', 0.125], ['source_303', 0.125], ['source_304', 0.125], ['source_305', 0.125], ['source_306', 0.125], ['source_307', 0.125], ['source_308', 0.25], ['source_309', 0.125], ['source_316', 0.144], ['source_318', 0.125], ['source_319', 0.25], ['source_323', 0.125]]
settings['GdsFile'] = 'thermal_lo_all_filled.gds'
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
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.00483694, source_layernum=208, target_layername='HEAT_RESISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.00124368, source_layernum=209, target_layername='HEAT_RESISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.000654168, source_layernum=210, target_layername='HEAT_RESISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.000554329, source_layernum=211, target_layername='HEAT_RESISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.00050988, source_layernum=212, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.000588527, source_layernum=213, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.00102058, source_layernum=214, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.00102063, source_layernum=215, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.00065525, source_layernum=216, target_layername='HEAT_RESISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.000563942, source_layernum=217, target_layername='HEAT_RESISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.000479851, source_layernum=218, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.000488878, source_layernum=219, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.000198333, source_layernum=220, target_layername='HEAT_RESISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.00581307, source_layernum=221, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.000401783, source_layernum=222, target_layername='HEAT_RESISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.00051631, source_layernum=223, target_layername='HEAT_RESISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.000516311, source_layernum=224, target_layername='HEAT_RESISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.000487661, source_layernum=225, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.00049742, source_layernum=226, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.0096693, source_layernum=227, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.00489662, source_layernum=228, target_layername='HEAT_RESISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.00124368, source_layernum=229, target_layername='HEAT_RESISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.00162143, source_layernum=230, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.0016064, source_layernum=231, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=9.01761e-06, source_layernum=232, target_layername='HEAT_RESISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=8.85863e-06, source_layernum=233, target_layername='HEAT_RESISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.00195714, source_layernum=234, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.00197519, source_layernum=235, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.00091445, source_layernum=236, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.000945304, source_layernum=237, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.000984558, source_layernum=238, target_layername='HEAT_RESISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.00093575, source_layernum=239, target_layername='HEAT_RESISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.000924404, source_layernum=240, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.000971866, source_layernum=241, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.00205211, source_layernum=242, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.00205361, source_layernum=243, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.00100395, source_layernum=244, target_layername='HEAT_RESISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.000932001, source_layernum=245, target_layername='HEAT_RESISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=5.26572e-06, source_layernum=246, target_layername='HEAT_RESISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.000845123, source_layernum=247, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.000866793, source_layernum=248, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=5.27341e-06, source_layernum=249, target_layername='HEAT_RESISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.000307333, source_layernum=252, target_layername='HEAT_RESISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.000786142, source_layernum=253, target_layername='HEAT_RESISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.00078615, source_layernum=254, target_layername='HEAT_RESISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.000867776, source_layernum=255, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.000859042, source_layernum=256, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.000317992, source_layernum=257, target_layername='HEAT_RESISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.00196696, source_layernum=258, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.00195804, source_layernum=259, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.00260476, source_layernum=260, target_layername='HEAT_RESISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=6.19324e-05, source_layernum=261, target_layername='HEAT_RESISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=1.45907e-05, source_layernum=262, target_layername='HEAT_RESISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=6.25499e-05, source_layernum=263, target_layername='HEAT_RESISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.00371017, source_layernum=264, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.00353747, source_layernum=265, target_layername='HEAT_RESISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.0036591, source_layernum=266, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=1.47223e-05, source_layernum=267, target_layername='HEAT_RESISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.00261849, source_layernum=268, target_layername='HEAT_RESISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.000320447, source_layernum=269, target_layername='HEAT_RESISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.000311718, source_layernum=270, target_layername='HEAT_RESISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.000878467, source_layernum=271, target_layername='HEAT_RESISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.00045816, source_layernum=272, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=8.80084e-05, source_layernum=273, target_layername='HEAT_RESISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=8.26525e-05, source_layernum=274, target_layername='HEAT_RESISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=8.17482e-05, source_layernum=275, target_layername='HEAT_RESISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.000297747, source_layernum=276, target_layername='HEAT_RESISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.000167401, source_layernum=277, target_layername='HEAT_RESISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.000327106, source_layernum=278, target_layername='HEAT_RESISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.000108582, source_layernum=279, target_layername='HEAT_RESISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=1.13785e-06, source_layernum=280, target_layername='HEAT_RESISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.00271786, source_layernum=281, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.0054475, source_layernum=282, target_layername='HEAT_RESISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=1.47627e-05, source_layernum=283, target_layername='HEAT_RESISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=3.44758e-05, source_layernum=284, target_layername='HEAT_RESISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.00529035, source_layernum=285, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.00163607, source_layernum=286, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=3.06382e-06, source_layernum=287, target_layername='HEAT_RESISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=1.31595e-05, source_layernum=288, target_layername='HEAT_RESISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.000611204, source_layernum=289, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.00351929, source_layernum=290, target_layername='HEAT_RESISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.00570101, source_layernum=291, target_layername='HEAT_RESISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.00525814, source_layernum=292, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.00162304, source_layernum=293, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=1.2972e-05, source_layernum=294, target_layername='HEAT_RESISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=2.9588e-06, source_layernum=295, target_layername='HEAT_RESISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.0027072, source_layernum=296, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=3.5186e-05, source_layernum=297, target_layername='HEAT_RESISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=1.48808e-05, source_layernum=298, target_layername='HEAT_RESISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.00543547, source_layernum=299, target_layername='HEAT_RESISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.000107074, source_layernum=301, target_layername='HEAT_RESISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.000163785, source_layernum=302, target_layername='HEAT_RESISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.000295408, source_layernum=303, target_layername='HEAT_RESISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.00033123, source_layernum=304, target_layername='HEAT_RESISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.000289925, source_layernum=305, target_layername='HEAT_RESISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.000334762, source_layernum=306, target_layername='HEAT_RESISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=3.66088e-06, source_layernum=307, target_layername='HEAT_RESISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.000115004, source_layernum=308, target_layername='HEAT_RESISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=1.47343e-05, source_layernum=309, target_layername='HEAT_RESISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.00310483, source_layernum=315, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.00247248, source_layernum=316, target_layername='HEAT_RESISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.00308118, source_layernum=317, target_layername='HEAT_TRANSISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=1.48417e-05, source_layernum=318, target_layername='HEAT_RESISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=0.000113057, source_layernum=319, target_layername='HEAT_RESISTOR'))
thermal_objects.add_heatsource(simulation_setup.heatsource(power=3.53245e-06, source_layernum=323, target_layername='HEAT_RESISTOR'))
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
