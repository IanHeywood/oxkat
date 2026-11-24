#!/usr/bin/env python
# ian.heywood@physics.ox.ac.uk

# Print the sub-MS paths that hold the given scans of the working MMS, using
# the scan map written when the MMS was created. Called at run time by the
# per-scan jobs, so that they don't depend on CASA's sub-MS numbering.
#
# Usage: python3 oxkat/find_subms.py <working_ms> <scan>[,<scan>...]
#
# Exits non-zero if the map is missing or any scan is not in it.


import os.path as o
import sys
sys.path.append(o.abspath(o.join(o.dirname(sys.modules[__name__].__file__), "..")))

from oxkat import mms_helpers as mms


def main():

    if len(sys.argv) != 3:
        sys.stderr.write('Usage: find_subms.py <working_ms> <scan>[,<scan>...]\n')
        sys.exit(2)

    working_ms = sys.argv[1]
    scans = [s.strip() for s in sys.argv[2].split(',') if s.strip() != '']

    try:
        subms_map = mms.read_subms_map(working_ms)
    except (OSError, ValueError) as err:
        sys.stderr.write('Could not read sub-MS map '+mms.subms_map_file(working_ms)+': '+str(err)+'\n')
        sys.exit(1)

    missing = [s for s in scans if s not in subms_map]
    if missing:
        sys.stderr.write('Scan(s) '+','.join(missing)+' not found in '+mms.subms_map_file(working_ms)+'\n')
        sys.exit(1)

    # Several scans may share a sub-MS, only list each one once
    paths = []
    for s in scans:
        if subms_map[s] not in paths:
            paths.append(subms_map[s])
    print(' '.join(paths))


if __name__ == "__main__":
    main()
