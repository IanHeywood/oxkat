#!/usr/bin/env python
# ian.heywood@physics.ox.ac.uk

# Quick-look plots of QuartiCal gain solutions.
#
# Usage: python3 oxkat/PLOT_quartical_gains.py <gain_dir.qc> [<gain_dir.qc> ...] [term ...]
#
# Several gain directories (e.g. one per scan from the per-scan peeling jobs)
# are combined in time into one set of plots, named after the first directory
# with any _scan<N> removed.
#
# For each gain term (default: every term in the gain directories) and each
# direction, writes PNGs of gain amplitude and phase against time, one
# panel per antenna, to the GAINPLOTS folder. The middle solution channel
# is plotted for terms solved in frequency chunks. Parameterised terms
# (e.g. delay_and_offset) also get a plot of each parameter against time.
#
# This is a diagnostic step: problems with one term are reported and the
# remaining terms are still plotted.


import glob
import os
import os.path as o
import re
import sys
sys.path.append(o.abspath(o.join(o.dirname(sys.modules[__name__].__file__), "..")))

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy

from oxkat import config as cfg


def get_terms(gain_dir):

    """ Gain terms are stored as one zarr group per term in the gain directory """

    terms = []
    for path in sorted(glob.glob(o.join(gain_dir,'*'))):
        if o.isdir(path):
            terms.append(o.basename(path))
    return terms


def concat_time(datasets, var, time_coord):

    """ Concatenate a variable over the per-scan datasets that QuartiCal
    writes, returning (times, values) sorted in time.
    """

    times = []
    values = []
    for ds in datasets:
        times.append(numpy.asarray(ds[time_coord].values))
        values.append(numpy.asarray(ds[var].values))
    times = numpy.concatenate(times)
    values = numpy.concatenate(values, axis=0)
    order = numpy.argsort(times)
    return times[order], values[order]


def panel_grid(nant):
    ncols = int(numpy.ceil(numpy.sqrt(nant)))
    nrows = int(numpy.ceil(nant/float(ncols)))
    return nrows, ncols


def plot_per_antenna(times, values, flags, antennas, labels, ylabel, title, outfile):

    """ values / flags have shape (time, antenna, n_series) """

    t_hours = (times - times.min())/3600.0
    nrows, ncols = panel_grid(len(antennas))
    fig, axes = plt.subplots(nrows, ncols, figsize=(2.6*ncols, 2.0*nrows),
                             sharex=True, sharey=True, squeeze=False)
    for i, ant in enumerate(antennas):
        ax = axes[i//ncols][i % ncols]
        for k, label in enumerate(labels):
            y = numpy.array(values[:,i,k], dtype=float)
            if flags is not None:
                y[flags[:,i,k]] = numpy.nan
            ax.plot(t_hours, y, '.', ms=2, label=label)
        ax.set_title(str(ant), fontsize=7)
        ax.tick_params(labelsize=6)
    for j in range(len(antennas), nrows*ncols):
        axes[j//ncols][j % ncols].axis('off')
    axes[0][0].legend(fontsize=6, markerscale=3)
    fig.supxlabel('Time since start [h]', fontsize=8)
    fig.supylabel(ylabel, fontsize=8)
    fig.suptitle(title, fontsize=9)
    fig.tight_layout()
    fig.savefig(outfile, dpi=120)
    plt.close(fig)
    print('Wrote '+outfile)


def plot_term(gain_dirs, term, outdir, name):

    from daskms.experimental.zarr import xds_from_zarr

    datasets = []
    for gain_dir in gain_dirs:
        if o.isdir(o.join(gain_dir, term)):
            datasets += xds_from_zarr(gain_dir.rstrip('/')+'::'+term)
    if len(datasets) == 0:
        print('No datasets for term '+term)
        return

    ds0 = datasets[0]
    antennas = list(ds0['antenna'].values) if 'antenna' in ds0.coords else list(range(ds0.sizes['antenna']))
    corrs = list(ds0['correlation'].values) if 'correlation' in ds0.coords else list(range(ds0.sizes['correlation']))
    ndir = ds0.sizes.get('direction', 1)
    prefix = o.join(outdir, name+'_'+term)

    # Gains: (time, freq, antenna, direction, correlation)
    times, gains = concat_time(datasets, 'gains', 'gain_time')
    flags = None
    if 'gain_flags' in ds0:
        _, gflags = concat_time(datasets, 'gain_flags', 'gain_time')
        flags = gflags.astype(bool)

    if gains.ndim == 6:
        # Full 2x2 stored as (..., corr, corr): plot the diagonal
        ncorr = gains.shape[-1]
        gains = numpy.stack([gains[...,c,c] for c in range(ncorr)], axis=-1)
        corrs = ['XX','YY'][:ncorr] if ncorr == 2 else list(range(ncorr))

    mid = gains.shape[1]//2
    for d in range(ndir):
        g = gains[:,mid,:,d,:]
        f = None
        if flags is not None:
            f = flags[:,mid,:,d]
            f = numpy.repeat(f[...,None], g.shape[-1], axis=-1)
        suffix = '_dir'+str(d) if ndir > 1 else ''
        plot_per_antenna(times, numpy.abs(g), f, antennas, [str(c) for c in corrs],
                         'Amplitude', term+suffix+' amplitude', prefix+suffix+'_amp.png')
        plot_per_antenna(times, numpy.degrees(numpy.angle(g)), f, antennas, [str(c) for c in corrs],
                         'Phase [deg]', term+suffix+' phase', prefix+suffix+'_phase.png')

    # Parameters of parameterised terms: (time, freq, antenna, direction, param)
    if 'params' in ds0:
        ptimes, params = concat_time(datasets, 'params', 'param_time')
        names = list(ds0['param_name'].values) if 'param_name' in ds0.coords else list(range(params.shape[-1]))
        pmid = params.shape[1]//2
        for d in range(params.shape[3]):
            suffix = '_dir'+str(d) if params.shape[3] > 1 else ''
            for p, name in enumerate(names):
                vals = params[:,pmid,:,d,p][...,None]
                plot_per_antenna(ptimes, vals, None, antennas, [str(name)],
                                 str(name), term+suffix+' '+str(name),
                                 prefix+suffix+'_param_'+str(name).replace('/','_')+'.png')


def main():

    args = sys.argv[1:]
    gain_dirs = [a for a in args if o.isdir(a)]
    terms = [a for a in args if not o.isdir(a)]

    if len(gain_dirs) == 0:
        print('Usage: PLOT_quartical_gains.py <gain_dir.qc> [<gain_dir.qc> ...] [term ...]')
        print('No gain directories found in: '+' '.join(args))
        sys.exit(1)

    name = re.sub(r'_scan[0-9]+', '', o.basename(gain_dirs[0].rstrip('/'))).replace('.qc','')
    if len(terms) == 0:
        for gain_dir in gain_dirs:
            terms += [t for t in get_terms(gain_dir) if t not in terms]

    outdir = cfg.GAINPLOTS
    if not o.isdir(outdir):
        os.mkdir(outdir)

    failed = []
    for term in terms:
        try:
            plot_term(gain_dirs, term, outdir, name)
        except Exception as err:
            print('Could not plot term '+term+': '+repr(err))
            failed.append(term)

    if failed and len(failed) == len(terms):
        sys.exit(1)


if __name__ == "__main__":
    main()
