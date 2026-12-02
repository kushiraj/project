
import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path


def generate_report(summary_path):

    with open(summary_path, encoding="utf-8") as file:
        summary = json.load(file)

    rows = []
    category_stats = defaultdict(
        lambda: {"earned": 0.0, "possible": 0.0}
    )

    for model, data in summary["models"].items():

        for run in data["results"]:

            if run["status"] != "completed":
                continue

            score = run["score"]

            rows.append({
                "model": model,
                "task_id": run["task_id"],
                "category": score["category"],
                "difficulty": score["difficulty"],
                "earned": score["earned"],
                "possible": score["possible"],
                "percentage": round(
                    100 * score["earned"]
                    / score["possible"],
                    2
                )
            })

            category_stats[
                score["category"]
            ]["earned"] += score["earned"]

            category_stats[
                score["category"]
            ]["possible"] += score["possible"]

    output = Path(summary_path).with_suffix(".csv")

    with open(
        output, "w", newline="", encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=[
                "model",
                "task_id",
                "category",
                "difficulty",
                "earned",
                "possible",
                "percentage"
            ]
        )

        writer.writeheader()
        writer.writerows(rows)

    print("\nCATEGORY PERFORMANCE")

    for category, stats in sorted(
        category_stats.items()
    ):

        percentage = (
            100 * stats["earned"]
            / stats["possible"]
            if stats["possible"] else 0
        )

        print(
            f"{category}: {percentage:.2f}%"
        )

    print(f"\nCSV report saved: {output}")


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "summary",
        help="Path to summary JSON."
    )

    args = parser.parse_args()

    generate_report(args.summary)
