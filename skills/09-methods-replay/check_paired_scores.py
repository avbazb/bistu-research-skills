"""Evaluate a strict lower-count rule with a candidate score for each calibration sample."""

import argparse
from fractions import Fraction
import json
from pathlib import Path


def evaluate(data):
    pairs = [(Fraction(pair["calibration"]), Fraction(pair["candidate"])) for pair in data["pairs"]]
    if not pairs:
        raise ValueError("supply paired scores from the same fitted model for each comparison")
    maximum = Fraction(data["count_below"])
    lower = sum(calibration < candidate for calibration, candidate in pairs)
    ties = sum(calibration == candidate for calibration, candidate in pairs)
    return {
        "pairs": len(pairs),
        "calibration_lower_than_candidate": lower,
        "ties": ties,
        "candidate_lower_than_calibration": len(pairs) - lower - ties,
        "count_below": str(maximum),
        "accepted": lower < maximum,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    args = parser.parse_args()
    data = json.loads(args.input.read_text(encoding="utf-8-sig"), parse_float=Fraction)
    print(json.dumps(evaluate(data), indent=2))


if __name__ == "__main__":
    main()
