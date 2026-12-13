"""Task 2: fetch student test scores from an API, compute averages, draw a bar chart.

    python task2_scores_api_chart.py                       # starts the local sample API and uses it
    python task2_scores_api_chart.py --url http://host/api/students

Expected JSON: {"students": [{"name": "Aarav", "scores": {"Math": 88, ...}}, ...]}
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
from statistics import fmean

import matplotlib

matplotlib.use("Agg")  # render to file, no display needed
import matplotlib.pyplot as plt
import requests

DEFAULT_OUT = Path(__file__).parent / "output" / "student_averages.png"
ACCENT, MUTED, INK, QUIET, AXIS = "#257de0", "#c2c2c2", "#191919", "#666666", "#c2c2c2"


@dataclass(frozen=True)
class Student:
    name: str
    scores: dict[str, float]

    @property
    def average(self) -> float:
        return fmean(self.scores.values())


@dataclass(frozen=True)
class Summary:
    students: list[Student]            # sorted by average, highest first
    subject_averages: dict[str, float]
    class_average: float               # mean of every recorded score


def fetch_students(url: str, timeout: float = 10.0) -> list[dict]:
    resp = requests.get(url, timeout=timeout)
    resp.raise_for_status()
    students = resp.json().get("students")
    if not isinstance(students, list):
        raise ValueError("Unexpected API response: no 'students' list")
    return students


def parse_students(raw: list[dict], max_score: float = 100) -> list[Student]:
    """Validate every record; a bad record stops the run instead of skewing the average."""
    out = []
    for i, rec in enumerate(raw):
        name, scores = (rec.get("name") or "").strip(), rec.get("scores") or {}
        if not name or not scores:
            raise ValueError(f"record {i}: needs a name and at least one score")
        for subject, value in scores.items():
            if not isinstance(value, (int, float)) or not 0 <= value <= max_score:
                raise ValueError(f"record {i} ({name}): {subject} score {value!r} is not in 0-{max_score:g}")
        out.append(Student(name, {s: float(v) for s, v in scores.items()}))
    return out


def summarize(students: list[Student]) -> Summary:
    if not students:
        raise ValueError("no students to summarize")
    subjects = sorted({s for st in students for s in st.scores})
    by_subject = {sub: fmean(st.scores[sub] for st in students if sub in st.scores) for sub in subjects}
    every_score = [v for st in students for v in st.scores.values()]
    return Summary(students=sorted(students, key=lambda st: st.average, reverse=True),
                   subject_averages=by_subject, class_average=fmean(every_score))


def plot_averages(summary: Summary, out: Path) -> Path:
    """One bar per student, the class average as a labelled reference line."""
    names = [st.name for st in summary.students]
    avgs = [st.average for st in summary.students]
    above = sum(a >= summary.class_average for a in avgs)

    fig, ax = plt.subplots(figsize=(10, 5.2), dpi=150)
    colors = [ACCENT if a >= summary.class_average else MUTED for a in avgs]
    bars = ax.bar(names, avgs, color=colors, width=0.62, zorder=2)
    for label in ax.bar_label(bars, labels=[f"{a:.1f}" for a in avgs], padding=3, fontsize=9, color=INK):
        label.set(zorder=4, bbox=dict(facecolor="white", edgecolor="none", pad=1))  # stays readable over the line

    ax.axhline(summary.class_average, color=INK, linestyle=(0, (4, 3)), linewidth=1.1, zorder=3)
    ax.text(len(names) - 0.5, summary.class_average + 1.5, f"Class average {summary.class_average:.1f}",
            ha="right", va="bottom", fontsize=9.5, color=INK, fontweight="bold")

    ax.set_ylim(0, 100)
    ax.set_yticks([])
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(AXIS)
    ax.tick_params(axis="x", colors=QUIET, labelsize=9.5, length=0)

    ax.text(0, 1.13, f"{above} of {len(avgs)} students score at or above the class average",
            transform=ax.transAxes, fontsize=13, fontweight="bold", color=INK)
    ax.text(0, 1.06, "Average test score per student, out of 100 (blue: at or above class average)",
            transform=ax.transAxes, fontsize=9.5, color=QUIET)
    fig.tight_layout()
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return out


def report(summary: Summary) -> None:
    print(f"\nClass average (all {sum(len(s.scores) for s in summary.students)} scores): "
          f"{summary.class_average:.2f}")
    print("Subject averages: " + ", ".join(f"{k} {v:.2f}" for k, v in summary.subject_averages.items()))
    print(f"\n{'Student':<10} {'Average':>7}  vs class")
    for st in summary.students:
        print(f"{st.name:<10} {st.average:>7.2f}  {st.average - summary.class_average:+.2f}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--url", help="scores API endpoint (default: start the local sample API)")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT, help="chart PNG path")
    args = parser.parse_args()

    server = None
    if not args.url:
        from mock_scores_api import start_server
        server, args.url = start_server()
    try:
        print(f"GET {args.url}")
        summary = summarize(parse_students(fetch_students(args.url)))
    finally:
        if server:
            server.shutdown()
    report(summary)
    print(f"\nChart saved to {plot_averages(summary, args.out)}")


if __name__ == "__main__":
    main()
