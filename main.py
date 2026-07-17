#!/usr/bin/env python3
"""Plot tasks by average urgency and importance.

Each task is represented by the 2x2 matrix

    A_n = [[urgency_min, urgency_max],
           [importance_min, importance_max]]

and plotted at x = mean urgency, y = mean importance.
"""

from __future__ import annotations
import argparse
import csv
import os
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


CSV_FIELDS = (
    "task",
    "urgency_min",
    "urgency_max",
    "importance_min",
    "importance_max",
)


@dataclass(frozen=True)
class PriorityItem:
    task: str
    urgency_min: float
    urgency_max: float
    importance_min: float
    importance_max: float

    def __post_init__(self) -> None:
        if not self.task.strip():
            raise ValueError("Task name cannot be empty.")
        if self.urgency_min > self.urgency_max:
            raise ValueError("Minimum urgency cannot exceed maximum urgency.")
        if self.importance_min > self.importance_max:
            raise ValueError("Minimum importance cannot exceed maximum importance.")

    @property
    def matrix(self) -> tuple[tuple[float, float], tuple[float, float]]:
        return (
            (self.urgency_min, self.urgency_max),
            (self.importance_min, self.importance_max),
        )

    @property
    def average_urgency(self) -> float:
        return sum(self.matrix[0]) / 2

    @property
    def average_importance(self) -> float:
        return sum(self.matrix[1]) / 2


@dataclass(frozen=True)
class LinearRegression:
    slope: float
    intercept: float
    pearson_r: float

    @property
    def r_squared(self) -> float:
        return self.pearson_r**2

    def y_at(self, x: float) -> float:
        return self.slope * x + self.intercept


def compute_linear_regression(x: list[float], y: list[float]) -> LinearRegression | None:
    """Least-squares line and Pearson r.

    r = sum((x - x_mean)(y - y_mean)) / sqrt(sum((x - x_mean)^2) * sum((y - y_mean)^2))
    """
    if len(x) != len(y) or len(x) < 2:
        return None

    x_mean = sum(x) / len(x)
    y_mean = sum(y) / len(y)
    x_dev = [value - x_mean for value in x]
    y_dev = [value - y_mean for value in y]
    ss_xx = sum(delta * delta for delta in x_dev)
    ss_yy = sum(delta * delta for delta in y_dev)
    ss_xy = sum(xd * yd for xd, yd in zip(x_dev, y_dev))

    if ss_xx == 0 or ss_yy == 0:
        return None

    pearson_r = ss_xy / (ss_xx * ss_yy) ** 0.5
    slope = ss_xy / ss_xx
    intercept = y_mean - slope * x_mean
    return LinearRegression(slope=slope, intercept=intercept, pearson_r=pearson_r)


def ask_number(prompt: str) -> float:
    while True:
        try:
            return float(input(prompt).strip())
        except ValueError:
            print("Enter a real number, for example 2 or 7.5.")


def ask_item() -> PriorityItem:
    while True:
        task = input("What do you want to do? ").strip()
        urgency_min = ask_number("How urgent is it at least? ")
        urgency_max = ask_number("How urgent is it at most? ")
        importance_min = ask_number("How important is it at least? ")
        importance_max = ask_number("How important is it at most? ")
        try:
            return PriorityItem(
                task,
                urgency_min,
                urgency_max,
                importance_min,
                importance_max,
            )
        except ValueError as error:
            print(f"Invalid item: {error} Please enter it again.")
            


def load_csv(path: Path) -> list[PriorityItem]:
    items: list[PriorityItem] = []
    with path.open(newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        missing = set(CSV_FIELDS) - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"Missing CSV columns: {', '.join(sorted(missing))}")

        for line_number, row in enumerate(reader, start=2):
            if not any((row.get(field) or "").strip() for field in CSV_FIELDS):
                continue
            try:
                items.append(
                    PriorityItem(
                        task=row["task"].strip(),
                        urgency_min=float(row["urgency_min"]),
                        urgency_max=float(row["urgency_max"]),
                        importance_min=float(row["importance_min"]),
                        importance_max=float(row["importance_max"]),
                    )
                )
            except (TypeError, ValueError) as error:
                raise ValueError(f"Invalid data on CSV line {line_number}: {error}") from error
    return items


def append_item_csv(item: PriorityItem, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    write_header = not path.exists() or path.stat().st_size == 0
    with path.open("a", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=CSV_FIELDS)
        if write_header:
            writer.writeheader()
        writer.writerow(
            {
                "task": item.task,
                "urgency_min": item.urgency_min,
                "urgency_max": item.urgency_max,
                "importance_min": item.importance_min,
                "importance_max": item.importance_max,
            }
        )


def save_csv(items: list[PriorityItem], path: Path) -> None:
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=CSV_FIELDS)
        writer.writeheader()
        for item in items:
            writer.writerow(
                {
                    "task": item.task,
                    "urgency_min": item.urgency_min,
                    "urgency_max": item.urgency_max,
                    "importance_min": item.importance_min,
                    "importance_max": item.importance_max,
                }
            )


def save_markdown_report(items: list[PriorityItem], path: Path) -> None:
    lines = [
        "# Urgency and Importance Report",
        "",
        "Each point is the row-wise average of `A_n = [[urgency_min, urgency_max], [importance_min, importance_max]]`.",
        "",
        "| Task | Matrix A_n | Average urgency (x) | Average importance (y) |",
        "|---|---:|---:|---:|",
    ]
    for item in items:
        matrix = (
            f"[[{item.urgency_min:g}, {item.urgency_max:g}], "
            f"[{item.importance_min:g}, {item.importance_max:g}]]"
        )
        safe_task = item.task.replace("|", "\\|")
        lines.append(
            f"| {safe_task} | `{matrix}` | {item.average_urgency:g} | "
            f"{item.average_importance:g} |"
        )

    x = [item.average_urgency for item in items]
    y = [item.average_importance for item in items]
    regression = compute_linear_regression(x, y)
    if regression is not None:
        lines.extend(
            [
                "",
                "## Linear regression (urgency → importance)",
                "",
                "Pearson **r** measures how strongly urgency and importance move together (-1 to +1).",
                "",
                f"- Pearson r: `{regression.pearson_r:.4g}`",
                f"- r²: `{regression.r_squared:.4g}`",
                f"- Best-fit line: `importance = {regression.slope:.4g} * urgency + {regression.intercept:.4g}`",
            ]
        )

    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def open_image(path: Path) -> None:
    if os.name == "nt":
        os.startfile(path)
    elif sys.platform == "darwin":
        subprocess.run(["open", str(path)], check=False)
    else:
        subprocess.run(["xdg-open", str(path)], check=False)


def plot_items(items: list[PriorityItem], path: Path, show: bool = True) -> LinearRegression | None:
    if not items:
        raise ValueError("Add at least one task before plotting.")

    figure, axis = plt.subplots(figsize=(10, 7))
    x = [item.average_urgency for item in items]
    y = [item.average_importance for item in items]
    x_error = [
        [item.average_urgency - item.urgency_min for item in items],
        [item.urgency_max - item.average_urgency for item in items],
    ]
    y_error = [
        [item.average_importance - item.importance_min for item in items],
        [item.importance_max - item.average_importance for item in items],
    ]

    axis.errorbar(
        x,
        y,
        xerr=x_error,
        yerr=y_error,
        fmt="o",
        markersize=8,
        capsize=4,
        color="#2563eb",
        ecolor="#93c5fd",
        label="Tasks",
    )
    for item in items:
        axis.annotate(
            item.task,
            (item.average_urgency, item.average_importance),
            xytext=(7, 7),
            textcoords="offset points",
        )

    regression = compute_linear_regression(x, y)
    if regression is not None:
        x_min = min(x)
        x_max = max(x)
        x_line = [x_min, x_max]
        y_line = [regression.y_at(value) for value in x_line]
        axis.plot(
            x_line,
            y_line,
            color="#dc2626",
            linestyle="--",
            linewidth=2,
            label=(
                f"y = {regression.slope:.2g}x + {regression.intercept:.2g}  "
                f"(r = {regression.pearson_r:.3f})"
            ),
        )
        axis.text(
            0.03,
            0.97,
            (
                f"Pearson r = {regression.pearson_r:.3f}\n"
                f"r² = {regression.r_squared:.3f}\n"
                f"y = {regression.slope:.3g}x + {regression.intercept:.3g}"
            ),
            transform=axis.transAxes,
            va="top",
            ha="left",
            bbox={"facecolor": "white", "edgecolor": "#d1d5db", "alpha": 0.9, "pad": 6},
        )

    axis.set_xlabel("Urgency, average of minimum and maximum")
    axis.set_ylabel("Importance, average of minimum and maximum")
    axis.set_title("Task Priority Matrix")
    axis.grid(True, alpha=0.25)
    if regression is not None:
        axis.legend(loc="lower right")
    figure.tight_layout()
    figure.savefig(path, dpi=180)
    if show:
        open_image(path)
    plt.close(figure)
    return regression


def write_report_bundle(items: list[PriorityItem], output_dir: Path, show: bool) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    csv_path = output_dir / "priority_report.csv"

    report_items = items
    if not report_items and csv_path.exists():
        report_items = load_csv(csv_path)

    markdown_path = output_dir / "priority_report.md"
    graph_path = output_dir / "priority_graph.png"
    save_csv(report_items, csv_path)
    save_markdown_report(report_items, markdown_path)
    regression = plot_items(report_items, graph_path, show=show)
    print(f"Saved {csv_path}, {markdown_path}, and {graph_path}")
    if regression is not None:
        print(
            f"Linear fit: importance = {regression.slope:.4g} * urgency + {regression.intercept:.4g}"
        )
        print(f"Pearson r = {regression.pearson_r:.4g}, r² = {regression.r_squared:.4g}")
    elif len(report_items) >= 2:
        print("Linear regression unavailable: urgency or importance has no spread.")


def interactive(items: list[PriorityItem], output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    while True:
        action = input("\nChoose: [a]dd task, [r]eport and graph, [l]ist, [q]uit: ").strip().lower()
        if action in {"a", "add"}:
            item = ask_item()
            items.append(item)
            csv_path = output_dir / "priority_report.csv"
            for file in os.listdir(output_dir):
                if file.endswith(".csv"):
                    csv_path = output_dir / file
                    break
            append_item_csv(item, csv_path)
            print(f"Added {item.task}: x={item.average_urgency:g}, y={item.average_importance:g}")
        elif action in {"r", "report"}:
            try:
                write_report_bundle(items, output_dir, show=True)
            except ValueError as error:
                print(error)
        elif action in {"l", "list"}:
            listed = False
            for file in os.listdir(output_dir):
                if file.endswith(".csv"):
                    csv_path = output_dir / file
                    try:
                        file_items = load_csv(csv_path)
                    except ValueError as error:
                        print(error)
                        break
                    if not file_items:
                        print("No tasks yet.")
                    else:
                        for row in file_items:
                            print(
                                f"{row.task}: average_urgency={row.average_urgency:g}, "
                                f"average_importance={row.average_importance:g}"
                            )
                    listed = True
                    break
            if not listed:
                print("No tasks yet.")
        elif action in {"q", "quit"}:
            return
        else:
            print("Choose a, r, l, or q.")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, help="CSV file using the supplied template")
    parser.add_argument("--output-dir", type=Path, default=Path("."))
    parser.add_argument(
        "--report-only",
        action="store_true",
        help="Create reports from --input without interactive questions or a GUI window",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    default_csv = args.output_dir / "priority_report.csv"
    if args.input:
        items = load_csv(args.input)
    elif default_csv.exists():
        items = load_csv(default_csv)
    else:
        items = []
    if args.report_only:
        if not args.input:
            raise SystemExit("--report-only requires --input")
        write_report_bundle(items, args.output_dir, show=False)
    else:
        interactive(items, args.output_dir)


if __name__ == "__main__":
    main()