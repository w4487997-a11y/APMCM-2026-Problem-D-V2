"""CLI runner for Q1 V2-08: Step 1 (pre-03 freeze & 02-only model fit) and Step 2 (one-shot 03 validation)."""

import argparse
import sys
from pathlib import Path

_REPO_ROOT = str(Path(__file__).resolve().parents[1])
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from threadpoolctl import threadpool_limits

from q1_v2.v2_08_pipeline import V2_08_OUT_DIR, prepare_v2_08, validate_v2_08


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--phase', choices=('prepare', 'validate'), required=True)
    parser.add_argument('--out-dir', type=Path, default=V2_08_OUT_DIR)
    parser.add_argument('--n-boot', type=int, default=1000)
    parser.add_argument('--overwrite', action='store_true')
    args = parser.parse_args()
    with threadpool_limits(limits=1):
        if args.phase == 'prepare':
            prepare_v2_08(out_dir=args.out_dir, allow_overwrite=args.overwrite)
        else:
            validate_v2_08(out_dir=args.out_dir, n_boot=args.n_boot)


if __name__ == '__main__':
    main()
