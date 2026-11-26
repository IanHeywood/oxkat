# setups

This is where 'setup' scripts live. These are `Python` scripts that generate bash files containing sequential calls to various radio astronomy packages, or other `Python` scripts that form part of `oxkat`. Executing the resulting script will run these calls in order or, if you are using a cluster, submit an interdependent batch of jobs to the queue.

The computing infrastructure must be specified when a setup script is run, for example:

```
$ python setups/1GC.py idia
...
$ ./submit_1GC_jobs.sh
```

where `idia` can be replaced with `node` when you want to execute the jobs on your own machine or a standalone node. In `node` mode the jobs run one after another in your terminal and stop at the first failure, so on a remote machine start the submit script inside `tmux` or `screen` (or with `nohup`) so that a dropped connection doesn't end the run. The tools use all of the machine's CPUs unless you set `OXKAT_THREADS` beforehand. If you prefer to run software that has been installed directly, 	or inside a `Python` virtual environment, then `Singularity` can be disabled entirely via the `USE_SINGULARITY` switch in the [`config.py`](oxkat/config.py) file.

Processing jobs are partitioned in stages, the full ordering being GET_INFO, 1GC, 2GC, 3GC_peel, 3GC_facet. After each stage it is prudent to pause and examine the state of the processing before continuing. If you are gung-ho and don't pay the electricity bill then you can just execute them in order and collect your map at the end, although the 3GC peeling and facet-based calibration require the user to provide some region files to guide the direction-dependent calibration.

`oxkat` assumes that your starting point is a typical MeerKAT observation. To process your MeerKAT data they must be in a Measurement Set (MS), containing your target scans as well as suitably-tagged primary and secondary calibrator scans. Clone the contents of the root `oxkat` repo into an empty folder, then copy (or place a symlink to) your MS in the same folder and you will be ready to go. A `JSON` file called `project_info.json` will be created by the initial GET_INFO script, which contains some deductions about the input MS. This JSON file is relied upon throughout the standard workflow. It is possible to use the later stages of `oxkat` to ingest an MS that has been partially processed elsewhere, however it is fiddly, and might require some manual editing of the project info file or setup scripts.

There follows a description of the available setup scripts, in the order in which they should be run. Technically only the 1GC stage and the first imaging steps of 2GC are required to obtain a calibrated image of your target(s), however the resulting image can often be significantly improved by direction-independent and direction-dependent self-calibration using the 2GC and 3GC recipes, as well as the more robust deconvolution that these stages provide.

---

## GET_INFO

This initial step will:

* [Determine the observing band]() (UHF, L-band, or one of the five S-band sub-bands).

* [Examine the contents]() of the MS to identify target and calibrator fields. The preferred primary calibrator is either PKS B1934-608 or PKS B0408-65, but others should work as long as `CASA` knows about them. 

* [Pair targets with the secondary calibrator]() that is closest to them on the sky.

* [Select a preferred reference antenna]() based on minimal flag percentages.

* Produce an `msinfo` log file containing information about the observation (similar to `CASA`'s `listobs` task).

* Produce a `sun` log file that lists the absolute and relative positions of the Sun and Moon on a per-scan basis.

* Produce a `scantimes` log file that has detailed information about the timestamps of each scan, useful for variability studies.

* Write the relevant information to a `JSON` file that is read and relied upon by subsequent steps.

---

## 1GC

This stage mostly involves using `CASA` to execute the provided processing scripts. The `1GC.py` setup reads `project_info.json` and performs the following steps:

* [Create the working MS]() from your source MS as a multi-MS (MMS), with one sub-MS per scan in its `SUBMSS` folder, averaging it down to 1024 channels (the default setting, if necessary). The field and scan selections in `PRE_FIELDS` and `PRE_SCANS` are applied here, and a map of scan number to sub-MS is written alongside the MMS (`<working_ms>.subms_map.json`).

* [Apply basic flagging]() commands to all fields.

* [Run autoflaggers]() on the calibrator fields.

* [Derive delay (***K***), bandpass (***B***), gain (***G***) calibrations]() from the primary and secondary calibrators and apply them to all calibrators and targets. ***K***, ***B***, and ***G*** corrections are derived in an iterative way, with rounds of residual flagging in between.

* [Plot the gain tables]() using `ragavi-gains`.

* [Autoflag the target data]() using `tricolour` on the `CORRECTED_DATA` column. This runs as a SLURM array job with one task per target scan sub-MS, and the next step waits until every task has succeeded. `SLURM_ARRAY_MAX_CONCURRENT` in [`config.py`](../oxkat/config.py) limits how many tasks run at once.

* [Split the target data]() out into one multi-MS per target, with one sub-MS per scan, the reference-calibrated data in the `DATA` column, and `MODEL_DATA` and `CORRECTED_DATA` columns created. Tools treat each target MMS as a single MS, and later per-scan stages work on its sub-MSs directly. A scan map is written next to each one (`<target_ms>.subms_map.json`).

* [Plot visibilities]() of the corrected calibrator data using `shadeMS`.

Flagging operations are (optionally) saved to the `.flagversions` tables at every stage. Products for examination are stored in the `GAINTABLES` and `VISPLOTS` folders.

The scan map is recorded by GET_INFO, so if you are re-using a `project_info.json` file made by an older version of `oxkat` then re-run GET_INFO first.


---

## 2GC

The `2GC.py` script performs direction-independent self-calibration. The following steps will be performed for every target MS extracted from the source MS:

* [Image the target](), unconstrained deconvolution of the `DATA` column using `wsclean`.

* [Generate a FITS mask]() of the field from this image using local RMS thresholding.

* [Masked deconvolution]() of the `DATA` column using `wsclean` and this FITS mask.

* [Predict model visibilities]() based on the resulting clean component model using `wsclean`.

* [Self calibrate]() the data for delays and phase offsets using `QuartiCal`, writing `CORRECTED_DATA`. Solutions are stored in `GAINTABLES/delaycal_<field>_<timestamp>.qc` and plotted to `GAINPLOTS`. The solver settings are in [`data/quartical/2GC_delaycal.yaml`](../data/quartical/2GC_delaycal.yaml).

* [Masked deconvolution]() of the `CORRECTED_DATA` using `wsclean`.

* [Predict model visibilities]() based on the refined model from the `CORRECTED_DATA` image.

* [Refine the FITS mask]() based on the self-calibrated image, and crop it in case it is required later by `DDFacet`.

If you are running on a cluster then the steps above will be submitted for each field in parallel. The resulting image(s) will be available for examination in the `IMAGES` folder.

If a mask matching `*<field-name>*.mask0.fits` is already in the `IMAGES` folder then it is used directly and the first two steps are skipped. This lets you supply your own mask, and means that re-running the 2GC setup re-uses the mask made the first time.

The default `oxkat` settings have automatically produced decent full-band continuum images for a range of of observing scenarios. However the default imaging setup will tend to struggle with fields that contain strong, extended emission, e.g. observations in the Galactic plane. For fields such as this it might be beneficial to replace the initial mask with a [thresholded mask](https://github.com/IanHeywood/oxkat/blob/master/tools/make_threshold_mask.py) prior to running the 2GC stage. Enabling multiscale in the `wsclean` section of [`config.py`](oxkat/config.py) may also help, and iterative deconvolution with the mask refined at each iteration might be necessary. 


---

## 3GC

3GC scripts perform direction-dependent self-calibration. `oxkat` has two standard recipes in the form of the `3GC_peel.py` and `3GC_facet.py` script. The first script uses `wsclean` to model and `QuartiCal` to peel one or more strong problem sources (in practice one, occasionally two) from the visibilities and leave a residual set of visibilities to be subsequently imaged. The second script uses `killMS` to derive directional gain corrections that are then applied by `DDFacet` during imaging. This is far more likely to be required than the peeling stage, however if both are required then peeling must be done first.

At present, user input is required for both of the 3GC recipes, in the form of DS9 region files (circles only, at present). For peeling, each region file defines the outline of one problem source, and each file becomes one peeling direction. The peeling region(s) can be passed to the setup script via the `CAL_3GC_PEEL_REGION` parameter in [`config.py`](oxkat/config.py) (comma-separated for more than one). The sources defined by these regions will then be peeled from all of the target sources in the MS, an example use-case being a close-packed mosaic that are all blighted by the same problem source. Alternatively region files of the format `*<fieldname>*peel*.reg` can be placed in the working folder, and these will be picked up automatically (sorted by name, one direction per file). Fields that do not have a corresponding region file will not be peeled.

For `3GC_facet.py` a region file that defines the centres of the tessels that receive a directional gain correction must be provided in the same folder of the MS. The region file rules are the same as for the peeling stage. If the `CAL_3GC_FACET_REGION` parameter in [`config.py`](oxkat/config.py) is not set, then the setup script will automatically look for a region file of the format `*<fieldname>*facet*.reg` suffix in the working folder. The 3GC facet calibration step now seems to work (albeit quite slowly) on the IDIA / ilifu cluster, but requires the HighMem nodes, of which there are only two.

#### 3GC_peel.py

If your original MS has multiple fields then move the target Measurement Sets that you do not wish to process out of the working folder, leaving only the MS with the problem source. If you have defined the region file and set the relevant parameter in [`config.py`](oxkat/config.py), then the `3GC_peel.py` script will setup the following steps:

* [Generate a model]() of the field with higher angular and frequency resolution using `wsclean`.

* [Partition the model]() into one FITS cube per problem source, plus a main-sky cube with all of the peel regions blanked.

* [Add a model column]() per problem source (`DIR1_DATA`, `DIR2_DATA`, ...) at the top level of the target MMS, checking that every sub-MS has received it. Each column is the same size as `DATA`.

* Per scan, as a SLURM array over the sub-MSs: [copy `CORRECTED_DATA` to `DATA`](), [predict the main sky]() into `MODEL_DATA` and [each problem source]() into its own column, using `wsclean -model-column` (wsclean 3.6 or later).

* Per scan: [peel the problem source(s)]() using `QuartiCal`, solving for direction-independent gains on the main sky and a direction-dependent gain per problem source, and storing the corrected visibilities with the problem sources subtracted in `CORRECTED_DATA`. Solutions are stored in `GAINTABLES/peeling_<field>_<timestamp>_scan<N>.qc`, and all scans are plotted together to `GAINPLOTS`. The solver settings are in [`data/quartical/3GC_peel.yaml`](../data/quartical/3GC_peel.yaml).

* [Remove the `DIR<n>_DATA` columns]() to free the disk space (set `CAL_3GC_PEEL_REMOVE_DIRCOLS = False` to keep them).

Each per-scan stage completes for every scan before the next one starts.

The `CORRECTED_DATA` column must then be imaged, or the resulting MS can be passed to `3GC_facet.py` for further direction-dependent corrections.

#### 3GC_facet.py

The following steps will be performed for every target in the source MS:

* [Image the `CORRECTED_DATA` column]() using `DDFacet`.

* [Solve for tessel-based gains]() using `killMS`, as defined by the user-provided region file.

* [Re-image the `CORRECTED_DATA` column]() using `DDFacet` with the directional gains applied.

---
