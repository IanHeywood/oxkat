#!/usr/bin/env python
# ian.heywood@physics.ox.ac.uk


import glob
import json
import os.path as o
import sys
sys.path.append(o.abspath(o.join(o.dirname(sys.modules[__name__].__file__), "..")))


from oxkat import generate_jobs as gen
from oxkat import config as cfg
from oxkat import mms_helpers as mms


def main():

    USE_SINGULARITY = cfg.USE_SINGULARITY

    gen.preamble()
    print(gen.col()+'1GC (referenced calibration) setup')
    gen.print_spacer()

    if cfg.PRE_FIELDS != '':
        print(gen.col('Field selection')+cfg.PRE_FIELDS)
    if cfg.PRE_SCANS != '':
        print(gen.col('Scan selection')+cfg.PRE_SCANS)
    gen.print_spacer()

    # ------------------------------------------------------------------------------
    #
    # Setup paths, required containers, infrastructure
    #
    # ------------------------------------------------------------------------------


    gen.setup_dir(cfg.LOGS)
    gen.setup_dir(cfg.SCRIPTS)
    gen.setup_dir(cfg.GAINTABLES)


    INFRASTRUCTURE, CONTAINER_PATH = gen.set_infrastructure(sys.argv)
    if CONTAINER_PATH is not None:
        CONTAINER_RUNNER='singularity exec '
    else:
        CONTAINER_RUNNER=''


    CASA_CONTAINER = gen.get_container(CONTAINER_PATH,cfg.CASA_PATTERN,USE_SINGULARITY)
    OWLCAT_CONTAINER = gen.get_container(CONTAINER_PATH,cfg.OWLCAT_PATTERN,USE_SINGULARITY)
    RAGAVI_CONTAINER = gen.get_container(CONTAINER_PATH,cfg.RAGAVI_PATTERN,USE_SINGULARITY)
    SHADEMS_CONTAINER = gen.get_container(CONTAINER_PATH,cfg.SHADEMS_PATTERN,USE_SINGULARITY)
    TRICOLOUR_CONTAINER = gen.get_container(CONTAINER_PATH,cfg.TRICOLOUR_PATTERN,USE_SINGULARITY)


    # ------------------------------------------------------------------------------
    #
    # 1GC recipe definition
    #
    # ------------------------------------------------------------------------------


    with open('project_info.json') as f:
        project_info = json.load(f)

    if 'master_scan_list' not in project_info:
        print(gen.col()+'No scan map in project_info.json, please re-run setups/0_GET_INFO.py')
        gen.print_spacer()
        sys.exit(1)

    myms = project_info['master_ms']
    working_ms = project_info['working_ms']
    code = gen.get_code(myms)


    # Work out which scans of the working MMS are target scans. This uses the
    # same selection logic as PRE_casa_average_ms.py, and the per-scan jobs
    # look up their sub-MS by scan number at run time.

    try:
        selected = mms.select_scans(project_info['master_scan_list'],
                        project_info['master_field_list'],
                        mms.field_name_map(project_info),
                        cfg.PRE_FIELDS,
                        cfg.PRE_SCANS)
    except ValueError as err:
        print(gen.col('Scan selection')+str(err))
        gen.print_spacer()
        sys.exit(1)

    target_ids = [str(x) for x in project_info['target_ids']]
    target_scans = [scan for (scan,field) in selected if field in target_ids]
    tricolour_chunks = mms.chunk(target_scans,cfg.PRE_TRICOLOUR_JOBS)

    print(gen.col('Working MMS')+working_ms)
    print(gen.col('Scans selected')+str(len(selected)))
    print(gen.col('Target scans')+str(len(target_scans)))
    print(gen.col('Tricolour jobs')+str(len(tricolour_chunks)))
    gen.print_spacer()


    steps = []


    step = {}
    step['comment'] = 'Create working MMS (one sub-MS per scan) from master MS'
    step['dependency'] = None
    step['id'] = 'SPPRE'+code
    syscall = CONTAINER_RUNNER+CASA_CONTAINER+' ' if USE_SINGULARITY else ''
    syscall += gen.generate_syscall_casa(casascript=cfg.OXKAT+'/PRE_casa_average_ms.py')
    step['syscall'] = syscall
    steps.append(step)


    step = {}
    step['comment'] = 'Apply basic flagging steps to all fields'
    step['dependency'] = 'SPPRE'+code
    step['id'] = 'FGBAS'+code
    syscall = CONTAINER_RUNNER+CASA_CONTAINER+' ' if USE_SINGULARITY else ''
    syscall += gen.generate_syscall_casa(casascript=cfg.OXKAT+'/1GC_02_casa_basic_flags.py')
    step['syscall'] = syscall
    steps.append(step)


    step = {}
    step['comment'] = 'Run auto-flaggers on calibrators'
    step['dependency'] = 'FGBAS'+code
    step['id'] = 'FGCAL'+code
    syscall = CONTAINER_RUNNER+CASA_CONTAINER+' ' if USE_SINGULARITY else ''
    syscall += gen.generate_syscall_casa(casascript=cfg.OXKAT+'/1GC_05_casa_autoflag_cals_DATA.py')
    step['syscall'] = syscall
    steps.append(step)


    step = {}
    step['comment'] = 'Generate reference calibration solutions and apply to target(s)'
    step['dependency'] = 'FGCAL'+code
    step['id'] = 'CL1GC'+code
    syscall = CONTAINER_RUNNER+CASA_CONTAINER+' ' if USE_SINGULARITY else ''
    syscall += gen.generate_syscall_casa(casascript=cfg.OXKAT+'/1GC_casa_refcal.py')
    step['syscall'] = syscall
    steps.append(step)


    step = {}
    step['comment'] = 'Plot the gain solutions'
    step['dependency'] = 'CL1GC'+code
    step['id'] = 'PLTAB'+code
    syscall = CONTAINER_RUNNER+RAGAVI_CONTAINER+' ' if USE_SINGULARITY else ''
    syscall += 'python3 '+cfg.OXKAT+'/PLOT_gaintables.py cal_1GC_*'
    step['syscall'] = syscall
    steps.append(step)


    # Tricolour on the calibrated target scans, in parallel over sub-MSs

    tricolour_ids = []
    for i in range(0,len(tricolour_chunks)):
        scans = ','.join(tricolour_chunks[i])
        step_id = 'TRI'+str(i).zfill(3)+code
        find_call = CONTAINER_RUNNER+TRICOLOUR_CONTAINER+' ' if USE_SINGULARITY else ''
        find_call += 'python3 '+cfg.OXKAT+'/find_subms.py '+working_ms+' '+scans
        tric_call = CONTAINER_RUNNER+TRICOLOUR_CONTAINER+' ' if USE_SINGULARITY else ''
        tric_call += gen.generate_syscall_tricolour(myms = '${SUBMS}',
                        config = cfg.DATA+'/tricolour/target_flagging_1_narrow.yaml',
                        datacol = 'CORRECTED_DATA',
                        strategy = 'polarisation')
        step = {}
        step['comment'] = 'Run Tricolour on target scan(s) '+scans
        step['dependency'] = 'CL1GC'+code
        step['id'] = step_id
        step['slurm_config'] = cfg.SLURM_TRICOLOUR
        step['pbs_config'] = cfg.PBS_TRICOLOUR
        step['syscall'] = ('SUBMSS=$('+find_call+') || exit 1; '
                           'for SUBMS in ${SUBMSS}; do '+tric_call+' || exit 1; done')
        steps.append(step)
        tricolour_ids.append(step_id)


    step = {}
    step['comment'] = 'Split the corrected target data'
    step['dependency'] = tricolour_ids if tricolour_ids else 'CL1GC'+code
    step['id'] = 'SPTRG'+code
    syscall = CONTAINER_RUNNER+CASA_CONTAINER+' ' if USE_SINGULARITY else ''
    syscall += gen.generate_syscall_casa(casascript=cfg.OXKAT+'/1GC_09_casa_split_targets.py')
    step['syscall'] = syscall
    steps.append(step)


    step = {}
    step['comment'] = 'Plot the corrected calibrator visibilities'
    step['dependency'] = 'SPTRG'+code
    step['id'] = 'PLVIS'+code
    syscall = CONTAINER_RUNNER+SHADEMS_CONTAINER+' ' if USE_SINGULARITY else ''
    syscall += 'python3 '+cfg.OXKAT+'/1GC_10_plot_visibilities.py'
    step['syscall'] = syscall
    steps.append(step)


    # ------------------------------------------------------------------------------
    #
    # Write the run file and kill file based on the recipe
    #
    # ------------------------------------------------------------------------------


    submit_file = 'submit_1GC_jobs.sh'
    kill_file = cfg.SCRIPTS+'/kill_1GC_jobs.sh'

    gen.write_submit_file([{'steps':steps,'kill_file':kill_file}],submit_file,INFRASTRUCTURE)

    gen.print_spacer()
    print(gen.col('Run file')+submit_file)
    gen.print_spacer()

    # ------------------------------------------------------------------------------



if __name__ == "__main__":


    main()