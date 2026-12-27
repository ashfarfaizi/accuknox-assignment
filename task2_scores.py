"""Task 2: fetch student scores, calculate averages, draw a bar chart.

Expected JSON: [{"student": "Asha", "subject": "Math", "score": 88}, ...]

    python mock_api.py          # in another terminal
    python task2_scores.py
"""
import argparse
import math
import sys
from collections import defaultdict
from statistics import mean

import matplotlib
matplotlib.use("Agg")  # works without a display
import matplotlib.pyplot as plt

from http_client import APIError, get_json


def clean_scores(payload):
    """Return (valid rows, number of rejected rows). Valid scores are 0-100."""
    if not isinstance(payload, list):
        raise APIError("Unexpected response: expected a list of scores")
    rows = []
    for record in payload:
        try:
            student = str(record["student"]).strip()
            score = float(record["score"])
        except (KeyError, TypeError, ValueError):
            continue
        if student and math.isfinite(score) and 0 <= score <= 100:
            rows.append((student, score))
    return rows, len(payload) - len(rows)


def averages(rows):
    """Return ({student: average}, average of all individual scores)."""
    if not rows:
        raise ValueError("No valid scores to average")
    grouped = defaultdict(list)
    for student, score in rows:
        grouped[student].append(score)
    return ({name: mean(scores) for name, scores in grouped.items()},
            mean(score for _, score in rows))


def draw_chart(per_student, overall, path):
    ranked = sorted(per_student.items(), key=lambda item: -item[1])
    names, values = zip(*ranked)
    fig, ax = plt.subplots(figsize=(8, 4.5))
    bars = ax.bar(names, values, color="#2f6690", width=0.6)
    ax.bar_label(bars, fmt="%.1f", label_type="edge", padding=-16,
                 color="white", fontweight="bold")
    ax.axhline(overall, color="#c8553d", linestyle="--",
               label=f"Overall average: {overall:.1f}")
    ax.set(title="Average test score by student",
           ylabel="Average score (out of 100)", ylim=(0, 100))
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(loc="lower right", bbox_to_anchor=(1, 1), frameon=False)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description="Student score averages")
    parser.add_argument("--url", default="http://127.0.0.1:8000/scores")
    parser.add_argument("--out", default="output/scores.png")
    args = parser.parse_args()
    try:
        rows, rejected = clean_scores(get_json(args.url))
        per_student, overall = averages(rows)
        draw_chart(per_student, overall, args.out)
    except (APIError, ValueError, OSError) as exc:
        sys.exit(f"Error: {exc}")
    for name, value in sorted(per_student.items(), key=lambda i: -i[1]):
        print(f"{name:<10} {value:6.2f}")
    print(f"{'Overall':<10} {overall:6.2f}")
    print(f"{len(rows)} scores used, {rejected} rejected. Chart: {args.out}")


if __name__ == "__main__":
    main()
