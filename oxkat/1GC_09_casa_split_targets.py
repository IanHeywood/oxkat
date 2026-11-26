# ian.heywood@physics.ox.ac.uk

# Split the calibrated data for each target into its own multi-MS (MMS), with
# one sub-MS per scan in SUBMSS/, so that later stages can process the scans
# in parallel. The reference-calibrated data go in the DATA column, and
# MODEL_DATA and CORRECTED_DATA are created in every sub-MS. A scan -> sub-MS
# map is written next to each target MMS.


import numpy


execfile('oxkat/casa_read_project_info.py',globals())
execfile('oxkat/config.py',globals())
execfile('oxkat/mms_helpers.py',globals())


if master_scan_list is None:
    print('No scan map in project_info.json, please re-run setups/0_GET_INFO.py')
    sys.exit(1)

if PRE_FIELDS != '':
    target_names = user_targets


def scans_in(subms):
    tb.open(subms)
    scans = numpy.unique(tb.getcol('SCAN_NUMBER'))
    tb.done()
    return scans


name_to_id = field_name_map(project_info)
failed = []

for target in target_names:

    opms = ''

    for mm in target_ms:
        if target.replace(' ','_') in mm:
            opms = mm

    if opms == '':
        print('Target/MS mismatch in project info for '+target+', please check.')
        failed.append(target)
        continue

    scans = field_scans(project_info,name_to_id[target],PRE_FIELDS,PRE_SCANS)
    if len(scans) == 0:
        print('No scans selected for '+target+', skipping')
        continue

    print('Splitting '+target+' into '+opms+' with '+str(len(scans))+' sub-MS, one per scan')

    mstransform(vis=myms,
        outputvis=opms,
        field=target,
        createmms=True,
        separationaxis='scan',
        numsubms=len(scans),
        usewtspectrum=True,
        datacolumn='corrected')

    # Create MODEL_DATA and CORRECTED_DATA in every sub-MS now, so that no
    # later step has to add them through the MMS
    clearcal(vis=opms,addmodel=True)

    write_subms_map(opms,build_subms_map(opms,scans_in,expected=scans))
    print('Wrote sub-MS map to '+subms_map_file(opms))

    if SAVE_FLAGS:
        flagmanager(vis=opms,
            mode='save',
            versionname='post-1GC')


if failed:
    sys.exit(1)
