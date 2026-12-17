"""Reproduce an Ad Integrity Evaluation Toolkit report from a clean checkout."""

import argparse
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen

from audit import main as run_audit


ROOT = Path(__file__).resolve().parent
STUDY_URL = (
    "https://raw.githubusercontent.com/eric-zeng/chi-bad-ads-data/"
    "9dd424e1ed4ec6a781d25f0d4a3ba97fbe3c3e40/data/opinion_label_dist_norm.csv"
)
STUDY_BLOB = "a554c1a00cf80117ac17ef364a2d833e0af9dd62"
MAX_STUDY_BYTES = 100_000


def run_public_study():
    with urlopen(STUDY_URL, timeout=30) as response:
        data = response.read(MAX_STUDY_BYTES + 1)
    if len(data) > MAX_STUDY_BYTES:
        raise ValueError("the public study file exceeds the expected size")
    blob_header = f"blob {len(data)}\0".encode("ascii")
    if hashlib.sha1(blob_header + data).hexdigest() != STUDY_BLOB:
        raise ValueError("the public study file does not match its pinned Git blob")

    with TemporaryDirectory() as directory:
        path = Path(directory) / "opinion_label_dist_norm.csv"
        path.write_bytes(data)
        run_audit([
            str(path), "--id", "ad_id", "--numeric-id", "--share-column", "deceptive",
            "--score", "clickbait", "--score", "manipulative",
            "--budget", "50", "--budget", "100",
            "--rule", ">=0.25", "--rule", ">=0.50", "--rule", ">0.50",
        ])
    print(
        "\nThis example uses aggregate ratings from the same survey for both rankings and "
        "the reference. Hits represent survey opinions about the ads."
    )
    print(
        "\nSource: [What Makes a “Bad” Ad?](https://doi.org/10.1145/3411764.3445459) "
        f"· [Pinned aggregate CSV]({STUDY_URL})"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--public-study", action="store_true",
                        help="Download and verify the aggregate CSV for the 500-ad case study")
    args = parser.parse_args()
    if args.public_study:
        try:
            run_public_study()
        except (OSError, ValueError) as error:
            parser.error(f"could not reproduce the public study: {error}")
        return

    run_audit([
        str(ROOT / "examples" / "synthetic.csv"),
        "--vote-columns", "votes_for_review", "votes_total",
        "--score", "current_score", "--score", "candidate_score",
        "--budget", "2", "--budget", "3", "--rule", ">=0.5", "--rule", ">0.5",
    ])
    print("\nThe worked example uses eight invented ads with four votes per ad.")
    print(
        "At a budget of three, the rankings have the same observed yield. "
        "The current ranking still has a wider range of possible hits because two different "
        "label outcomes occur among the tied scores."
    )


if __name__ == "__main__":
    main()
