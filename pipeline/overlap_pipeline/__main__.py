"""Command line entry point: python -m overlap_pipeline <job>."""

import argparse
import sys

JOBS = ("nav", "holdings")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="overlap_pipeline")
    parser.add_argument(
        "job", choices=JOBS, help="nav: daily NAV refresh; holdings: monthly ingest"
    )
    args = parser.parse_args(argv)
    # Jobs are implemented in later milestones (NAV in M1, holdings in M3).
    print(f"Job '{args.job}' is not implemented yet.", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
