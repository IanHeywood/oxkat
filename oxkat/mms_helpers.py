#!/usr/bin/env python
# ian.heywood@physics.ox.ac.uk

# Helpers for working with the multi-MS (MMS) that 1GC creates from the
# master MS. Pure Python with no dependencies, so that the same logic can be
# used by the setup scripts (stock Python) and by the CASA scripts (via
# execfile), which keeps the setup-time job list and the run-time MMS in step.


import json


def field_name_map(project_info):

    """ Return a dict mapping field names to field IDs (both strings) for
    the primary, secondaries and targets in project_info.
    """

    name_to_id = {}
    name_to_id[project_info['primary_name']] = str(project_info['primary_id'])
    for name, fid in zip(project_info['secondary_names'], project_info['secondary_ids']):
        name_to_id[name] = str(fid)
    for name, fid in zip(project_info['target_names'], project_info['target_ids']):
        name_to_id[name] = str(fid)
    return name_to_id


def parse_scans(pre_scans):

    """ Parse a CASA-style scan selection made of comma-separated integers
    and a~b ranges into a set of scan number strings.
    """

    scans = set()
    for token in pre_scans.split(','):
        token = token.strip()
        if token == '':
            continue
        if '~' in token:
            lo, hi = token.split('~')
            for scan in range(int(lo), int(hi)+1):
                scans.add(str(scan))
        elif token.isdigit():
            scans.add(str(int(token)))
        else:
            raise ValueError('Cannot parse scan selection "'+token+'" in PRE_SCANS, use integers and a~b ranges')
    return scans


def parse_fields(pre_fields, name_to_id):

    """ Parse a comma-separated list of field names and/or IDs into a set of
    field ID strings.
    """

    fields = set()
    known_ids = set(name_to_id.values())
    for token in pre_fields.split(','):
        token = token.strip()
        if token == '':
            continue
        if token in name_to_id:
            fields.add(name_to_id[token])
        elif token in known_ids:
            fields.add(token)
        else:
            raise ValueError('Field "'+token+'" in PRE_FIELDS is not a known primary, secondary or target name or ID')
    return fields


def select_scans(scan_list, field_list, name_to_id, pre_fields='', pre_scans=''):

    """ Return the list of (scan, field_id) string pairs, in scan order, that
    the working MMS will contain given the PRE_FIELDS and PRE_SCANS
    selections. scan_list and field_list are the master_scan_list and
    master_field_list entries from project_info.
    """

    # Accept comma-separated strings as written by earlier dev versions
    if isinstance(scan_list, str):
        scan_list = scan_list.split(',')
    if isinstance(field_list, str):
        field_list = field_list.split(',')

    if len(scan_list) != len(field_list):
        raise ValueError('master_scan_list and master_field_list have different lengths')

    fields = parse_fields(pre_fields, name_to_id) if pre_fields.strip() != '' else None
    scans = parse_scans(pre_scans) if pre_scans.strip() != '' else None

    selected = []
    for scan, field in zip(scan_list, field_list):
        scan = str(scan)
        field = str(field)
        if fields is not None and field not in fields:
            continue
        if scans is not None and scan not in scans:
            continue
        selected.append((scan, field))

    selected.sort(key=lambda pair: int(pair[0]))
    return selected


def field_scans(project_info, field_id, pre_fields='', pre_scans=''):

    """ Scan numbers (strings, in order) of one field after the PRE_FIELDS
    and PRE_SCANS selections, e.g. the scans that a target's MMS holds.
    """

    selected = select_scans(project_info['master_scan_list'],
                            project_info['master_field_list'],
                            field_name_map(project_info),
                            pre_fields, pre_scans)
    return [scan for (scan, field) in selected if field == str(field_id)]


def build_subms_map(mms_path, scans_in, expected=None):

    """ Build the scan -> sub-MS map of an MMS. scans_in(path) must return
    the scan numbers in one sub-MS (e.g. via CASA's tb tool). Prints a
    warning for any expected scan that isn't found.
    """

    import glob
    subms_map = {}
    for subms in sorted(glob.glob(mms_path.rstrip('/')+'/SUBMSS/*.ms')):
        for scan in scans_in(subms):
            subms_map[str(scan)] = subms
    if expected is not None:
        missing = [str(scan) for scan in expected if str(scan) not in subms_map]
        if missing:
            print('WARNING: scan(s) '+','.join(missing)+' expected in '+mms_path+' but not in any sub-MS')
    return subms_map


def subms_map_file(working_ms):

    """ Path of the JSON file that maps scan numbers to sub-MS paths """

    return working_ms.rstrip('/')+'.subms_map.json'


def read_subms_map(working_ms):

    with open(subms_map_file(working_ms)) as f:
        return json.load(f)


def write_subms_map(working_ms, subms_map):

    with open(subms_map_file(working_ms), 'w') as f:
        json.dump(subms_map, f, indent=2, sort_keys=True)
