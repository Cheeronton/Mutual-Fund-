"""Command line entry point: python -m overlap_pipeline <job>."""

import argparse
import sys
from pathlib import Path

from overlap_api.config import get_settings
from overlap_api.db.session import get_sessionmaker

from overlap_pipeline.http import PoliteClient, SourceUnavailable
from overlap_pipeline.jobs import scheme_master
from overlap_pipeline.sources.mfapi import MfapiClient

ROOT = Path(__file__).resolve().parents[2]
PIPELINE = ROOT / "pipeline"


def _schemes(args: argparse.Namespace) -> int:
    settings = get_settings()
    http = PoliteClient(user_agent=settings.source_user_agent, min_interval_s=1 / args.rate)
    client = MfapiClient(
        http, base_url=settings.mfapi_base_url, cache_dir=PIPELINE / "cache" / "mfapi"
    )
    try:
        with get_sessionmaker()() as session:
            summary = scheme_master.run(
                session,
                client,
                overrides=scheme_master.Overrides.load(
                    PIPELINE / "mappings" / "plan_overrides.yaml"
                ),
                max_meta=args.max_meta,
                report_path=ROOT / "docs" / "scheme_mapping_report.md",
                progress=True,
            )
    except (SourceUnavailable, scheme_master.ListRejected) as e:
        print(f"STOPPED: {e}", file=sys.stderr)
        return 1
    finally:
        http.close()
    for k, v in summary.__dict__.items():
        print(f"{k.replace('_', ' '):>16}: {v:,}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="overlap_pipeline")
    sub = parser.add_subparsers(dest="job", required=True)
    s = sub.add_parser("schemes", help="daily scheme list, metadata and NAV refresh from mfapi.in")
    s.add_argument("--max-meta", type=int, default=None, help="cap metadata lookups this run")
    s.add_argument("--rate", type=float, default=2.0, help="requests per second (default 2)")
    sub.add_parser("holdings", help="monthly holdings ingest (M3)")
    args = parser.parse_args(argv)
    if args.job == "schemes":
        return _schemes(args)
    print(f"Job '{args.job}' is not implemented yet.", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
