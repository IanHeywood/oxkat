#!/usr/bin/env python
# ian.heywood@physics.ox.ac.uk


import glob
import json
import os.path as o
import sys
sys.path.append(o.abspath(o.join(o.dirname(sys.modules[__name__].__file__), "..")))


from oxkat import generate_jobs as gen
from oxkat import config as cfg


def main():

    USE_SINGULARITY = cfg.USE_SINGULARITY
    
    gen.preamble()
    print(gen.col()+'2GC (direction independent selfcal) setup')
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
    if CONTAINER_PATH is not None:
        CONTAINER_RUNNER='singularity exec '
    else:
        CONTAINER_RUNNER=''


    ASTROPY_CONTAINER = gen.get_container(CONTAINER_PATH,cfg.ASTROPY_PATTERN,USE_SINGULARITY)
    QUARTICAL_CONTAINER = gen.get_container(CONTAINER_PATH,cfg.QUARTICAL_PATTERN,USE_SINGULARITY)
    OWLCAT_CONTAINER = gen.get_container(CONTAINER_PATH,cfg.OWLCAT_PATTERN,USE_SINGULARITY)
    WSCLEAN_CONTAINER = gen.get_container(CONTAINER_PATH,cfg.WSCLEAN_PATTERN,USE_SINGULARITY)


    # Get target information from project json file

    with open('project_info.json') as f:
        project_info = json.load(f)

    band = project_info['band']
    target_ids = project_info['target_ids'] 
    target_names = project_info['target_names']
    target_ms = project_info['target_ms']


    # ------------------------------------------------------------------------------
    #
    # 2GC recipe definition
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

        else:

            steps = []        
            filename_targetname = gen.scrub_target_name(targetname)


            code = gen.get_target_code(targetname)
            if code in codes:
                code += '_'+str(ii)
                ii += 1
            codes.append(code)
        

            # Use an existing FITS mask for this target if there is one,
            # otherwise make one from a blind image at the start of the chain
            blind_img_prefix = IMAGES+'/img_'+myms+'_datablind'
            mask0 = sorted(glob.glob(IMAGES+'/*'+filename_targetname+'*.mask0.fits'))
            if len(mask0) > 0:
                mask = mask0[0]
                make_mask0 = False
            else:
                mask = blind_img_prefix+'-MFS-image.mask0.fits'
                make_mask0 = True
            automask = False

            k_gaindir = GAINTABLES+'/delaycal_'+filename_targetname+'_'+stamp+'.qc'
            k_logdir = cfg.LOGS+'/delaycal_'+filename_targetname+'_'+stamp+'.qc'
          
            gen.print_spacer()
            print(gen.col('Target')+targetname)
            print(gen.col('Measurement Set')+myms)
            print(gen.col('Code')+code)
            if make_mask0:
                print(gen.col('FITS mask')+'to be made from blind image')
            else:
                print(gen.col('FITS mask')+mask)


            # Image prefixes
            data_img_prefix = IMAGES+'/img_'+myms+'_datamask'
            corr_img_prefix = IMAGES+'/img_'+myms+'_pcalmask'

            # Target-specific kill file
            kill_file = SCRIPTS+'/kill_2GC_jobs_'+filename_targetname+'.sh'


            if make_mask0:


                step = {}
                step['comment'] = 'Blind wsclean on DATA column of '+myms
                step['dependency'] = None
                step['id'] = 'WSDBL'+code
                step['slurm_config'] = cfg.SLURM_WSCLEAN
                step['pbs_config'] = cfg.PBS_WSCLEAN
                absmem = gen.absmem_helper(step,INFRASTRUCTURE,cfg.WSC_ABSMEM)
                syscall = CONTAINER_RUNNER+WSCLEAN_CONTAINER+' ' if USE_SINGULARITY else ''
                syscall += gen.generate_syscall_wsclean(mslist = [myms],
                            imgname = blind_img_prefix,
                            datacol = 'DATA',
                            nomodel = True,
                            automask = False,
                            autothreshold = False,
                            localrms = False,
                            mask = False,
                            absmem = absmem)
                step['syscall'] = syscall
                steps.append(step)


                step = {}
                step['comment'] = 'Make initial cleaning mask for '+targetname
                step['dependency'] = 'WSDBL'+code
                step['id'] = 'MASK0'+code
                syscall = CONTAINER_RUNNER+ASTROPY_CONTAINER+' ' if USE_SINGULARITY else ''
                syscall += gen.generate_syscall_makemask(restoredimage = blind_img_prefix+'-MFS-image.fits',
                            outfile = mask,
                            zoompix = '')[0]
                step['syscall'] = syscall
                steps.append(step)


                step = {}
                step['comment'] = 'Apply primary beam correction to '+targetname+' blind image'
                step['dependency'] = 'WSDBL'+code
                step['id'] = 'PBCO0'+code
                syscall = CONTAINER_RUNNER+ASTROPY_CONTAINER+' ' if USE_SINGULARITY else ''
                syscall += 'python3 '+TOOLS+'/pbcor_katbeam.py --band '+band[0]+' '+blind_img_prefix+'-MFS-image.fits'
                step['syscall'] = syscall
                steps.append(step)


            step = {}
            step['comment'] = 'Run wsclean, masked deconvolution of the DATA column of '+myms
            step['dependency'] = 'MASK0'+code if make_mask0 else None
            step['id'] = 'WSDMA'+code
            step['slurm_config'] = cfg.SLURM_WSCLEAN
            step['pbs_config'] = cfg.PBS_WSCLEAN
            absmem = gen.absmem_helper(step,INFRASTRUCTURE,cfg.WSC_ABSMEM)
            syscall = CONTAINER_RUNNER+WSCLEAN_CONTAINER+' ' if USE_SINGULARITY else ''
            syscall += gen.generate_syscall_wsclean(mslist = [myms],
                        imgname = data_img_prefix,
                        datacol = 'DATA',
                        mask = mask,
                        automask = automask,
                        absmem = absmem)
            step['syscall'] = syscall
            steps.append(step)


            step = {}
            step['comment'] = 'Apply primary beam correction to '+targetname+' 1GC image'
            step['dependency'] = 'WSDMA'+code
            step['id'] = 'PBCO1'+code
            syscall = CONTAINER_RUNNER+ASTROPY_CONTAINER+' ' if USE_SINGULARITY else ''
            syscall += 'python3 '+TOOLS+'/pbcor_katbeam.py --band '+band[0]+' '+data_img_prefix+'-MFS-image.fits'
            step['syscall'] = syscall
            steps.append(step)


            step = {}
            step['comment'] = 'Run QuartiCal, delay and offset self-calibration'
            step['dependency'] = 'WSDMA'+code
            step['id'] = 'CL2GC'+code
            step['slurm_config'] = cfg.SLURM_WSCLEAN
            step['pbs_config'] = cfg.PBS_WSCLEAN
            syscall = CONTAINER_RUNNER+QUARTICAL_CONTAINER+' ' if USE_SINGULARITY else ''
            syscall += gen.generate_syscall_quartical(config = cfg.CAL_2GC_DELAYCAL_CONFIG,
                    myms = myms,
                    gain_dir = k_gaindir,
                    log_dir = k_logdir,
                    threads = gen.job_cpus(step,INFRASTRUCTURE))
            step['syscall'] = syscall
            steps.append(step)


            step = {}
            step['comment'] = 'Plot the 2GC delay solutions'
            step['dependency'] = 'CL2GC'+code
            step['id'] = 'PLK2G'+code
            syscall = CONTAINER_RUNNER+QUARTICAL_CONTAINER+' ' if USE_SINGULARITY else ''
            syscall += 'python3 '+OXKAT+'/PLOT_quartical_gains.py '+k_gaindir
            step['syscall'] = syscall
            steps.append(step)


            step = {}
            step['comment'] = 'Run wsclean, masked deconvolution of the CORRECTED_DATA column of '+myms
            step['dependency'] = 'CL2GC'+code
            step['id'] = 'WSCMA'+code
            step['slurm_config'] = cfg.SLURM_WSCLEAN
            step['pbs_config'] = cfg.PBS_WSCLEAN
            absmem = gen.absmem_helper(step,INFRASTRUCTURE,cfg.WSC_ABSMEM)
            syscall = CONTAINER_RUNNER+WSCLEAN_CONTAINER+' ' if USE_SINGULARITY else ''
            syscall += gen.generate_syscall_wsclean(mslist=[myms],
                        imgname = corr_img_prefix,
                        datacol = 'CORRECTED_DATA',
                        mask = mask,
                        automask = automask,
                        absmem = absmem)
            step['syscall'] = syscall
            steps.append(step)


            step = {}
            step['comment'] = 'Refine the cleaning mask for '+targetname+', crop for use with DDFacet'
            step['dependency'] = 'WSCMA'+code
            step['id'] = 'MASK1'+code
            syscall = CONTAINER_RUNNER+OWLCAT_CONTAINER+' ' if USE_SINGULARITY else ''
            syscall += gen.generate_syscall_makemask(restoredimage = corr_img_prefix+'-MFS-image.fits',
                                    outfile = corr_img_prefix+'-MFS-image.mask1.fits',
                                    thresh = 5.5,
                                    zoompix = cfg.DDF_NPIX)[0]
            step['syscall'] = syscall
            steps.append(step)


            step = {}
            step['comment'] = 'Apply primary beam correction to '+targetname+' 2GC image'
            step['dependency'] = 'WSCMA'+code
            step['id'] = 'PBCO2'+code
            syscall = CONTAINER_RUNNER+ASTROPY_CONTAINER+' ' if USE_SINGULARITY else ''
            syscall += 'python3 '+TOOLS+'/pbcor_katbeam.py --band '+band[0]+' '+corr_img_prefix+'-MFS-image.fits'
            step['syscall'] = syscall
            steps.append(step)


            target_steps.append((steps,kill_file,targetname))




    # ------------------------------------------------------------------------------
    #
    # Write the run file and kill file based on the recipe
    #
    # ------------------------------------------------------------------------------


    submit_file = 'submit_2GC_jobs.sh'

    blocks = [{'steps':steps,'kill_file':kill_file,'label':targetname}
                for (steps,kill_file,targetname) in target_steps]
    gen.write_submit_file(blocks,submit_file,INFRASTRUCTURE)

    gen.print_spacer()
    print(gen.col('Run file')+submit_file)
    gen.print_spacer()

    # ------------------------------------------------------------------------------



if __name__ == "__main__":


    main()
