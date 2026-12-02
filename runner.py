
import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from src.config import Config
from src.client import AuthenticationError, ModelClient
from src.grader import grade_task

ROOT = Path(__file__).resolve().parent.parent
DATASET = ROOT / "data" / "tasks.json"
RESULTS = ROOT / "results"


def load_tasks():
    with open(DATASET, encoding="utf-8") as file:
        dataset = json.load(file)

    if not dataset.get("tasks"):
        raise ValueError("Dataset has no tasks.")

    ids = [task["id"] for task in dataset["tasks"]]

    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate task IDs.")

    for task in dataset["tasks"]:
        if not task.get("expected"):
            raise ValueError(
                f"Missing expected output: {task['id']}"
            )

        if task["weight"] <= 0:
            raise ValueError("Invalid task weight.")

    return dataset


def save_record(path, record):
    with open(path, "a", encoding="utf-8") as file:
        file.write(
            json.dumps(record, ensure_ascii=False)
            + "\n"
        )


def run_evaluation(models=None, runs_override=None):

    config = Config.load()
    client = ModelClient(config)
    dataset = load_tasks()

    models = models or config.models
    runs = runs_override or config.runs_per_task

    if runs < 1:
        raise ValueError("Runs must be positive.")

    RESULTS.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now(
        timezone.utc
    ).strftime("%Y%m%dT%H%M%SZ")

    output_file = (
        RESULTS / f"raw_{timestamp}.jsonl"
    )

    summary = {
        "benchmark": dataset["benchmark"],
        "version": dataset["version"],
        "run_timestamp_utc": timestamp,
        "temperature": config.temperature,
        "max_tokens": config.max_tokens,
        "runs_per_task": runs,
        "models": {}
    }

    for model in models:

        print(f"\nEvaluating model: {model}")

        model_results = []

        for task in dataset["tasks"]:

            for run_number in range(1, runs + 1):

                print(
                    f"  {task['id']} "
                    f"run {run_number}/{runs}"
                )

                base_record = {
                    "benchmark": dataset["benchmark"],
                    "benchmark_version": dataset["version"],
                    "model": model,
                    "task_id": task["id"],
                    "run_number": run_number,
                    "prompt": task["prompt"],
                    "expected": task["expected"],
                    "temperature": config.temperature,
                    "max_tokens": config.max_tokens
                }

                try:
                    required_fields = {
                        key: (
                            "array" if isinstance(value, list)
                            else "boolean" if isinstance(value, bool)
                            else "number" if isinstance(value, (int, float))
                            else "string" if isinstance(value, str)
                            else "object"
                        )
                        for key, value in task["expected"].items()
                    }

                    model_prompt = (
                        task["prompt"]
                        + "\n\nRequired JSON fields and types:\n"
                        + json.dumps(required_fields, indent=2)
                        + "\nReturn all required fields. "
                        "Do not omit any field."
                    )

                    generated = client.generate(
                        model,
                        model_prompt
                    )


                    raw_response = generated["content"]

                    grade = grade_task(
                        raw_response,
                        task
                    )

                    record = {
                        **base_record,
                        "raw_response": raw_response,
                        "usage": generated["usage"],
                        "model_returned": (
                            generated["model_returned"]
                        ),
                        "score": grade,
                        "status": "completed"
                    }

                    model_results.append(record)

                    print(
                        f"    Score: "
                        f"{grade['earned']:.2f}/"
                        f"{grade['possible']:.2f}"
                    )

                except AuthenticationError:
                    raise

                except Exception as exc:

                    record = {
                        **base_record,
                        "raw_response": None,
                        "score": None,
                        "status": "error",
                        "error": str(exc)
                    }

                    model_results.append(record)

                    print(f"    ERROR: {exc}")

                save_record(output_file, record)

        valid_results = [
            r for r in model_results
            if r["status"] == "completed"
        ]

        earned = sum(
            r["score"]["earned"]
            for r in valid_results
        )

        possible = sum(
            r["score"]["possible"]
            for r in valid_results
        )

        summary["models"][model] = {
            "earned": earned,
            "possible": possible,
            "score_percent": (
                round(100 * earned / possible, 2)
                if possible else None
            ),
            "completed_runs": len(valid_results),
            "failed_runs": len(model_results)
                - len(valid_results),
            "results": model_results
        }

    summary_file = (
        RESULTS / f"summary_{timestamp}.json"
    )

    with open(
        summary_file, "w", encoding="utf-8"
    ) as file:
        json.dump(
            summary,
            file,
            indent=2,
            ensure_ascii=False
        )

    print("\n========== FINAL RESULTS ==========")

    for model, data in summary["models"].items():

        print(
            f"{model}: "
            f"{data['score_percent']}%"
        )

    print(f"\nRaw outputs: {output_file}")
    print(f"Summary: {summary_file}")

    return summary


if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="Run ChronoTrap benchmark."
    )

    parser.add_argument(
        "--models",
        nargs="+",
        help="Model IDs to evaluate."
    )

    parser.add_argument(
        "--runs",
        type=int,
        help="Override runs per task."
    )

    args = parser.parse_args()

    try:
        run_evaluation(
            models=args.models,
            runs_override=args.runs
        )

    except Exception as exc:
        print(f"Evaluation failed: {exc}")
        sys.exit(1)
