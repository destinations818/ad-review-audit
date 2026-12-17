"""Compare existing ad review rankings under an equal manual review budget."""

import argparse
import csv
import json
import sys
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from fractions import Fraction
from pathlib import Path


@dataclass(frozen=True)
class Ad:
    item_id: str
    reference: Fraction
    scores: tuple


def number(value):
    try:
        parsed = Decimal(value.strip())
    except InvalidOperation as error:
        raise ValueError("expected a decimal number") from error
    if not parsed.is_finite():
        raise ValueError("expected a finite number")
    return parsed


def vote_share(value):
    result = number(value)
    if not 0 <= result <= 1:
        raise ValueError("reference share must be from 0 to 1")
    return Fraction(result)


def read_ads(path, id_column, reference_columns, score_columns, numeric_ids):
    names = [id_column, *reference_columns, *score_columns]
    if len(set(names)) != len(names):
        raise ValueError("ID, reference, and score columns must be distinct")
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source, strict=True)
        headers = reader.fieldnames or []
        if len(headers) != len(set(headers)):
            raise ValueError("CSV column names must be unique")
        missing = set(names).difference(headers)
        if missing:
            raise ValueError("missing columns: " + ", ".join(sorted(missing)))
        ads = []
        seen_ids = set()
        for row in reader:
            try:
                if None in row or any(value is None for value in row.values()):
                    raise ValueError("row length does not match the header")
                item_id = row[id_column].strip()
                if not item_id:
                    raise ValueError("empty item ID")
                id_key = int(item_id) if numeric_ids else item_id
                if id_key in seen_ids:
                    raise ValueError("duplicate item ID")
                if len(reference_columns) == 1:
                    reference = vote_share(row[reference_columns[0]])
                else:
                    positive, total = (int(row[column]) for column in reference_columns)
                    if total < 1 or not 0 <= positive <= total:
                        raise ValueError("vote counts require 0 <= positive <= total and total >= 1")
                    reference = Fraction(positive, total)
                scores = tuple(number(row[column]) for column in score_columns)
            except ValueError as error:
                raise ValueError(f"CSV line {reader.line_num}: {error}") from error
            seen_ids.add(id_key)
            ads.append(Ad(item_id, reference, scores))
    if not ads:
        raise ValueError("CSV contains no items")
    return ads


def parse_rule(value):
    for sign in (">=", ">"):
        if value.startswith(sign):
            try:
                threshold = vote_share(value[len(sign):])
            except ValueError as error:
                raise argparse.ArgumentTypeError(str(error)) from error
            label = sign + value[len(sign):].strip()
            return label, sign, threshold
    raise argparse.ArgumentTypeError("use a rule such as '>=0.5' or '>0.5'")


def evaluate(ads, score_columns, budgets, rules, numeric_ids):
    by_id = sorted(ads, key=lambda ad: int(ad.item_id) if numeric_ids else ad.item_id)
    rankings = [
        (name, sorted(by_id, key=lambda ad: ad.scores[index], reverse=True), index)
        for index, name in enumerate(score_columns)
    ]
    results = []
    for label, sign, threshold in rules:
        positives = {
            ad.item_id for ad in ads
            if ad.reference > threshold or (sign == ">=" and ad.reference == threshold)
        }
        for budget in budgets:
            for name, ranked, index in rankings:
                cutoff = ranked[budget - 1].scores[index]
                above_count = above_hits = tied_count = tied_hits = selected_hits = 0
                for position, ad in enumerate(ranked):
                    score = ad.scores[index]
                    if score < cutoff:
                        break
                    meets_reference = ad.item_id in positives
                    if score > cutoff:
                        above_count += 1
                        above_hits += meets_reference
                    else:
                        tied_count += 1
                        tied_hits += meets_reference
                    if position < budget:
                        selected_hits += meets_reference
                slots = budget - above_count
                results.append({
                    "rule": label,
                    "ranking": name,
                    "budget": budget,
                    "reference_positives": len(positives),
                    "hits": selected_hits,
                    "queue_yield": selected_hits / budget,
                    "coverage": selected_hits / len(positives) if positives else None,
                    "tie_min_hits": above_hits + max(0, slots - (tied_count - tied_hits)),
                    "tie_max_hits": above_hits + min(slots, tied_hits),
                    "boundary_ties": tied_count,
                    "boundary_slots": slots,
                    "random_expected_hits": budget * len(positives) / len(ads),
                })
    return results


def markdown(report):
    def cell(value):
        return (
            value.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace("|", "&#124;").replace("\r", " ").replace("\n", " ")
        )

    lines = [
        "# Ad review audit",
        "",
        f"Items: {report['items']}  ",
        f"Reference: {cell(report['reference'])}  ",
        f"Score ties: ascending {report['tie_break']} item ID",
        "",
        "| Rule | Ranking | Budget | Reference positives | Hits | Yield | Coverage | Tie range | Random expected hits |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for result in report["results"]:
        coverage = result["coverage"]
        coverage_text = f"{coverage:.1%}" if coverage is not None else "—"
        lines.append(
            f"| {cell(result['rule'])} | {cell(result['ranking'])} | {result['budget']} | "
            f"{result['reference_positives']} | {result['hits']} | {result['queue_yield']:.1%} | "
            f"{coverage_text} | {result['tie_min_hits']}–{result['tie_max_hits']} | "
            f"{result['random_expected_hits']:.2f} |"
        )
    lines.extend([
        "",
        "Hits are reviewed items that meet the supplied reference rule.",
        "The tie range shows what can change when equal cutoff scores are reordered.",
    ])
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_path", type=Path)
    parser.add_argument("--id", default="item_id", metavar="COLUMN")
    parser.add_argument("--numeric-id", action="store_true")
    reference = parser.add_mutually_exclusive_group(required=True)
    reference.add_argument("--share-column", metavar="COLUMN")
    reference.add_argument("--vote-columns", nargs=2, metavar=("POSITIVE", "TOTAL"))
    parser.add_argument("--score", action="append", required=True, metavar="COLUMN",
                        help="Score column. Repeat to compare rankings. Higher scores go first.")
    parser.add_argument("--budget", action="append", type=int, required=True, metavar="K")
    parser.add_argument("--rule", action="append", type=parse_rule, required=True)
    parser.add_argument("--format", choices=("md", "json"), default="md", dest="output_format")
    args = parser.parse_args(argv)
    reference_columns = [args.share_column] if args.share_column is not None else args.vote_columns
    try:
        ads = read_ads(args.csv_path, args.id, reference_columns, args.score, args.numeric_id)
        if any(not 1 <= budget <= len(ads) for budget in args.budget):
            raise ValueError(f"every budget must be between 1 and {len(ads)}")
        results = evaluate(ads, args.score, args.budget, args.rule, args.numeric_id)
    except (OSError, ValueError, csv.Error) as error:
        parser.error(str(error))
    report = {
        "items": len(ads),
        "reference": " / ".join(reference_columns),
        "tie_break": "numeric" if args.numeric_id else "lexicographic",
        "results": results,
    }
    output = json.dumps(report, indent=2) if args.output_format == "json" else markdown(report)
    sys.stdout.write(output + "\n")


if __name__ == "__main__":
    main()
