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
    print(gen.col()+'3GC (peeling) setup')
    gen.print_spacer()


    # ------------------------------------------------------------------------------
    #
    # Setup paths, required containers, infrastructure
    #
    # ------------------------------------------------------------------------------


    OXKAT = cfg.OXKAT
    DATA = cfg.DATA
    GAINTABLES = cfg.GAINTABLES
    IMAGES = cfg.IMAGES
    SCRIPTS = cfg.SCRIPTS
    TOOLS = cfg.TOOLS

    gen.setup_dir(GAINTABLES)
    gen.setup_dir(IMAGES)
    gen.setup_dir(cfg.LOGS)
    gen.setup_dir(cfg.SCRIPTS)


    INFRASTRUCTURE, CONTAINER_PATH = gen.set_infrastructure(sys.argv)
    CONTAINER_RUNNER = gen.container_runner(CONTAINER_PATH)


    ASTROPY_CONTAINER = gen.get_container(CONTAINER_PATH,cfg.ASTROPY_PATTERN,USE_SINGULARITY)
    QUARTICAL_CONTAINER = gen.get_container(CONTAINER_PATH,cfg.QUARTICAL_PATTERN,USE_SINGULARITY)
    WSCLEAN_CONTAINER = gen.get_container(CONTAINER_PATH,cfg.WSCLEAN_PATTERN,USE_SINGULARITY)


    # Get target information from project info json file

    with open('project_info.json') as f:
        project_info = json.load(f)

    target_ids = project_info['target_ids'] 
    target_names = project_info['target_names']
    target_ms = project_info['target_ms']


    # ------------------------------------------------------------------------------
    #
    # 3GC peeling recipe definition
    #
    # ------------------------------------------------------------------------------


    target_steps = []
    codes = []
    ii = 1
    stamp = gen.timenow()

    # Loop over targets

    for tt in range(0,len(target_ids)):

        targetname = target_names[tt]
        myms = target_ms[tt]

        if not o.isdir(myms):
            gen.print_spacer()
            print(gen.col('Target')+targetname)
            print(gen.col('MS')+'not found, skipping')
            continue

        # One region file per direction to peel, from the config or found
        # in this folder
        if cfg.CAL_3GC_PEEL_REGION != '':
            regions = [r.strip() for r in cfg.CAL_3GC_PEEL_REGION.split(',') if r.strip() != '']
        else:
            regions = sorted(glob.glob('*'+targetname+'*peel*.reg'))
        missing = [r for r in regions if not o.isfile(r)]

        if len(regions) == 0 or missing:
            gen.print_spacer()
            print(gen.col('Target')+targetname)
            print(gen.col('Measurement Set')+myms)
            if missing:
                print(gen.col()+'Region file(s) not found: '+', '.join(missing))
            print(gen.col()+'Please provide a DS9 region file for each source you wish to peel.')
            print(gen.col()+'These can be specified in the config or by placing files of the form:')
            print(gen.col()+'       *'+targetname+'*peel*.reg')
            print(gen.col()+'in this folder (one per source). Skipping.')
            continue

        # Per-scan stages need the target MMS and its scan map from 1GC
        map_file = mms.subms_map_file(myms)
        if not o.isfile(map_file):
            gen.print_spacer()
            print(gen.col('Target')+targetname)
            print(gen.col()+'No scan map ('+map_file+') found, this target')
            print(gen.col()+'is not a per-scan MMS. Please re-run 1GC. Skipping.')
            continue

        scans = mms.field_scans(project_info,target_ids[tt],cfg.PRE_FIELDS,cfg.PRE_SCANS)
        if len(scans) == 0:
            gen.print_spacer()
            print(gen.col('Target')+targetname)
            print(gen.col()+'No scans selected, skipping')
            continue

        steps = []
        filename_targetname = gen.scrub_target_name(targetname)

        code = gen.get_target_code(targetname)
        if code in codes:
            code += '_'+str(ii)
            ii += 1
        codes.append(code)

        # Look for the FITS mask for this target
        mask1 = sorted(glob.glob(IMAGES+'/*'+filename_targetname+'*.mask1.fits'))
        if len(mask1) > 0:
            mask = mask1[0]
        else:
            mask = 'auto'

        ndir = len(regions)
        dir_cols = ['DIR'+str(k+1)+'_DATA' for k in range(0,ndir)]

        # Image prefixes: the full model, one per peeled source, and the main
        # sky with all the peel regions blanked
        prepeel_img_prefix = IMAGES+'/img_'+myms+'_prepeel'
        dir_img_prefixes = [prepeel_img_prefix+'-'+r.split('/')[-1].split('.')[0] for r in regions]
        mainsky_img_prefix = prepeel_img_prefix+'-mainsky'

        # Per-scan QuartiCal output locations ({scan} is filled in per task)
        peel_name = 'peeling_'+filename_targetname+'_'+stamp
        peel_gaindir = GAINTABLES+'/'+peel_name+'_scan{scan}.qc'
        peel_logdir = cfg.LOGS+'/'+peel_name+'_scan{scan}.qc'

        gen.print_spacer()
        print(gen.col('Target')+targetname)
        print(gen.col('Measurement Set')+myms)
        print(gen.col('Code')+code)
        print(gen.col('Mask')+mask)
        print(gen.col('Peeling regions')+', '.join(regions))
        print(gen.col('Model columns')+', '.join(dir_cols))
        print(gen.col('Scans')+str(len(scans)))
        if ndir > 2:
            print(gen.col('Warning')+str(ndir)+' directions: each needs a model column the size of DATA')

        # Target-specific kill file
        kill_file = SCRIPTS+'/kill_3GC_peel_jobs_'+filename_targetname+'.sh'

        wsclean_runner = CONTAINER_RUNNER+WSCLEAN_CONTAINER+' ' if USE_SINGULARITY else ''
        astropy_runner = CONTAINER_RUNNER+ASTROPY_CONTAINER+' ' if USE_SINGULARITY else ''
        quartical_runner = CONTAINER_RUNNER+QUARTICAL_CONTAINER+' ' if USE_SINGULARITY else ''


        step = {}
        step['comment'] = 'Run masked wsclean, high freq/angular resolution, on CORRECTED_DATA column of '+myms
        step['dependency'] = None
        step['id'] = 'WSDMA'+code
        step['slurm_config'] = cfg.SLURM_EXTRALONG
        absmem = gen.absmem_helper(step,INFRASTRUCTURE,cfg.WSC_ABSMEM)
        step['syscall'] = wsclean_runner+gen.generate_syscall_wsclean(mslist = [myms],
                    imgname = prepeel_img_prefix,
                    datacol = 'CORRECTED_DATA',
                    briggs = cfg.CAL_3GC_PEEL_BRIGGS,
                    chanout = cfg.CAL_3GC_PEEL_NCHAN,
                    automask = False,
                    autothreshold = False,
                    localrms = False,
                    nomodel = True,
                    mask = mask,
                    absmem = absmem)
        steps.append(step)


        step = {}
        step['comment'] = 'Fix any NaN values in blanked wsclean sub-band models'
        step['dependency'] = 'WSDMA'+code
        step['id'] = 'FXNAN'+code
        step['syscall'] = astropy_runner+'python3 '+TOOLS+'/fix_nan_models.py '+prepeel_img_prefix+'-0'
        steps.append(step)


        step = {}
        step['comment'] = 'Split the model into one set of images per peeled source, plus the main sky with the peel regions blanked'
        step['dependency'] = 'FXNAN'+code
        step['id'] = 'IMSPL'+code
        syscall = astropy_runner+'python3 '+OXKAT+'/3GC_split_model_images.py '
        syscall += '--region '+','.join(regions)+' '
        syscall += '--prefix '+prepeel_img_prefix+' '
        syscall += '--subtract --subtract-suffix mainsky'
        step['syscall'] = syscall
        steps.append(step)


        step = {}
        step['comment'] = 'Add '+','.join(dir_cols)+' to '+myms+' (top level, checked in every sub-MS)'
        step['dependency'] = 'IMSPL'+code
        step['id'] = 'ADDIR'+code
        step['syscall'] = quartical_runner+'python3 '+TOOLS+'/add_MS_column.py --colname '+','.join(dir_cols)+' '+myms
        steps.append(step)


        # Per scan: copy CORRECTED_DATA to DATA, predict the main sky into
        # MODEL_DATA and each peeled source into its DIR<n>_DATA column
        step = {}
        step['comment'] = 'Per scan: copy CORRECTED_DATA to DATA, predict main sky into MODEL_DATA and sources into '+','.join(dir_cols)
        step['dependency'] = 'ADDIR'+code
        step['id'] = 'PRPEL'+code
        step['slurm_config'] = cfg.SLURM_PERSCAN
        absmem = gen.absmem_helper(step,INFRASTRUCTURE,cfg.WSC_ABSMEM)
        command = quartical_runner+'python3 '+TOOLS+'/copy_MS_column.py --fromcol CORRECTED_DATA --tocol DATA ${SUBMS} && '
        command += wsclean_runner+gen.generate_syscall_predict(msname = '${SUBMS}',
                    imgbase = mainsky_img_prefix,
                    chanout = cfg.CAL_3GC_PEEL_NCHAN,
                    absmem = absmem,
                    modelcolumn = 'MODEL_DATA')
        for k in range(0,ndir):
            command += ' && '+wsclean_runner+gen.generate_syscall_predict(msname = '${SUBMS}',
                    imgbase = dir_img_prefixes[k],
                    chanout = cfg.CAL_3GC_PEEL_NCHAN,
                    absmem = absmem,
                    modelcolumn = dir_cols[k])
        step['tasks'] = gen.per_scan_tasks(myms,scans,quartical_runner,command)
        steps.append(step)


        step = {}
        step['comment'] = 'Per scan: QuartiCal, solve for G (main sky) and dE ('+str(ndir)+' source(s)), subtract the source(s)'
        step['dependency'] = 'PRPEL'+code
        step['id'] = 'CL3GC'+code
        step['slurm_config'] = cfg.SLURM_PERSCAN
        command = quartical_runner+gen.generate_syscall_quartical(config = cfg.CAL_3GC_PEEL_CONFIG,
                    myms = '${SUBMS}',
                    gain_dir = peel_gaindir,
                    log_dir = peel_logdir,
                    overrides = {'input_model.recipe':':'.join(['MODEL_DATA']+dir_cols),
                                 'output.subtract_directions':'['+','.join(str(k+1) for k in range(0,ndir))+']'})
        step['tasks'] = gen.per_scan_tasks(myms,scans,quartical_runner,command)
        steps.append(step)


        if cfg.CAL_3GC_PEEL_REMOVE_DIRCOLS:
            step = {}
            step['comment'] = 'Remove '+','.join(dir_cols)+' from '+myms+' to free the disk space'
            step['dependency'] = 'CL3GC'+code
            step['id'] = 'RMDIR'+code
            step['syscall'] = quartical_runner+'python3 '+TOOLS+'/remove_MS_column.py --colname '+','.join(dir_cols)+' '+myms
            steps.append(step)


        step = {}
        step['comment'] = 'Plot the peeling solutions from all scans'
        step['dependency'] = 'CL3GC'+code
        step['id'] = 'PLPEL'+code
        step['syscall'] = quartical_runner+'python3 '+OXKAT+'/PLOT_quartical_gains.py '+GAINTABLES+'/'+peel_name+'_scan*.qc'
        steps.append(step)


        target_steps.append((steps,kill_file,targetname))


    # ------------------------------------------------------------------------------
    #
    # Write the run file and kill file based on the recipe
    #
    # ------------------------------------------------------------------------------


    submit_file = 'submit_3GC_peel_jobs.sh'

    blocks = [{'steps':steps,'kill_file':kill_file,'label':targetname}
                for (steps,kill_file,targetname) in target_steps]
    gen.write_submit_file(blocks,submit_file,INFRASTRUCTURE)

    gen.print_spacer()
    print(gen.col('Run file')+submit_file)
    gen.print_spacer()

    # ------------------------------------------------------------------------------



if __name__ == "__main__":


    main()
