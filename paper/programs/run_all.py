"""Finite verification for 'Thermal stability of the explicit scale-eight quantum memory in three dimensions'.

Usage (Python 3.8 or later, standard library only):

    python -I -B run_all.py --source PATH/TO/2605.10943v1-source [--faults] [--log FILE]

--source  the arXiv source archive of BDLin version 1 (https://arxiv.org/src/2605.10943v1), as downloaded;
          its SHA-256 must be 6142872fd5b9025df813dcc740effea1b547e8496333a4ba9810dba35bb6419d (verified).
--faults  after the tests pass, plant 29 faults one at a time in fresh copies of the data and require each to be
          rejected.
--log     also write everything printed to FILE (UTF-8).

Exit status 0 means every test passed (and, with --faults, every planted fault was rejected)."""
import argparse
import os
import platform
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import source            # noqa: E402
import charts            # noqa: E402
import disks             # noqa: E402
import glued_cross       # noqa: E402
import tcharts           # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--source', required=True)
    ap.add_argument('--faults', action='store_true')
    ap.add_argument('--log', default=None)
    args = ap.parse_args()
    source.set_archive(args.source)
    t0 = time.time()
    charts.say('Python %s on %s' % (platform.python_version(), platform.system()))
    charts.say('source archive SHA-256 %s; t-charts.json SHA-256 %s' % (source.ARCHIVE_SHA256, tcharts.ATLAS_SHA256))
    status = 0
    try:
        m = charts.baseline()
        disks.baseline(m)
        glued_cross.baseline()
        tcharts.baseline(m)
        charts.say('ALL TESTS PASS')
    except charts.Reject as e:
        charts.say('TEST FAILED: %s' % e)
        status = 1
    if args.faults and status == 0:
        r1, f1, n1 = charts.faults()
        r2, n2 = disks.faults()
        r3, n3 = glued_cross.faults()
        r4, f4, n4 = tcharts.faults()
        total = n1 + n2 + n3 + n4
        rejected = r1 + r2 + r3 + r4
        charts.say('PLANTED FAULTS: %d/%d rejected by their target test (charts %d/%d, disks %d/%d, glued_cross %d/%d,'
                   ' tcharts %d/%d); charts and tcharts faults also rejected by the full set of tests: %d/%d, %d/%d'
                   % (rejected, total, r1, n1, r2, n2, r3, n3, r4, n4, f1, n1, f4, n4))
        if rejected != total or f1 != n1 or f4 != n4:
            status = 2
    charts.say('elapsed %.1f s, exit status %d' % (time.time() - t0, status))
    if args.log:
        with open(args.log, 'w', encoding='utf-8', newline='\n') as f:
            f.write('\n'.join(charts.LOG) + '\n')
    return status


if __name__ == '__main__':
    sys.exit(main())
