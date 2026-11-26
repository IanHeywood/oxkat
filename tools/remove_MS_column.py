#!/usr/bin/env python
# ian.heywood@physics.ox.ac.uk

# Remove one or more columns from a Measurement Set or multi-MS, e.g. the
# DIRn_DATA model columns once peeling has finished, to free the disk space.
# For a multi-MS the columns are removed at the top level and the sub-MSs are
# checked afterwards.


import os.path as o
import sys
sys.path.append(o.abspath(o.dirname(sys.modules[__name__].__file__)))

from optparse import OptionParser
from pyrap.tables import table

from add_MS_column import check_subms_columns


PROTECTED = ['DATA','FLAG','FLAG_ROW','UVW','WEIGHT','SIGMA','TIME','ANTENNA1','ANTENNA2']


def main():

    parser = OptionParser(usage = '%prog [options] msname')
    parser.add_option('--colname', dest = 'colname', default = '', help = 'Name (or comma-separated list) of column(s) to remove')
    (options,args) = parser.parse_args()

    if len(args) != 1 or options.colname == '':
        print('Please specify --colname and a Measurement Set')
        sys.exit(1)

    msname = args[0].rstrip('/')
    cols = [col.strip() for col in options.colname.split(',') if col.strip() != '']

    refused = [col for col in cols if col in PROTECTED]
    if refused:
        print('Refusing to remove core column(s): '+','.join(refused))
        sys.exit(1)

    tt = table(msname,readonly=False,ack=False)
    present = [col for col in cols if col in tt.colnames()]
    for col in cols:
        if col not in present:
            print(col+' not in '+msname+', nothing to remove')
    if present:
        print('Removing '+','.join(present)+' from '+msname)
        tt.removecols(present)
    tt.done()

    leftover = check_subms_columns(msname,cols,present=False)
    if leftover:
        print('ERROR: column(s) still present in sub-MS after removing at top level:')
        for line in leftover:
            print('  '+line)
        sys.exit(1)


if __name__ == '__main__':

    main()
