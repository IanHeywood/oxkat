#!/usr/bin/env python
# ian.heywood@physics.ox.ac.uk

import glob
import sys
from optparse import OptionParser
from pyrap.tables import table


def add_data_col(msname,colname):
    tt = table(msname,readonly=False)
    colnames = tt.colnames()
    if colname in colnames:
        print(colname+' already exists, will not be created')
    else:
        print('Adding '+colname+' to '+msname)
        desc = tt.getcoldesc('DATA')
        desc['name'] = colname
        desc['comment'] = desc['comment'].replace(' ','_')
        tt.addcols(desc)
    tt.done()


def check_subms_columns(msname,cols,present=True):

    """ For a multi-MS, return 'subms: column' for each sub-MS where a column
    in cols is missing (present=True) or still there (present=False).
    Returns an empty list for a plain MS.
    """

    problems = []
    for subms in sorted(glob.glob(msname+'/SUBMSS/*.ms')):
        st = table(subms,ack=False)
        colnames = st.colnames()
        st.done()
        for col in cols:
            if (col in colnames) != present:
                problems.append(subms+': '+col)
    return problems


def main():

    parser = OptionParser(usage = '%prog [options] msname')
    parser.add_option('--colname', dest = 'colname', default = 'DIR1_DATA', help = 'Name (or comma-separated list) of new data column(s) (default = DIR1_DATA)')
    (options,args) = parser.parse_args()
    colname = options.colname

    if len(args) != 1:
        print('Please specify a Measurement Set')
        sys.exit()
    else:
        msname = args[0].rstrip('/')

    cols = [col.strip() for col in colname.split(',') if col.strip() != '']
    for col in cols:
        add_data_col(msname,col)

    # For a multi-MS, check that every sub-MS now has the column(s): columns
    # added at the top level are expected to reach each sub-MS
    missing = check_subms_columns(msname,cols,present=True)
    if missing:
        print('ERROR: column(s) missing from sub-MS after adding at top level:')
        for line in missing:
            print('  '+line)
        sys.exit(1)


if __name__ == '__main__':

    main()
