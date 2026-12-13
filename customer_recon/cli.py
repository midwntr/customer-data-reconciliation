from __future__ import annotations

import argparse
import json
from pathlib import Path

from .models import result_to_dict
from .pipeline import ROOT, ReconciliationPipeline, write_outputs


def demo() -> None:
    pipeline = ReconciliationPipeline()
    result = pipeline.run(ROOT / "data" / "crm.csv", ROOT / "data" / "billing.csv")
    csv_path, json_path = write_outputs(result, ROOT / "demo_out")
    print(json.dumps(result_to_dict(result)["summary"], indent=2))
    print(f"wrote {csv_path}")
    print(f"wrote {json_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Customer data reconciliation")
    subparsers = parser.add_subparsers(dest="command", required=True)

    run_parser = subparsers.add_parser("run")
    run_parser.add_argument("--crm", type=Path, default=ROOT / "data" / "crm.csv")
    run_parser.add_argument(
        "--billing",
        type=Path,
        default=ROOT / "data" / "billing.csv",
    )
    run_parser.add_argument("--out", type=Path, default=ROOT / "out")

    subparsers.add_parser("demo")
    args = parser.parse_args()

    if args.command == "demo":
        demo()
        return

    result = ReconciliationPipeline().run(args.crm, args.billing)
    csv_path, json_path = write_outputs(result, args.out)
    print(json.dumps(result_to_dict(result)["summary"], indent=2))
    print(f"wrote {csv_path}")
    print(f"wrote {json_path}")


if __name__ == "__main__":
    main()
