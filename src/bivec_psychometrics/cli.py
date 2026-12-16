"""
bivec_psychometrics.cli — Command-line batch scorer (`bivec-score`).
"""
from __future__ import annotations

import argparse
import sys

from .bf_es import score_bf_es_csv
from .phq_gad import score_phq_gad_csv


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="bivec-score",
        description="BIVEC Open Lab deterministic CSV batch scorer (BF-ES & PHQ-9/PHQ-8/GAD-7/PHQ-ADS).",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_bf = sub.add_parser("bf-es", help="Score Big Five BF-ES CSV (columns i1..i120, scale 1-5)")
    p_bf.add_argument("input_csv", help="Input CSV path")
    p_bf.add_argument("output_csv", help="Output scored CSV path")
    p_bf.add_argument("--baremo", choices=["general", "varones", "mujeres"], default="general")

    p_phq = sub.add_parser("phq-gad", help="Score PHQ-9/PHQ-8/GAD-7/PHQ-ADS CSV (PHQ1..PHQ9, GAD1..GAD7, scale 0-3)")
    p_phq.add_argument("input_csv", help="Input CSV path")
    p_phq.add_argument("output_csv", help="Output scored CSV path")
    p_phq.add_argument("--stratum-phq", default="CALI_UNIV_selfreport")
    p_phq.add_argument("--stratum-gad", default="CALI_UNIV_selfreport")

    args = parser.parse_args(argv)
    try:
        if args.cmd == "bf-es":
            n = score_bf_es_csv(args.input_csv, args.output_csv, baremo=args.baremo)
            print(f"OK: {n} BF-ES protocol(s) scored ({args.baremo}) -> {args.output_csv}")
            return 0
        if args.cmd == "phq-gad":
            n = score_phq_gad_csv(
                args.input_csv,
                args.output_csv,
                stratum_phq=args.stratum_phq,
                stratum_gad=args.stratum_gad,
            )
            print(f"OK: {n} PHQ/GAD protocol(s) scored -> {args.output_csv}")
            return 0
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
