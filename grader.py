
import json
import re


def extract_json(response):
    """Extract a JSON object from a model response."""

    if not isinstance(response, str):
        raise ValueError("Response must be text.")

    text = response.strip()

    # Remove optional Markdown fences.
    text = re.sub(
        r"^```(?:json)?\s*",
        "",
        text,
        flags=re.IGNORECASE
    )
    text = re.sub(
        r"\s*```$",
        "",
        text
    )

    try:
        result = json.loads(text)

        if not isinstance(result, dict):
            raise ValueError(
                "Expected a JSON object."
            )

        return result

    except json.JSONDecodeError:
        pass

    # Fallback: locate a JSON object in surrounding text.
    decoder = json.JSONDecoder()

    for index, char in enumerate(text):
        if char == "{":
            try:
                result, _ = decoder.raw_decode(
                    text[index:]
                )

                if isinstance(result, dict):
                    return result

            except json.JSONDecodeError:
                continue

    raise ValueError("No valid JSON object found.")


def normalize(value):
    """
    Normalize strings and recursively compare JSON values.
    Numeric values and booleans retain their types.
    """

    if isinstance(value, str):
        return value.strip()

    if isinstance(value, list):
        return [normalize(v) for v in value]

    if isinstance(value, dict):
        return {
            k: normalize(v)
            for k, v in value.items()
        }

    return value


def grade_task(response, task):
    """
    Deterministic field-level grading.

    Every expected field receives an equal share
    of the task's available points.
    """

    expected = task["expected"]
    weight = float(task["weight"])

    result = {
        "task_id": task["id"],
        "category": task["category"],
        "difficulty": task["difficulty"],
        "weight": weight,
        "earned": 0.0,
        "possible": weight,
        "valid_json": False,
        "field_results": {},
        "errors": []
    }

    try:
        actual = extract_json(response)
        result["valid_json"] = True

    except ValueError as exc:
        result["errors"].append(str(exc))
        return result

    actual = normalize(actual)
    expected = normalize(expected)

    # Extra fields are reported but do not invalidate
    # otherwise correct expected fields.
    extra = sorted(
        set(actual.keys()) - set(expected.keys())
    )

    if extra:
        result["errors"].append(
            "Unexpected fields: " + ", ".join(extra)
        )

    points_per_field = weight / len(expected)

    for key, expected_value in expected.items():

        actual_value = actual.get(key, None)

        correct = (
            key in actual
            and type(actual_value) is type(expected_value)
            and actual_value == expected_value
        )

        result["field_results"][key] = {
            "expected": expected_value,
            "actual": actual_value,
            "correct": correct,
            "points": (
                points_per_field if correct else 0.0
            )
        }

        if correct:
            result["earned"] += points_per_field

    result["earned"] = round(result["earned"], 4)

    return result
