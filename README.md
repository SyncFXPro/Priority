# Priority

Prioritize tasks on an urgency–importance matrix, export reports, and spot trends with linear regression.

Each task is scored with a minimum and maximum for both urgency and importance. The tool plots every task at the average of those ranges and shows how much uncertainty you have in each rating.

## How it works

Every task is represented as a 2×2 matrix:

```
A_n = [[urgency_min, urgency_max],
       [importance_min, importance_max]]
```

From that matrix:

- **x (plot position)** = average urgency = `(urgency_min + urgency_max) / 2`
- **y (plot position)** = average importance = `(importance_min + importance_max) / 2`

Error bars on the chart show the min–max range you entered for each axis.

When you have at least two tasks, the tool also computes a **least-squares regression line** and **Pearson r** to show how strongly urgency and importance move together.

## Requirements

- Python 3.9+
- [matplotlib](https://matplotlib.org/)

```bash
pip install matplotlib
```

## Quick start

Run the interactive CLI from the project folder:

```bash
python main.py
```

On startup, tasks are loaded automatically from `priority_report.csv` if that file exists.

### Interactive commands

| Key | Action |
|-----|--------|
| `a` | Add a task (prompts for name and min/max scores) |
| `l` | List tasks from the CSV |
| `r` | Generate CSV, markdown report, and graph |
| `q` | Quit |

Adding a task appends one row to the CSV immediately, so your data survives restarts.

## Command-line usage

Generate reports from an existing CSV without opening the interactive menu:

```bash
python main.py --report-only --input path/to/tasks.csv --output-dir .
```

Load a specific input file in interactive mode:

```bash
python main.py --input path/to/tasks.csv
```

Write outputs to another folder:

```bash
python main.py --output-dir ./reports
```

## CSV format

The CSV must include these columns:

```csv
task,urgency_min,urgency_max,importance_min,importance_max
Example task,2,5,3,7
Another task,1,4,6,8
```

Rules:

- `task` must not be empty
- Each minimum must be less than or equal to its maximum
- Values are numeric (integers or decimals)

## Output files

Running **report** (`r`) or `--report-only` creates:

| File | Description |
|------|-------------|
| `priority_report.csv` | All tasks in the standard format |
| `priority_report.md` | Table of tasks, matrices, averages, and regression stats |
| `priority_graph.png` | Scatter plot with error bars, labels, and regression line |

The graph opens in your default image viewer (no Qt GUI required).

## Linear regression

Given task points `(x, y)` where `x` is average urgency and `y` is average importance:

**Pearson r** (correlation, from −1 to +1):

```
r = Σ(xᵢ − x̄)(yᵢ − ȳ) / √[Σ(xᵢ − x̄)² · Σ(yᵢ − ȳ)²]
```

**Best-fit line** (least squares):

```
y = mx + b

m = Σ(xᵢ − x̄)(yᵢ − ȳ) / Σ(xᵢ − x̄)²
b = ȳ − m·x̄
```

**r²** = r², the fraction of variance in importance explained by the linear trend.

These values appear on the graph, in the terminal after reporting, and in the markdown file.

## Project layout

```
Priority/
├── main.py                 # CLI, CSV I/O, plotting, regression
├── priority_report.csv     # Your task data (created/updated at runtime)
├── priority_report.md      # Generated report
└── priority_graph.png      # Generated chart
```

## License / credit



Math and idea by the author. Human-made tool for personal prioritization and reflection.

## to be added:

- MCP connection for your AI agent
- Scheduled Urgency and Importance change to your concurrent tasks.
