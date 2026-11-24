#!/usr/bin/env python
# ian.heywood@physics.ox.ac.uk


import glob
import datetime
import time
import os
import os.path as o
import re
import sys
sys.path.append(o.abspath(o.join(o.dirname(sys.modules[__name__].__file__), "..")))
from oxkat import config as cfg


# ------------------------------------------------------------------------

def preamble():
    print('---------------------+----------------------------------------------------------')
    print('                     |')
    print('                     | v0.4')  
    print('    o  x  k  a  t    | Please file an issue for bugs / help:')
    print('                     | https://github.com/IanHeywood/oxkat')
    print('                     |')
    print('---------------------+----------------------------------------------------------')
    print(now()+'Observing band is '+cfg.BAND)
    if cfg.SAVE_FLAGS:
        print(col()+'Intermediate flag tables will be backed up')
    else:
        print(col()+'Intermediate flag tables will not be backed up')


def now():
    # stamp = time.strftime('[%H:%M:%S] ')
    stamp = time.strftime(' %Y-%m-%d %H:%M:%S | ')
    # msg = '\033[92m'+stamp+'\033[0m' # time in green
    msg = stamp
    return msg


def col(txt=''):
    colstr = ' '+txt.ljust(20)+'| '
    return colstr


def print_spacer():
    print('---------------------+----------------------------------------------------------')


def set_infrastructure(args):

    if len(args) == 1:
        print(col()+'Please specify infrastructure (idia / chpc / hippo / node)')
        print_spacer()
        sys.exit()

    if args[1].lower() not in ['idia','chpc','hippo','node']:
        print(col()+'Please specify infrastructure (idia / chpc / hippo / node)')
        print_spacer()
        sys.exit()

    if args[1].lower() == 'idia':
        infrastructure = 'idia'
        CONTAINER_PATH = cfg.IDIA_CONTAINER_PATH
    elif args[1].lower() == 'chpc':
        infrastructure = 'chpc'
        CONTAINER_PATH = cfg.CHPC_CONTAINER_PATH
    elif args[1].lower() == 'node':
        infrastructure = 'node'
        CONTAINER_PATH = cfg.NODE_CONTAINER_PATH
    elif args[1].lower() == 'hippo':
        infrastructure = 'hippo'
        CONTAINER_PATH = None

        
    print(col('Infrastructure')+infrastructure.upper())
    if cfg.USE_SINGULARITY:
        print(col('Singularity')+'Enabled')
        print(col('Searching')+str(CONTAINER_PATH))
    else:
        print(col('Singularity')+'Not enabled')


    return infrastructure,CONTAINER_PATH


container_list = []

def get_container(pathlist,pattern,use_singularity):
    
    # Pass a list, if container isn't in it then append?]
    # Call another function to print it

    # For running without containers
    if pathlist is None: # Retain backwards compatibility with hippo fix
        return ''
    if not use_singularity:
        return ''

    ll = []
    for path in pathlist:
        # Search for a file matching pattern in path
        path = path.rstrip('/')+'/'
        ll.extend(sorted(glob.glob(path+'*'+pattern+'*img')))
        ll.extend(sorted(glob.glob(path+'*'+pattern+'*sif')))

    # Exclude stimela's casa4.7 and casarest containers
    if 'casa' in pattern.lower():
        ll = [ii for ii in ll if 'casa47' not in ii and 'casarest' not in ii]

    if len(ll) == 0:
        print(col(pattern)+'not found!')
        print_spacer()
        sys.exit()
    container = ll[-1]
    opstr = container.split('/')[-1]
    if len(ll) > 1:
        opstr += ' (multiple matches)'
    if opstr not in container_list:
        print(col('Found container')+opstr)
        container_list.append(opstr)
    return container


def setup_dir(DIR):

    # Make scripts folder if it doesn't exist

    if not o.isdir(DIR):
        os.mkdir(DIR)


def timenow():

    # Return a date and time string suitable for being part of a filename

    now = str(datetime.datetime.now()).replace(' ','-').replace(':','-').split('.')[0]
    return now


def get_code(myms):

    # Last three digits of the data set ID

    myms = myms.split('/')[-1]
    code = myms.split('_')[0][-3:]
    code = code.replace('-','_')
    code = code.replace('.','X')
    return code


def get_target_code(targetname):

    # Last three digits of the target name

    code = targetname.replace('-','_').replace('.','p').replace(' ','').replace('+','a')[-3:]
    return code


def scrub_target_name(targetname):
#    scrubbed = targetname.replace('+','p').replace(' ','_')
    scrubbed = targetname.replace(' ','_')
    return scrubbed


def make_executable(infile):

    # https://stackoverflow.com/questions/12791997/how-do-you-do-a-simple-chmod-x-from-within-python

    mode = os.stat(infile).st_mode
    mode |= (mode & 0o444) >> 2
    os.chmod(infile, mode)


def is_odd(xx):
    if (xx % 2) == 0:
        odd = False
    else:
        odd = True
    return odd


def dependency_string(dependency):

    """ Turn a job ID, or a list of job IDs, into a colon-separated list of
    the bash variables that will hold the scheduler's job numbers, e.g.
    ['A','B'] -> ${A}:${B}. Works for both SLURM and PBS afterok syntax.
    """

    if isinstance(dependency,str):
        dependency = dependency.split(':')
    return ':'.join('${'+dep+'}' for dep in dependency)


def job_handler(syscall,
                jobname,
                infrastructure,
                dependency = None,
                slurm_config = cfg.SLURM_DEFAULTS,
                slurm_account = cfg.SLURM_ACCOUNT,
                slurm_reservation = cfg.SLURM_RESERVATION,
                slurm_nodelist = cfg.SLURM_NODELIST,
                slurm_exclude = cfg.SLURM_EXCLUDE,
                pbs_config = cfg.PBS_DEFAULTS,
                bind = cfg.BIND):
                # slurm_time=cfg.SLURM_TIME,
                # slurm_partition=cfg.SLURM_PARTITION,
                # slurm_ntasks=cfg.SLURM_NTASKS,
                # slurm_nodes=cfg.SLURM_NODES,
                # slurm_cpus=cfg.SLURM_CPUS,
                # slurm_mem=cfg.SLURM_MEM,
                # pbs_program=cfg.PBS_PROGRAM,
                # pbs_walltime=cfg.PBS_WALLTIME,
                # pbs_queue=cfg.PBS_QUEUE,
                # pbs_nodes=cfg.PBS_NODES,
                # pbs_ppn=cfg.PBS_PPN,
                # pbs_mem=cfg.PBS_MEM):


    if infrastructure == 'idia' or infrastructure == 'hippo':


        slurm_time = slurm_config['TIME']
        slurm_partition = slurm_config['PARTITION']
        slurm_ntasks = slurm_config['NTASKS']
        slurm_nodes = slurm_config['NODES']
        slurm_cpus = slurm_config['CPUS']
        slurm_mem = slurm_config['MEM']
        
        # HACK: Override idia settings if hippo here
        # (really this should be broken down as slurm vs. non-slurm scheduler
        if infrastructure == 'hippo':
            if int(slurm_cpus) > 20:
                slurm_cpus='20'
            if int(slurm_cpus) < 20:
                slurm_mem = '60000'
            else:
                slurm_mem = '64000'
            slurm_partition = 'debug'

        slurm_runfile = cfg.SCRIPTS+'/slurm_'+jobname+'.sh'
        slurm_logfile = cfg.LOGS+'/slurm_'+jobname+'.log'

        run_command = jobname+"=`sbatch "
        if dependency:
            run_command += '-d afterok:'+dependency_string(dependency)+' '
        run_command += slurm_runfile+" | awk '{print $4}'`"

        if cfg.SLURM_NODELIST != '':
            slurm_nodelist = '#SBATCH --nodelist='+cfg.SLURM_NODELIST+'\n'
        else:
            slurm_nodelist = ''

        if cfg.SLURM_EXCLUDE != '':
            slurm_exclude = '#SBATCH --exclude='+cfg.SLURM_EXCLUDE+'\n'
        else:
            slurm_exclude = ''

        if cfg.SLURM_ACCOUNT != '':
            slurm_account = '#SBATCH --account='+cfg.SLURM_ACCOUNT+'\n'
        else:
            slurm_account = ''

        if cfg.SLURM_RESERVATION != '':
            slurm_reservation = '#SBATCH --reservation='+cfg.SLURM_RESERVATION+'\n'
        else:
            slurm_reservation = ''

        f = open(slurm_runfile,'w')
        f.writelines(['#!/bin/bash\n',
            '#file: '+slurm_runfile+':\n',
            '#SBATCH --job-name='+jobname+'\n',
            '#SBATCH --time='+slurm_time+'\n',
            '#SBATCH --partition='+slurm_partition+'\n'
            '#SBATCH --ntasks='+slurm_ntasks+'\n',
            '#SBATCH --nodes='+slurm_nodes+'\n',
            '#SBATCH --cpus-per-task='+slurm_cpus+'\n',
            '#SBATCH --mem='+slurm_mem+'\n',
            '#SBATCH --output='+slurm_logfile+'\n',
            slurm_nodelist,
            slurm_exclude,
            slurm_account,
            slurm_reservation,
            'SECONDS=0\n',
            syscall+'\n',
            'echo "****ELAPSED "$SECONDS" '+jobname+'"\n'])
#            'sleep 10\n'])
        f.close()

        make_executable(slurm_runfile)

    elif infrastructure == 'chpc':

        pbs_program = pbs_config['PROGRAM']
        pbs_walltime = pbs_config['WALLTIME']
        pbs_queue = pbs_config['QUEUE']
        pbs_nodes = pbs_config['NODES']
        pbs_ppn = pbs_config['PPN']
        pbs_mem = pbs_config['MEM']

        pbs_runfile = cfg.SCRIPTS+'/pbs_'+jobname+'.sh'
        pbs_logfile = cfg.LOGS+'/pbs_'+jobname+'.log'
        pbs_errfile = cfg.LOGS+'/pbs_'+jobname+'.err'

        run_command = jobname+"=`qsub "
        if dependency:
            run_command += '-W depend=afterok:'+dependency_string(dependency)+' '
        run_command += pbs_runfile+" | awk '{print $1}'`"

        f = open(pbs_runfile,'w')
        f.writelines(['#!/bin/bash\n',
            '#PBS -N '+jobname+'\n',
            '#PBS -P '+pbs_program+'\n'
            '#PBS -l walltime='+pbs_walltime+'\n',
            '#PBS -l nodes='+pbs_nodes+':ppn='+pbs_ppn+',mem='+pbs_mem+'\n',
            '#PBS -q '+pbs_queue+'\n'
            '#PBS -o '+pbs_logfile+'\n'
            '#PBS -e '+pbs_errfile+'\n'
            'SECONDS=0\n'
            'module load chpc/singularity\n'
            'cd '+cfg.CWD+'\n',
            syscall+'\n',
            'echo "****ELAPSED "$SECONDS" "'+jobname+'"\n',
            'sleep 10\n'])
        f.close()

        make_executable(pbs_runfile)

    elif infrastructure == 'node':

        node_logfile = cfg.LOGS+'/oxk_'+jobname+'.log'
        run_command = '( '+syscall+' ) | tee '+node_logfile
        

    run_command += '\n'

    return run_command



def resolve_dependency(steps,dependency):

    """ Map a step's dependency (None, a step index, a step ID, or a list of
    any of these) onto a list of step IDs.
    """

    if dependency is None:
        return None
    if not isinstance(dependency,list):
        dependency = [dependency]
    ids = []
    for dep in dependency:
        if isinstance(dep,int):
            ids.append(steps[dep]['id'])
        else:
            ids.append(dep)
    return ids


def write_submit_file(blocks,submit_file,infrastructure):

    """ Write the submission script for a recipe.

    blocks is a list of dicts, one per independent chain of jobs (e.g. one
    per target), each with keys:
        steps     : list of step dicts (id, comment, syscall, dependency,
                    optional slurm_config / pbs_config)
        kill_file : path of the kill script for this block
        label     : optional heading written into the submit script

    The submit script stops at the first failure (set -eo pipefail). For
    cluster runs this means a failed submission doesn't leave dependent jobs
    queued against an empty job ID; for node runs a failed step stops the
    steps after it. Kill scripts are written incrementally as each job is
    submitted, so they are valid even if submission stops part way.
    """

    f = open(submit_file,'w')
    f.write('#!/usr/bin/env bash\n')
    f.write('set -eo pipefail\n')
    f.write('export SINGULARITY_BINDPATH='+cfg.BINDPATH+'\n')

    if infrastructure in ['idia','hippo']:
        cancel = 'scancel'
    elif infrastructure == 'chpc':
        cancel = 'qdel'
    else:
        cancel = None

    for block in blocks:

        steps = block['steps']
        kill_file = block['kill_file']
        label = block.get('label','')

        if label != '':
            f.write('\n#---------------------------------------\n')
            f.write('# '+label)
            f.write('\n#---------------------------------------\n')

        if cancel:
            f.write('\n: > '+kill_file+'\n')

        for step in steps:

            dependency = resolve_dependency(steps,step['dependency'])

            run_command = job_handler(syscall = step['syscall'],
                            jobname = step['id'],
                            infrastructure = infrastructure,
                            dependency = dependency,
                            slurm_config = step.get('slurm_config',cfg.SLURM_DEFAULTS),
                            pbs_config = step.get('pbs_config',cfg.PBS_DEFAULTS))

            f.write('\n# '+step['comment']+'\n')
            f.write(run_command)
            if cancel:
                f.write('echo "'+cancel+' ${'+step['id']+'}" >> '+kill_file+'\n')

    f.close()

    make_executable(submit_file)


def mem_string_to_gb(mem):

    """ Convert a scheduler memory string (e.g. '64GB', '230gb', '64000',
    '1.5T') to an integer number of GB for wsclean's -abs-mem, with some
    headroom. A value with no unit is taken to be MB, as for SLURM.
    """

    headroom = 0.98 # fraction of memory specified in IDIA/CHPC config to convert to absmem (hippo a special case)
    match = re.match(r'^\s*([0-9]*\.?[0-9]+)\s*([KMGT]?)I?B?\s*$',str(mem).upper())
    if not match:
        raise ValueError('Cannot parse memory specification: '+str(mem))
    value = float(match.group(1))
    factor = {'K':1e-6,'M':1e-3,'':1e-3,'G':1.0,'T':1e3}[match.group(2)]
    absmem = int(value * factor * headroom)
    return absmem


def absmem_helper(step,infrastructure,absmem):
    if infrastructure == 'chpc':
        config_mem = step['pbs_config']['MEM']
    elif infrastructure == 'idia':
        config_mem = step['slurm_config']['MEM']
    elif infrastructure == 'hippo':
        slurm_cpus = step['slurm_config']['CPUS']
        if int(slurm_cpus) > 20:
            slurm_cpus='20'
        if int(slurm_cpus) < 20:
            config_mem = '60gb'
        else:
            config_mem = '64gb'
    if infrastructure != 'node':
        absmem = mem_string_to_gb(config_mem)
    return absmem


def generate_syscall_casa(casascript,casalogfile='',extra_args=''):

    syscall = 'casa -c '+casascript+' '
    if casalogfile != '':
        syscall += '--logfile '+casalogfile+' '
    else:
        syscall += '--log2term '
    syscall += '--nogui '
    if extra_args != '':
      syscall += extra_args
#    syscall += '\n'

    return syscall


def generate_syscall_quartical(config,
                          myms,
                          gain_dir,
                          log_dir,
                          threads = 0,
                          overrides = {}):

    """ Return a goquartical call using a YAML config, with the MS, output
    locations and thread count (and any further section.option=value
    overrides) given on the command line, which take precedence over the
    YAML file.
    """

    syscall = 'goquartical '+config+' '
    syscall += 'input_ms.path='+myms+' '
    syscall += 'output.gain_directory='+gain_dir+' '
    syscall += 'output.log_directory='+log_dir+' '
    syscall += 'dask.threads='+str(threads)+' '
    for key in overrides:
        syscall += key+'="'+str(overrides[key])+'" '

    return syscall


def job_cpus(step,infrastructure):

    """ Number of CPUs a step's job will be allocated, for tools that need
    telling how many threads to use. 0 (= all available) on a node.
    """

    if infrastructure in ['idia','hippo']:
        cpus = int(step.get('slurm_config',cfg.SLURM_DEFAULTS)['CPUS'])
        if infrastructure == 'hippo':
            cpus = min(cpus,20) # matches the hippo override in job_handler
        return cpus
    elif infrastructure == 'chpc':
        return int(step.get('pbs_config',cfg.PBS_DEFAULTS)['PPN'])
    return 0


def generate_syscall_tricolour(myms = '',
                          config = '',
                          datacol = 'DATA',
                          subtractcol = '',
                          fields = 'all',
                          strategy = 'polarisation'):

    syscall = 'tricolour '
    syscall += '--config '+config+' '
    syscall += '--data-column '+datacol+' '
    if subtractcol != '':
        syscall += '--subtract-model-colum '+subtractcol+' '
    if fields != 'all':
        syscall += '--field-names '+fields+' '
    syscall += '--flagging-strategy '+strategy+' '
    syscall += myms

    return syscall


def generate_syscall_wsclean(mslist,
                          imgname,
                          datacol,
                          continueclean = cfg.WSC_CONTINUE,
                          field = cfg.WSC_FIELD,
                          makepsf = cfg.WSC_MAKEPSF,
                          nodirty = cfg.WSC_NODIRTY,
                          startchan = cfg.WSC_STARTCHAN,
                          endchan = cfg.WSC_ENDCHAN,
                          minuvl = cfg.WSC_MINUVL,
                          maxuvl = cfg.WSC_MAXUVL,
                          even = cfg.WSC_EVEN,
                          odd = cfg.WSC_ODD,
                          chanout = cfg.WSC_CHANNELSOUT,
                          interval0 = cfg.WSC_INTERVAL0,
                          interval1 = cfg.WSC_INTERVAL1,
                          intervalsout = cfg.WSC_INTERVALSOUT,
                          imsize = cfg.WSC_IMSIZE,
                          cellsize = cfg.WSC_CELLSIZE,
                          briggs = cfg.WSC_BRIGGS,
                          tapergaussian = cfg.WSC_TAPERGAUSSIAN,
                          niter = cfg.WSC_NITER,
                          gain = cfg.WSC_GAIN,
                          mgain = cfg.WSC_MGAIN,
                          multiscale = cfg.WSC_MULTISCALE,
                          scales = cfg.WSC_SCALES,
                          nonegative = cfg.WSC_NONEGATIVE,
                          sourcelist = cfg.WSC_SOURCELIST,
                          bda = cfg.WSC_BDA,
                          bdafactor = cfg.WSC_BDAFACTOR,
                          nwlayersfactor = cfg.WSC_NWLAYERSFACTOR,
                          joinchannels = cfg.WSC_JOINCHANNELS,
                          padding = cfg.WSC_PADDING,
                          nomodel = cfg.WSC_NOMODEL,
                          mask = cfg.WSC_MASK,
                          threshold = cfg.WSC_THRESHOLD,
                          autothreshold = cfg.WSC_AUTOTHRESHOLD,
                          automask = cfg.WSC_AUTOMASK,
                          localrms = cfg.WSC_LOCALRMS,
                          stopnegative = cfg.WSC_STOPNEGATIVE,
                          fitspectralpol = cfg.WSC_FITSPECTRALPOL,
                          circularbeam = cfg.WSC_CIRCULARBEAM,
                          mem = cfg.WSC_MEM,
                          absmem = cfg.WSC_ABSMEM,
                          usewgridder = cfg.WSC_USEWGRIDDER,
                          wgridderaccuracy = cfg.WSC_WGRIDDERACCURACY,
                          useidg = cfg.WSC_USEIDG,
                          idgmode = cfg.WSC_IDGMODE,
                          paralleldeconvolution = cfg.WSC_PARALLELDECONVOLUTION,
                          parallelreordering = cfg.WSC_PARALLELREORDERING):

    # Generate system call to run wsclean


    if is_odd(imsize):
        print(col('wsclean')+'Do not use odd image sizes')
        sys.exit()

    if continueclean and bda:
        print(col('wsclean')+'Cannot continue deconvolution if BDA is enabled')
        sys.exit()

    if even and odd:
        print(col('wsclean')+'Even and odd timeslots selections are both enabled, defaulting to all.')
        even = False
        odd = False

    # -----------
    syscall = 'wsclean '
    syscall += '-log-time '
    if absmem < 0:
        syscall += '-mem '+str(mem)+' '
    else:
        syscall += '-abs-mem '+str(absmem)+' '
    if continueclean:
        syscall += '-continue '
    if parallelreordering != 0:
        syscall += '-parallel-reordering '+str(parallelreordering)+' '

    # Outputs  
    syscall += '-name '+imgname+' '
    if makepsf:
        syscall += '-make-psf '
    if nodirty:
        syscall += '-no-dirty '
    if sourcelist: # and fitspectralpol != 0:
        syscall += '-save-source-list '

    # Data selection
    syscall += '-data-column '+datacol+' '
    syscall += '-field '+str(field)+' '
    if startchan != -1 and endchan != -1:
        syscall += '-channel-range '+str(startchan)+' '+str(endchan)+' '
    if minuvl != '':
        syscall += '-minuv-l '+str(minuvl)+' '
    if maxuvl != '':
        syscall += '-maxuv-l '+str(maxuvl)+' '
    if even:
        syscall += '-even-timesteps '
    if odd:
        syscall += '-odd-timesteps '
    if interval0 and interval1:
        syscall += '-intervals '+str(interval0)+' '+str(interval1)+' '
    if intervalsout:
        syscall += '-intervalsout '+str(intervalsout)+' '

    # Image dimensions
    syscall += '-size '+str(imsize)+' '+str(imsize)+' '
    syscall += '-scale '+cellsize+' '

    # Gridding
    if usewgridder:
        syscall += '-use-wgridder '
#        syscall += '-wgridder-accuracy '+str(wgridderaccuracy)+' '
    if bda and not useidg:
        syscall += '-baseline-averaging '+str(bdafactor)+' '
        syscall += '-no-update-model-required '
    elif not bda and nomodel:
        syscall += '-no-update-model-required '
    if not usewgridder and not useidg:
        syscall += '-padding '+str(padding)+' '
        syscall += '-nwlayers-factor '+str(nwlayersfactor)+' '
    if useidg:
        syscall += '-use-idg '
        syscall += '-idg-mode '+idgmode+' '

    # Weighting
    syscall += '-weight briggs '+str(briggs)+' '
    if tapergaussian != '':
        syscall += '-taper-gaussian '+str(tapergaussian)+' '

    # Deconvolution
    if paralleldeconvolution != 0:
        syscall += '-parallel-deconvolution '+str(paralleldeconvolution)+' '    
    if multiscale:
        syscall += '-multiscale '
        syscall += '-multiscale-scales '+scales+' '
    syscall += '-niter '+str(niter)+' '
    syscall += '-gain '+str(gain)+' '
    syscall += '-mgain '+str(mgain)+' '
    if chanout:
        syscall += '-channels-out '+str(chanout)+' '
    if fitspectralpol != 0:
        syscall += '-fit-spectral-pol '+str(fitspectralpol)+' '
    if joinchannels:
        syscall += '-join-channels '
    if nonegative:
        syscall += '-no-negative '
    if stopnegative:
        syscall += '-stop-negative '
    if circularbeam:
        syscall += '-circular-beam '

    # Masking
    if mask:
        if mask.lower() == 'fits':
            mymask = glob.glob('*mask.fits')[0]
            syscall += '-fits-mask '+mymask+' '
        else:
            syscall += '-fits-mask '+mask+' '
    if automask:
        syscall += '-auto-mask '+str(automask)+' '
#    if autothreshold:
        syscall += '-auto-threshold '+str(autothreshold)+' '
#    if localrms:
        syscall += '-local-rms '
    if threshold:
        syscall += '-threshold '+str(threshold)+' '

    for myms in mslist:
        syscall += myms+' '

    return syscall


def generate_syscall_predict(msname,
                            imgbase,
                            field = cfg.WSC_FIELD,
                            nwlayersfactor = cfg.WSC_NWLAYERSFACTOR,
                            chanout = cfg.WSC_CHANNELSOUT,
                            usewgridder = cfg.WSC_USEWGRIDDER,
#                            imsize = cfg.WSC_IMSIZE,
#                            cellsize = cfg.WSC_CELLSIZE,
#                            predictchannels = cfg.WSC_PREDICTCHANNELS,
                            mem = cfg.WSC_MEM,
                            absmem = cfg.WSC_ABSMEM):

    # Generate system call to run wsclean in predict mode

    syscall = 'wsclean '
    syscall += '-log-time '
    syscall += '-predict '
    syscall += '-field '+str(field)+' '
    if usewgridder:
        syscall += '-use-wgridder '
    if not usewgridder:
        syscall += '-nwlayers-factor '+str(nwlayersfactor)+' '
    syscall += '-channels-out '+str(chanout)+' '
#    syscall += '-size '+str(imsize)+' '+str(imsize)+' '
#    syscall += '-scale '+cellsize+' '
    syscall += '-name '+imgbase+' '
    if absmem < 0:
        syscall += '-mem '+str(mem)+' '
    else:
        syscall += '-abs-mem '+str(absmem)+' '
#    syscall += '-predict-channels '+str(predictchannels)+' '
    syscall += msname

    return syscall 



def generate_syscall_makemask(restoredimage,
                            outfile = '',
                            thresh = cfg.MAKEMASK_THRESH,
                            boxsize = cfg.MAKEMASK_BOXSIZE,
                            smallbox = cfg.MAKEMASK_SMALLBOX,
                            islandsize = cfg.MAKEMASK_ISLANDSIZE,
                            dilation = cfg.MAKEMASK_DILATION,
                            zoompix = cfg.DDF_NPIX):

    # Generate call to MakeMask.py and dilate the result
  
    if outfile == '':
        outfile = restoredimage.replace('.fits','.mask.fits')

    syscall = 'bash -c "'
    syscall += 'python3 '+cfg.TOOLS+'/pyMakeMask.py '
    syscall += '--dilate='+str(dilation)+' '
    syscall += '--boxsize='+str(boxsize)+' '
    syscall += '--smallbox='+str(smallbox)+' '
    syscall += '--islandsize='+str(islandsize)+' '
    syscall += '--threshold='+str(thresh)+' '
    syscall += '--outfile='+str(outfile)+' '
    syscall += restoredimage

    if zoompix != '':
        zoomfits = outfile.replace('.fits','.zoom'+str(zoompix)+'.fits')
        syscall += ' && fitstool.py -z '+str(zoompix)+' -o '+zoomfits+' '
        syscall += outfile
    syscall += '"'

    return syscall,outfile


def generate_syscall_ddfacet(mspattern,
                          imgname,
                          ddid = cfg.DDF_DDID,
                          field = cfg.DDF_FIELD,
                          colname = cfg.DDF_COLNAME,
                          chunkhours = cfg.DDF_CHUNKHOURS,
                          datasort = cfg.DDF_DATASORT,
                          predictcolname = cfg.DDF_PREDICTCOLNAME,
                          initdicomodel = cfg.DDF_INITDICOMODEL,
                          outputalso = cfg.DDF_OUTPUTALSO,
                          outputimages = cfg.DDF_OUTPUTIMAGES,
                          outputcubes = cfg.DDF_OUTPUTCUBES,
                          npix = cfg.DDF_NPIX,
                          cell = cfg.DDF_CELL,
                          diammax = cfg.DDF_DIAMMAX,
                          diammin = cfg.DDF_DIAMMIN,
                          nfacets =cfg.DDF_NFACETS,
                          psfoversize = cfg.DDF_PSFOVERSIZE,
                          padding = cfg.DDF_PADDING,
                          robust = cfg.DDF_ROBUST,
                          sparsification = cfg.DDF_SPARSIFICATION,
                          ncpu = cfg.DDF_NCPU,
                          cachereset = cfg.DDF_CACHERESET,
                          cachedir = cfg.DDF_CACHEDIR,
                          cachehmp = cfg.DDF_CACHEHMP,
                          beam = cfg.DDF_BEAM,
                          beamnband = cfg.DDF_BEAMNBAND,
                          dtbeammin = cfg.DDF_DTBEAMMIN,
                          fitsparangleincdeg = cfg.DDF_FITSPARANGLEINCDEG,
                          beamcentrenorm = cfg.DDF_BEAMCENTRENORM,
                          beamsmooth = cfg.DDF_BEAMSMOOTH,
                          feedswap = cfg.DDF_FEEDSWAP,
                          nband = cfg.DDF_NBAND,
                          ndegridband = cfg.DDF_NDEGRIDBAND,
                          ddsols = cfg.DDF_DDSOLS,
                          ddmodegrid = cfg.DDF_DDMODEGRID,
                          ddmodedegrid = cfg.DDF_DDMODEDEGRID,
                          gain = cfg.DDF_GAIN,
                          fluxthreshold = cfg.DDF_FLUXTHRESHOLD,
                          cyclefactor = cfg.DDF_CYCLEFACTOR,
                          rmsfactor = cfg.DDF_RMSFACTOR,
                          deconvmode = cfg.DDF_DECONVMODE,
                          ssd_deconvpeakfactor = cfg.DDF_SSD_DECONVPEAKFACTOR,
                          ssd_maxminoriter = cfg.DDF_SSD_MAXMINORITER,
                          ssd_maxmajoriter = cfg.DDF_SSD_MAXMAJORITER,
                          ssd_enlargedata = cfg.DDF_SSD_ENLARGEDATA,
                          hogbom_deconvpeakfactor = cfg.DDF_HOGBOM_DECONVPEAKFACTOR,
                          hogbom_maxminoriter = cfg.DDF_HOGBOM_MAXMINORITER,
                          hogbom_maxmajoriter = cfg.DDF_HOGBOM_MAXMAJORITER,
                          hogbom_polyfitorder = cfg.DDF_HOGBOM_POLYFITORDER,
                          mask = cfg.DDF_MASK,
                          masksigma = cfg.DDF_MASKSIGMA,
                          conservememory = cfg.DDF_CONSERVEMEMORY):

    syscall = 'DDF.py '
    # [Data]
    syscall += '--Data-MS '+mspattern+'//'+ddid+'//'+field+' '
    syscall += '--Data-ColName '+colname+' '
    syscall += '--Data-ChunkHours '+str(chunkhours)+' '
    syscall += '--Data-Sort '+str(datasort)+' '
    # [Predict]
    if predictcolname:
        syscall += '--Predict-ColName '+predictcolname+' '
    if initdicomodel != '':
        syscall += '--Predict-InitDicoModel '+initdicomodel+' '
    # [Output]
    syscall += '--Output-Name '+imgname+' '
    syscall += '--Output-Mode Clean '
    syscall += '--Output-Also '+outputalso+' '
    syscall += '--Output-Images '+outputimages+' '
    if outputcubes != '':
        syscall += '--Output-Cubes '+outputcubes+' '
    # [Image]
    syscall += '--Image-NPix '+str(npix)+' '
    syscall += '--Image-Cell '+str(cell)+' '
    # [Facets]
    syscall += '--Facets-DiamMax '+str(diammax)+' '
    syscall += '--Facets-DiamMin '+str(diammin)+' '
    syscall += '--Facets-NFacets '+str(nfacets)+' '
    syscall += '--Facets-PSFOversize '+str(psfoversize)+' '
    syscall += '--Facets-Padding '+str(padding)+' '
    # [Weight]
    syscall += '--Weight-Mode Briggs '
    syscall += '--Weight-Robust '+str(robust)+' '
    # [CF]
    # syscall += '--CF-wmax 0 '
    # syscall += '--CF-Nw 100 '
    # [Comp]
    syscall += '--Comp-GridDecorr 0.01 '
    syscall += '--Comp-DegridDecorr 0.01 '
    syscall += '--Comp-Sparsification '+str(sparsification)+' '
    # [Parallel]
    syscall += '--Parallel-NCPU '+str(ncpu)+' '
    # [Cache]    
    syscall += '--Cache-Reset '+str(cachereset)+' '
    syscall += '--Cache-Dir '+str(cachedir)+' '
    syscall += '--Cache-HMP '+str(cachehmp)+' '
    # [Beam]
    if beam == '':
        syscall += '--Beam-Model None '
    else:
        syscall += '--Beam-Model FITS '
        syscall += "--Beam-FITSFile \'"+str(beam)+"\' "
        syscall += '--Beam-NBand '+str(beamnband)+' '
        syscall += '--Beam-DtBeamMin '+str(dtbeammin)+' '
        syscall += '--Beam-FITSParAngleIncDeg '+str(fitsparangleincdeg)+' '
        syscall += '--Beam-CenterNorm '+str(beamcentrenorm)+' '
        syscall += '--Beam-FITSFeedSwap '+str(feedswap)+' '
        syscall += '--Beam-Smooth '+str(beamsmooth)+' '
    # [Freq]
    syscall += '--Freq-NBand '+str(nband)+' '
    syscall += '--Freq-NDegridBand '+str(ndegridband)+' '
    # [DDESolutions]
    if ddsols != '':
        syscall += '--DDESolutions-DDSols '+ddsols+' '
        syscall += '--DDESolutions-DDModeGrid '+ddmodegrid+' '
        syscall += '--DDESolutions-DDModeDeGrid '+ddmodedegrid+' '
    # [Deconv]
    syscall += '--Deconv-Gain '+str(gain)+' '
    syscall += '--Deconv-FluxThreshold '+str(fluxthreshold)+' '
    syscall += '--Deconv-CycleFactor '+str(cyclefactor)+' '
    syscall += '--Deconv-RMSFactor '+str(rmsfactor)+' '
    if deconvmode.lower() == 'ssd':
        syscall += '--Deconv-Mode SSD '
        syscall += '--Deconv-PeakFactor '+str(ssd_deconvpeakfactor)+' '
        syscall += '--Deconv-MaxMajorIter '+str(ssd_maxmajoriter)+' '
        syscall += '--Deconv-MaxMinorIter '+str(ssd_maxminoriter)+' '
        syscall += '--SSDClean-NEnlargeData '+str(ssd_enlargedata)+' '
    elif deconvmode.lower() == 'hogbom':
        syscall += '--Deconv-Mode Hogbom '
        syscall += '--Deconv-PeakFactor '+str(hogbom_deconvpeakfactor)+' '
        syscall += '--Deconv-MaxMajorIter '+str(hogbom_maxmajoriter)+' '
        syscall += '--Deconv-MaxMinorIter '+str(hogbom_maxminoriter)+' '    
        syscall += '--Hogbom-PolyFitOrder '+str(hogbom_polyfitorder)+' '
    # [Mask]
    if mask.lower() == 'fits':
        mymask = sorted(glob.glob('*mask.fits')[0])
        syscall += '--Mask-Auto 0 '
        syscall += '--Mask-External '+mymask+' '
    elif mask.lower() == 'auto':
        syscall += '--Mask-Auto 1 '
        syscall += '--Mask-SigTh '+str(masksigma)+' '
    else:
        syscall += '--Mask-Auto 0 '
        syscall += '--Mask-External '+mask+' '
    # [Misc]
    syscall += '--Misc-ConserveMemory '+str(conservememory)+' '
    syscall += '--Log-Memory 1 '
    syscall += '--Log-Boring 1 '

    return syscall


def generate_syscall_killms(myms,
                        baseimg,
                        outsols,
                        nodesfile,
                        dicomodel = cfg.KMS_DICOMODEL,
                        tchunk = cfg.KMS_TCHUNK,
                        incol = cfg.KMS_INCOL,
                        outcol = cfg.KMS_OUTCOL,
                        beam = cfg.KMS_BEAM,
                        beamat = cfg.KMS_BEAMAT,
                        dtbeammin = cfg.KMS_DTBEAMMIN,
                        centrenorm = cfg.KMS_CENTRENORM,
                        nchanbeamperms = cfg.KMS_NCHANBEAMPERMS,
                        fitsparangleincdeg = cfg.KMS_FITSPARANGLEINCDEG,
                        fitsfeedswap = cfg.KMS_FITSFEEDSWAP,
                        maxfacetsize = cfg.KMS_MAXFACETSIZE,
                        uvminmax = cfg.KMS_UVMINMAX,
                        fieldid = cfg.KMS_FIELDID,
                        ddid = cfg.KMS_DDID,
                        ncpu = cfg.KMS_NCPU,
                        dobar = cfg.KMS_DOBAR,
                        debugpdb = cfg.KMS_DEBUGPDB,
                        solvertype= cfg.KMS_SOLVERTYPE,
                        dt = cfg.KMS_DT,
                        nchansols = cfg.KMS_NCHANSOLS,
                        niterkf = cfg.KMS_NITERKF,
                        covq = cfg.KMS_COVQ):

    # Generate system call to run killMS

    syscall = 'kMS.py '
    # [VisData]
    syscall+= '--MSName '+myms+' '
    syscall+= '--TChunk '+str(tchunk)+' '
    syscall+= '--InCol '+incol+' '
    syscall+= '--OutCol '+outcol+' '
    # [Beam]
    if beam == '':
        syscall+= '--BeamModel None '
    else:
        syscall+= '--BeamModel FITS '
        syscall+= '--BeamAt '+beamat+' '
        syscall+= '--DtBeamMin '+str(dtbeammin)+' '
        syscall+= '--CenterNorm '+str(centrenorm)+' '
        syscall+= '--NChanBeamPerMS '+str(nchanbeamperms)+' '
        syscall+= "--FITSFile \'"+str(beam)+"\' "
        syscall+= '--FITSParAngleIncDeg '+str(fitsparangleincdeg)+' '
        syscall+= '--FITSFeedSwap '+str(fitsfeedswap)+' '
    # [ImageSkyModel]
    syscall+= '--BaseImageName '+baseimg+' '
    if dicomodel != '':
        syscall+= '--DicoModel '+dicomodel+' '
    syscall+= '--NodesFile '+nodesfile+' '
    syscall+= '--MaxFacetSize '+str(maxfacetsize)+' '
    # [DataSelection]
    syscall+= '--UVMinMax '+uvminmax+' '
    syscall+= '--FieldID '+str(fieldid)+' '
    syscall+= '--DDID '+str(ddid)+' '
    # [Weighting]
    syscall+= '--Weighting Natural '
    # [Actions]
    syscall+= '--NCPU '+str(ncpu)+' '
    syscall+= '--DoBar '+str(dobar)+' '
#    syscall+= '--DebugPdb '+str(debugpdb)+' '
    # [Solutions]
    syscall+= '--OutSolsName '+outsols+' '
    # [Solvers]
    syscall+= '--SolverType '+solvertype+' '
    syscall+= '--PolMode Scalar '
    syscall+= '--dt '+str(dt)+' '
    syscall+= '--NChanSols '+str(nchansols)+' '
    # [KAFCA]
    syscall+= '--NIterKF '+str(niterkf)+' '
    syscall+= '--CovQ '+str(covq)+' '

    return syscall


