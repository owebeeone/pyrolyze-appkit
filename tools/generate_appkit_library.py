"""Generate fresh private A1 source staging using the core offline tooling."""

import argparse
from pathlib import Path

from pyrolyze_appkit._curated_generation import write_curated_library


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--staging-dir', type=Path, required=True)
    parser.add_argument('--maximum-kinds', type=int, default=2)
    args = parser.parse_args()
    paths = write_curated_library(args.staging_dir, maximum_kinds=args.maximum_kinds)
    print(f'Validated {len(paths)} A1 source artifacts in {args.staging_dir}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
