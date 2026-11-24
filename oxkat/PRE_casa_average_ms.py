# ian.heywood@physics.ox.ac.uk

# Create the working multi-MS (MMS) from the master MS, with one sub-MS per
# scan in SUBMSS/, averaging in frequency (and optionally time). A JSON map
# of scan number -> sub-MS path is written next to the MMS for the per-scan
# jobs to use.


import glob
import numpy


execfile('oxkat/config.py',globals())
execfile('oxkat/casa_read_project_info.py',globals())
execfile('oxkat/mms_helpers.py',globals())


if master_scan_list is None:
	print('No scan map in project_info.json, please re-run setups/0_GET_INFO.py')
	sys.exit(1)


myoutputchans = int(PRE_NCHANS)
mytimebin = PRE_TIMEBIN


# Work out the selected scans with the same logic as the 1GC setup, so the
# jobs it generated match what is in the MMS

selected = select_scans(master_scan_list,
	master_field_list,
	field_name_map(project_info),
	PRE_FIELDS,
	PRE_SCANS)
myscans = [scan for (scan,field) in selected]

if len(myscans) == 0:
	print('No scans selected from '+master_ms+', check PRE_FIELDS and PRE_SCANS')
	sys.exit(1)

print('Creating '+myms+' with '+str(len(myscans))+' sub-MS, one per scan')


tb.open(master_ms+'/SPECTRAL_WINDOW')
nchan = tb.getcol('NUM_CHAN')[0]
tb.done()


mychanbin = int(nchan/myoutputchans)
if mychanbin <= 1:
	mychanave = False
else:
	mychanave = True

if mytimebin == '':
	mytimeave = False
else:
	mytimeave = True


mstransform(vis = master_ms,
	outputvis = myms,
	field = PRE_FIELDS,
	scan = ','.join(myscans),
	createmms = True,
	separationaxis = 'scan',
	numsubms = len(myscans),
	datacolumn = 'data',
	chanaverage = mychanave,
	chanbin = mychanbin,
	timeaverage = mytimeave,
	timebin = mytimebin,
	realmodelcol = True,
	usewtspectrum = True)


# Map each scan to the sub-MS that holds it

subms_map = {}
for subms in sorted(glob.glob(myms+'/SUBMSS/*.ms')):
	tb.open(subms)
	for scan in numpy.unique(tb.getcol('SCAN_NUMBER')):
		subms_map[str(scan)] = subms
	tb.done()

missing = [scan for scan in myscans if scan not in subms_map]
if missing:
	print('WARNING: scan(s) '+','.join(missing)+' were selected but are not in any sub-MS')

write_subms_map(myms,subms_map)
print('Wrote sub-MS map to '+subms_map_file(myms))


if SAVE_FLAGS:
	flagmanager(vis = myms, mode = 'save', versionname = 'observatory')

clearcal(vis = myms, addmodel = True)


clearstat()
clearstat()
