 #!/usr/bin/env python
# ian.heywood@physics.ox.ac.uk


import json
import os
import sys


# ------------------------------------------------------------------------
#
# Check for project_info file and get band
#

if os.path.isfile('project_info.json'):
    with open('project_info.json') as f:
        project_info = json.load(f)
    BAND = project_info['band']
else:
    BAND = 'not yet determined'


# ------------------------------------------------------------------------
#
# Paths for components and OUTPUTS
#

CWD = os.getcwd()
HOME = os.path.expanduser('~')

OXKAT = CWD+'/oxkat'
DATA = CWD+'/data'
TOOLS = CWD+'/tools'

GAINPLOTS = CWD+'/GAINPLOTS'
GAINTABLES = CWD+'/GAINTABLES'
IMAGES = CWD+'/IMAGES'
LOGS = CWD+'/LOGS'
SCRIPTS = CWD+'/SCRIPTS'
VISPLOTS = CWD+'/VISPLOTS'


# ------------------------------------------------------------------------
#
# Singularity settings
#

# Set to False to disable singularity entirely
USE_SINGULARITY = True

# The working folder is always bound into the containers. If your data are
# symlinked and located in a path that singularity cannot see by default then
# set BIND to that path. If you wish to bind multiple paths then use a
# comma-separated list.
BIND = ''

# Run containers with --cleanenv, so that environment variables from your
# login session (PYTHONPATH, conda settings, etc.) don't leak into them. Only
# the thread limits, TMPDIR and PYTHONNOUSERSITE=1 (which stops Python picking
# up packages pip-installed in ~/.local) are passed in. Needs singularity 3.6+
# or apptainer. Set to False to pass your whole environment through as before.
CONTAINER_CLEANENV = True

# IDIA_CONTAINER_PATH = ['/idia/software/containers/',HOME+'/containers/']
IDIA_CONTAINER_PATH = ['/software/astro/containers/oxkat/', HOME+'/containers/']
NODE_CONTAINER_PATH = [HOME+'/containers/']


ASTROPY_PATTERN = 'oxkat-0.41'
CASA_PATTERN = 'oxkat-0.41'
QUARTICAL_PATTERN = 'oxkat-0.41'
DDFACET_PATTERN = 'oxkat-0.41'
KILLMS_PATTERN = 'oxkat-0.41'
OWLCAT_PATTERN = 'oxkat-0.41'
RAGAVI_PATTERN = 'oxkat-0.41'
SHADEMS_PATTERN = 'oxkat-0.41'
TRICOLOUR_PATTERN = 'oxkat-0.41'
WSCLEAN_PATTERN = 'oxkat-0.41'


# ------------------------------------------------------------------------
#
# Slurm resource settings
#
# The partition names (Main, HighMem) are those of the ilifu/IDIA cluster.
#
# The CPU, memory and time requests are starting points. After a run, compare
# them with what each job actually used, e.g.
#   sacct -j <jobid> --format=JobName,Elapsed,MaxRSS,TotalCPU,ReqMem,AllocCPUS
# (or seff <jobid> where available) and trim them: smaller, shorter jobs
# generally start sooner on a busy cluster.
#

SLURM_ACCOUNT = '' # e.g. b09-mightee-ag, b24-thunderkat-ag
SLURM_RESERVATION = '' # e.g. lsp-mightee

SLURM_NODELIST = '' # Specify node(s) to use
SLURM_EXCLUDE = '' # Specify node(s) to exclude, e.g. highmem-003
SLURM_ARRAY_MAX_CONCURRENT = 0 # Max simultaneous tasks for per-scan (array) jobs, 0 = no limit

# Thread count passed to the tools. Every job script sets OXKAT_THREADS when it
# runs: to SLURM_CPUS_PER_TASK on idia, and to the number of CPUs (nproc) on a
# node unless OXKAT_THREADS is already set. OpenMP / BLAS / numba threads are
# capped to the same value, so no tool uses more cores than its job has.
THREADS = '${OXKAT_THREADS}'


SLURM_DEFAULTS = {
	'TIME': '12:00:00',
	'PARTITION': 'Main',
	'NTASKS': '1',
	'NODES': '1',
	'CPUS': '8',
	'MEM': '64GB',
}

# Per-scan (array) tasks, e.g. Tricolour on one sub-MS. Each task handles one
# scan, so needs far less than a whole-observation job.
SLURM_PERSCAN = {
    'TIME': '03:00:00',
    'PARTITION': 'Main',
    'NTASKS': '1',
    'NODES': '1',
    'CPUS': '16',
    'MEM': '96GB'
}

SLURM_WSCLEAN = {
    'TIME': '12:00:00',
    'PARTITION': 'Main',
    'NTASKS': '1',
    'NODES': '1',
    'CPUS': '32',
    'MEM': '230GB'
}

SLURM_EXTRALONG = {
    'TIME': '48:00:00',
    'PARTITION': 'Main',
    'NTASKS': '1',
    'NODES': '1',
    'CPUS': '32',
    'MEM': '230GB'
}

SLURM_HIGHMEM = {
    'TIME': '36:00:00',
    'PARTITION': 'HighMem',
    'NTASKS': '1',
    'NODES': '1',
    'CPUS': '32',
    'MEM': '480GB'
}

# ------------------------------------------------------------------------
#
# 1GC settings
#

# Scan intents, for automatic identification of cals/targets
CAL_1GC_TARGET_INTENT = 'TARGET'     # (partial) string to match for target intents
CAL_1GC_PRIMARY_INTENT = 'BANDPASS'  # (partial) string to match for primary intents
CAL_1GC_SECONDARY_INTENT = 'PHASE'   # (partial) string to match for secondary intents

# Pre-processing, operations applied when master MS is split to working MS
PRE_FIELDS = ''                      # Comma-separated list of fields to select from raw MS
                                     # Names or IDs, do not mix, do not use spaces
PRE_SCANS = ''                       # Comma-separated list of scans to select from raw MS
PRE_NCHANS = 1024                    # Integer number of channels for working MS
PRE_TIMEBIN = ''                     # Integration time for working MS, e.g. '8s', leave empty for no time averaging

# Reference antennas
CAL_1GC_REF_ANT = 'auto'             # Comma-separated list to manually specify refant(s)
CAL_1GC_REF_POOL = ['m000','m001','m002','m003','m004','m006'] 
                                     # Pool to re-order for reference antenna list for 'auto'

# Field selection, IDs only at present. (Use tools/ms_info.py.)
CAL_1GC_PRIMARY = 'auto'             # Primary calibrator field ID
CAL_1GC_TARGETS = 'auto'             # Comma-separated target field IDs
CAL_1GC_SECONDARIES = 'auto'         # Comma-separated secondary IDs
                                     # - Lists of equal length in targets and secondaries maps cals to targets
                                     # - A single ID in uses same secondary for all targets
                                     # - A length mismatch reverts to auto, so double check!

# GBK settings
CAL_1GC_FILLGAPS = 24                # Maximum channel gap over which to interpolate bandpass solutions

# Band specific options

if BAND == 'UHF':       

    CAL_1GC_FREQRANGE = '*:850~900MHz'        # Clean part of the band to use for generating UHF 1GC G-solutions
    CAL_1GC_UVRANGE = '>150m'               # Selection for baselines to include during 1GC B/G solving (K excluded)
    CAL_1GC_0408_MODEL = ([27.907,0.0,0.0,0.0],[-1.205],'850MHz')

    CAL_1GC_BAD_FREQS = ['*:540~570MHz',      # Lower band edge 
                        '*:1010~1150MHz']     # Upper band edge

    CAL_1GC_BL_FLAG_UVRANGE = '<600'        # Baseline range for which BL_FREQS are flagged
    CAL_1GC_BL_FREQS = []            

elif BAND == 'L':

    CAL_1GC_FREQRANGE = '*:1300~1400MHz'
    CAL_1GC_UVRANGE = '>150m'
    CAL_1GC_0408_MODEL = ([17.066,0.0,0.0,0.0],[-1.179],'1284MHz')

    CAL_1GC_BAD_FREQS = ['*:850~900MHz',      # Lower band edge
                        '*:1658~1800MHz',     # Upper bandpass edge
                        '*:1419.8~1421.3MHz'] # Galactic HI

    CAL_1GC_BL_FLAG_UVRANGE = '<600'
    CAL_1GC_BL_FREQS = ['*:900MHz~915MHz',    # GSM and aviation
                        '*:925MHz~960MHz',                
                        '*:1080MHz~1095MHz',
                        '*:1565MHz~1585MHz',  # GPS
                        '*:1217MHz~1237MHz',
                        '*:1375MHz~1387MHz',
                        '*:1166MHz~1186MHz',
                        '*:1592MHz~1610MHz',  # GLONASS
                        '*:1242MHz~1249MHz',
                        '*:1191MHz~1217MHz',  # Galileo
                        '*:1260MHz~1300MHz',
                        '*:1453MHz~1490MHz',  # Afristar
                        '*:1616MHz~1626MHz',  # Iridium
                        '*:1526MHz~1554MHz',  # Inmarsat
                        '*:1600MHz']          # Alkantpan
                                            # https://github.com/ska-sa/MeerKAT-Cookbook/blob/master/casa/L-band%20RFI%20frequency%20flagging.ipynb

elif BAND == 'S0':

    CAL_1GC_FREQRANGE = '*:2300~2400MHz'
    CAL_1GC_UVRANGE = '>150m'
    CAL_1GC_0408_MODEL = ([9.193,0.0,0.0,0.0],[-1.144],'2187MHz')   
    CAL_1GC_BAD_FREQS = ['*:1700~1800MHz',    # Lower band edge 
                        '*:2500~2650MHz']     # Upper band edge
    CAL_1GC_BL_FLAG_UVRANGE = '<600'
    CAL_1GC_BL_FREQS = []

elif BAND == 'S1':

    CAL_1GC_FREQRANGE = ''
    CAL_1GC_UVRANGE = '>150m'
    CAL_1GC_0408_MODEL = ([8.244,0.0,0.0,0.0],[-1.138],'2406MHz')   
    CAL_1GC_BAD_FREQS = ['*:1967~2056MHz',    # Lower band edge 
                        '*:2756~2845MHz']     # Upper band edge
    CAL_1GC_BL_FLAG_UVRANGE = '<600'
    CAL_1GC_BL_FREQS = []

elif BAND == 'S2':

    CAL_1GC_FREQRANGE = ''
    CAL_1GC_UVRANGE = '>150m'
    CAL_1GC_0408_MODEL = ([7.468,0.0,0.0,0.0],[-1.133],'2625MHz')   
    CAL_1GC_BAD_FREQS = ['*:2187~2275MHz',    # Lower band edge 
                        '*:2975~3063MHz']     # Upper band edge
    CAL_1GC_BL_FLAG_UVRANGE = '<600'
    CAL_1GC_BL_FREQS = []

elif BAND == 'S3':

    CAL_1GC_FREQRANGE = ''
    CAL_1GC_UVRANGE = '>150m'
    CAL_1GC_0408_MODEL = ([6.822,0.0,0.0,0.0],[-1.128],'2483MHz')   
    CAL_1GC_BAD_FREQS = ['*:2405~2493MHz',    # Lower band edge 
                        '*:3194~3282MHz']     # Upper band edge
    CAL_1GC_BL_FLAG_UVRANGE = '<600'
    CAL_1GC_BL_FREQS = []

elif BAND == 'S4':

    CAL_1GC_FREQRANGE = '*:2900~3000MHz'
    CAL_1GC_UVRANGE = '>150m'     
    CAL_1GC_0408_MODEL = ([6.423,0.0,0.0,0.0],[-1.124],'3000MHz')   
    CAL_1GC_BAD_FREQS = ['*:2600~2710MHz',    # Lower band edge 
                        '*:3390~3600MHz']     # Upper band edge
    CAL_1GC_BL_FLAG_UVRANGE = '<600'
    CAL_1GC_BL_FREQS = []


# LINE modifiers
CAL_1GC_LINE_FILLGAPS = 48

# ------------------------------------------------------------------------
#
# 2GC settings
#


# CASA gaincal settings
CAL_2GC_UVRANGE = '>150m'            # Selection for baselines to include during G solving
CAL_2GC_PSOLINT = '64s'              # Solution interval for phase-only selfcal
CAL_2GC_APSOLINT = 'inf'             # Solution interval for amplitude and phase selfcal

# QuartiCal
CAL_2GC_DELAYCAL_CONFIG = DATA+'/quartical/2GC_delaycal.yaml'


# ------------------------------------------------------------------------
#
# 3GC peeling settings
#

CAL_3GC_PEEL_NCHAN = 32
CAL_3GC_PEEL_BRIGGS = -0.6
CAL_3GC_PEEL_REGION = ''  # DS9 region file per source to peel, comma-separated for more than one
                          # Leave blank to search for <fieldname>*peel*.reg in the current path
                          # (sorted, one direction per file). Each source goes in its own
                          # DIR<n>_DATA column, the same size as DATA, so more than two is unusual.
CAL_3GC_PEEL_REMOVE_DIRCOLS = True # Remove the DIR<n>_DATA columns once peeling has finished
CAL_3GC_PEEL_CONFIG = DATA+'/quartical/3GC_peel.yaml'
CAL_3GC_FACET_REGION = '' # Specify DS9 region to define tessel centres
                          # Leave blank to search for <fieldname>*facet*.reg in the current path
                          # Regions specified here and above will apply to all fields, and so can
                          # be used to e.g. peel the same source from a compact mosaic rather than
                          # having to provide multiple copies of the same region on a per-field basis


# ------------------------------------------------------------------------
#
# Flag settings
#

SAVE_FLAGS = False


# ------------------------------------------------------------------------
#
# wsclean defaults
#
# General
WSC_MEM = 90
WSC_ABSMEM = -1 # in GB; mem is used if absmem is negative, calculated automatically for HPC, see absmem_helper
WSC_CONTINUE = False
WSC_PARALLELREORDERING = 8
# Outputs
WSC_MAKEPSF = False
WSC_NODIRTY = False
WSC_SOURCELIST = True
# Data selection
WSC_FIELD = 0
WSC_STARTCHAN = -1
WSC_ENDCHAN = -1
WSC_MINUVL = ''
WSC_MAXUVL = ''
WSC_EVEN = False
WSC_ODD = False
WSC_INTERVAL0 = None
WSC_INTERVAL1 = None
WSC_INTERVALSOUT = None
# Image dimensions
WSC_IMSIZE = 10240
WSC_CELLSIZE = '1.1asec'
# Gridding / degridding
WSC_USEWGRIDDER = True
WSC_WGRIDDERACCURACY = 5e-5
WSC_BDA = False
WSC_BDAFACTOR = 10
WSC_NOMODEL = False
WSC_NWLAYERSFACTOR = 5
WSC_PADDING = 1.2
WSC_USEIDG = False # use image-domain gridder (not useable yet)
WSC_IDGMODE = 'CPU'
WSC_PREDICTCHANNELS = 64
# Weighting
WSC_BRIGGS = -0.3
WSC_TAPERGAUSSIAN = ''
# Deconvolution
WSC_PARALLELDECONVOLUTION = 2560
WSC_MULTISCALE = False
WSC_SCALES = '0,3,9'
WSC_NITER = 80000
WSC_GAIN = 0.15
WSC_MGAIN = 0.9
WSC_CHANNELSOUT = 8
WSC_FITSPECTRALPOL = 4
WSC_JOINCHANNELS = True
WSC_NONEGATIVE = False
WSC_STOPNEGATIVE = False
WSC_CIRCULARBEAM = True
# Masking
WSC_MASK = 'auto'
WSC_THRESHOLD = 1e-6
WSC_AUTOMASK = 4.0
WSC_AUTOTHRESHOLD = 1.0
WSC_LOCALRMS = True

# Band modifiers
if BAND == 'UHF':
    WSC_CELLSIZE = '1.7asec'
    WSC_BRIGGS = -0.5
    WSC_BDAFACTOR = 4
    WSC_NWLAYERSFACTOR = 5
if BAND == 'S0':
    WSC_CELLSIZE = '0.65asec'
if BAND == 'S1':
    WSC_CELLSIZE = '0.61asec'
if BAND == 'S2':
    WSC_CELLSIZE = '0.58asec'
if BAND == 'S3':
    WSC_CELLSIZE = '0.54asec'    
if BAND == 'S4':
    WSC_CELLSIZE = '0.5asec'


# ------------------------------------------------------------------------
#
# MakeMask defaults
#


MAKEMASK_THRESH = 6.0
MAKEMASK_BOXSIZE = 500
MAKEMASK_SMALLBOX = 50
MAKEMASK_ISLANDSIZE = 30000
MAKEMASK_DILATION = 3


# ------------------------------------------------------------------------
#
# DDFacet defaults
#


# [Data]
DDF_DDID = 'D*'
DDF_FIELD = 'F0'
DDF_COLNAME = 'CORRECTED_DATA'
DDF_CHUNKHOURS = 0.5
DDF_DATASORT = 1
# [Predict]
DDF_PREDICTCOLNAME = '' # MODEL_DATA or leave empty to disable predict
DDF_INITDICOMODEL = ''
# [Output]
DDF_OUTPUTALSO = 'oenNS'
DDF_OUTPUTIMAGES = 'DdPMmRrIikz' # add 'A' to re-include spectral index map
DDF_OUTPUTCUBES = 'MmRi' # output intrinsic and apparent resid and model cubes
# [Image]
DDF_NPIX = 10125
DDF_CELL = 1.1
# [Facets]
DDF_DIAMMAX = 0.25
DDF_DIAMMIN = 0.05
DDF_NFACETS = 4 # crank this up (32?) to get better beam resolution if FITS beam is used
DDF_PSFOVERSIZE = 1.5
DDF_PADDING = 3.0 # padding needs increasing from default if NFacets is raised to prevent aliasing
# [Weight]
DDF_ROBUST = 0.0
# [Convolution Functions]
# DDF_NW = 100 # Increase for strong off-axis sources
# [Comp]
DDF_SPARSIFICATION = '0' # [100,30,10] grids every 100th visibility on major cycle 1, every 30th on cycle 2, etc.
# [Parallel]
DDF_NCPU = THREADS
# [Cache]
DDF_CACHERESET = 0
DDF_CACHEDIR = '.'
DDF_CACHEHMP = 1
# [Beam]
DDF_BEAM = '' # specify beam cube of the form: meerkat_pb_jones_cube_95channels_$(xy)_$(reim).fits
DDF_BEAMNBAND= 10
DDF_DTBEAMMIN = 1
DDF_FITSPARANGLEINCDEG = 0.5
DDF_BEAMCENTRENORM = True
DDF_FEEDSWAP = 1
DDF_BEAMSMOOTH = False
# [Freq]
DDF_NBAND = 8
DDF_NDEGRIDBAND = 8
# [DDESolutions]
DDF_DDSOLS = ''
DDF_DDMODEGRID = 'AP'
DDF_DDMODEDEGRID = 'AP'
# [Deconv]
DDF_GAIN = 0.15
DDF_FLUXTHRESHOLD = 3e-6
DDF_CYCLEFACTOR = 0
DDF_RMSFACTOR = 3.0	
DDF_DECONVMODE = 'hogbom'
DDF_SSD_DECONVPEAKFACTOR = 0.001
DDF_SSD_MAXMAJORITER = 3
DDF_SSD_MAXMINORITER = 120000
DDF_SSD_ENLARGEDATA = 0
DDF_HOGBOM_DECONVPEAKFACTOR = 0.1
DDF_HOGBOM_MAXMAJORITER = 5
DDF_HOGBOM_MAXMINORITER = 100000
DDF_HOGBOM_POLYFITORDER = 4
# [Mask]
DDF_MASK = 'auto' # 'auto' enables automasking 
                  # 'fits' uses the first *.mask.fits in the current folder
                  # otherwise pass a filename to use a specific FITS image
# [Misc]
DDF_MASKSIGMA = 4.5
DDF_CONSERVEMEMORY = 1


# Band modifiers
if BAND == 'UHF':
    DDF_CELL = 1.7
    DDF_ROBUST = -0.5
if BAND == 'S0':
    DDF_CELL = 0.65
if BAND == 'S1':
    DDF_CELL = 0.61
if BAND == 'S2':
    DDF_CELL = 0.58
if BAND == 'S3':
    DDF_CELL = 0.54
if BAND == 'S4':
    DDF_CELL = 0.5


# ------------------------------------------------------------------------
#
# killMS defaults
#


# [VisData]
KMS_TCHUNK = 0.5
KMS_INCOL = 'CORRECTED_DATA'
KMS_OUTCOL = 'MODEL_DATA'
# [Beam]
KMS_BEAM = ''
KMS_BEAMAT = 'Facet'
KMS_DTBEAMMIN = 1
KMS_CENTRENORM = 1
KMS_NCHANBEAMPERMS = 95
KMS_FITSPARANGLEINCDEG = 0.5
KMS_FITSFEEDSWAP = 1
# [ImageSkyModel]
KMS_DICOMODEL = ''
KMS_MAXFACETSIZE = 0.25
# [DataSelection]
KMS_UVMINMAX = '0.15,8500.0'
KMS_FIELDID = 0
KMS_DDID = 0
# [Actions]
KMS_NCPU = THREADS
KMS_DOBAR = 0
KMS_DEBUGPDB = 0
# [Solvers]
KMS_SOLVERTYPE = 'KAFCA' # or 'CohJones', note case sensitivity
KMS_DT = 5
KMS_NCHANSOLS = 8
# [KAFCA]
KMS_NITERKF = 9
KMS_COVQ = 0.05
