
import json
from src.grader import grade_task, extract_json


def make_task():
    return {
        "id": "TEST01",
        "category": "test",
        "difficulty": "easy",
        "weight": 10,
        "expected": {
            "classification": "ambiguous",
            "valid": True
        }
    }


def test_correct_answer():
    response = json.dumps({
        "classification": "ambiguous",
        "valid": True
    })

    result = grade_task(response, make_task())

    assert result["earned"] == 10


def test_partial_answer():
    response = json.dumps({
        "classification": "ambiguous",
        "valid": False
    })

    result = grade_task(response, make_task())

    assert result["earned"] == 5


def test_wrong_answer():
    response = json.dumps({
        "classification": "normal",
        "valid": False
    })

    result = grade_task(response, make_task())

    assert result["earned"] == 0


def test_malformed_json():
    result = grade_task(
        "This is not JSON",
        make_task()
    )

    assert result["earned"] == 0
    assert result["valid_json"] is False


def test_markdown_json():
    result = extract_json(
        '```json\n{"answer": true}\n```'
    )

    assert result == {"answer": True}


def test_boolean_is_not_integer():
    task = {
        "id": "TEST02",
        "category": "test",
        "difficulty": "easy",
        "weight": 10,
        "expected": {"value": True}
    }

    result = grade_task(
        '{"value": 1}',
        task
    )

    assert result["earned"] == 0


def test_extra_fields_do_not_add_points():
    task = make_task()

    result = grade_task(
        json.dumps({
            "classification": "ambiguous",
            "valid": True,
            "extra": "unexpected"
        }),
        task
    )

    assert result["earned"] == 10
    assert result["errors"]


def test_missing_field():
    result = grade_task(
        '{"classification": "ambiguous"}',
        make_task()
    )

    assert result["earned"] == 5

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo


NY = ZoneInfo("America/New_York")
UTC = timezone.utc


def test_spring_gap():
    dt = datetime(
        2024, 3, 10, 2, 30,
        tzinfo=NY
    )

    assert dt.utcoffset().total_seconds() == -18000

    converted = dt.astimezone(UTC)

    assert converted.isoformat() == (
        "2024-03-10T07:30:00+00:00"
    )

    assert converted.astimezone(NY).isoformat() == (
        "2024-03-10T03:30:00-04:00"
    )


def test_fall_fold():
    first = datetime(
        2024, 11, 3, 1, 30,
        tzinfo=NY,
        fold=0
    )

    second = datetime(
        2024, 11, 3, 1, 30,
        tzinfo=NY,
        fold=1
    )

    assert first.astimezone(UTC).hour == 5
    assert second.astimezone(UTC).hour == 6

    assert first == second

    assert abs(
        first.timestamp() - second.timestamp()
    ) == 3600


def test_wall_time_and_elapsed_time():
    start = datetime(
        2024, 3, 10, 1, 30,
        tzinfo=NY
    )

    end = datetime(
        2024, 3, 10, 3, 30,
        tzinfo=NY
    )

    wall_seconds = (
        end - start
    ).total_seconds()

    elapsed_seconds = (
        end.astimezone(UTC)
        - start.astimezone(UTC)
    ).total_seconds()

    assert wall_seconds == 7200
    assert elapsed_seconds == 3600


def test_add_day_across_dst():
    start = datetime(
        2024, 3, 9, 12, 0,
        tzinfo=NY
    )

    end = start + timedelta(days=1)

    assert end.isoformat() == (
        "2024-03-10T12:00:00-04:00"
    )

    elapsed = (
        end.astimezone(UTC)
        - start.astimezone(UTC)
    ).total_seconds()

    assert elapsed == 82800


def test_round_trip_validity():
    def is_valid_local_time(naive, zone):
        candidates = []

        for fold in (0, 1):
            aware = naive.replace(
                tzinfo=zone,
                fold=fold
            )

            round_trip = (
                aware.astimezone(UTC)
                .astimezone(zone)
            )

            if (
                round_trip.replace(tzinfo=None)
                == naive
            ):
                candidates.append(
                    aware.astimezone(UTC)
                )

        return {
            candidate.timestamp()
            for candidate in candidates
        }

    ambiguous = datetime(2024, 11, 3, 1, 30)
    nonexistent = datetime(2024, 3, 10, 2, 30)

    assert len(
        is_valid_local_time(ambiguous, NY)
    ) == 2

    assert len(
        is_valid_local_time(nonexistent, NY)
    ) == 0


def test_conversion_vs_replacement():
    original = datetime(
        2024, 7, 1, 12, 0,
        tzinfo=UTC
    )

    converted = original.astimezone(NY)
    replaced = original.replace(tzinfo=NY)

    assert converted.isoformat() == (
        "2024-07-01T08:00:00-04:00"
    )

    assert replaced.isoformat() == (
        "2024-07-01T12:00:00-04:00"
    )

    assert converted.timestamp() == original.timestamp()
    assert replaced.timestamp() != original.timestamp()


def test_dataset_has_ten_tasks():
    path = (
        Path(__file__).resolve().parent.parent
        / "data"
        / "tasks.json"
    )

    with open(path, encoding="utf-8") as file:
        dataset = json.load(file)

    assert len(dataset["tasks"]) == 10
    assert len({
        task["id"] for task in dataset["tasks"]
    }) == 10
