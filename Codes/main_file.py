"""
This is the first file.

The following code is used to calculate the optimised weights for the forecasting model using linear programming.
The csv file created from this code will be used to generate the forecast for the next month.

Input CSV:
- prev_month_forecast.csv (must contain: sap_forecast, sop_orders_received, actual_produced)

Output CSV:
- calculated_weights.csv (alpha and beta)
"""
from pathlib import Path
import argparse
import csv

# Friendly dependency checks
try:
    import pandas as pd
except ModuleNotFoundError as e:
    raise SystemExit(
        "pandas is not installed for this Python interpreter.\n"
        "Fix: run `python -m pip install pandas` (preferably inside your venv)."
    ) from e

try:
    from pulp import LpProblem, LpVariable, lpSum, LpMinimize
except ModuleNotFoundError as e:
    raise SystemExit(
        "PuLP is not installed.\n"
        "Fix: run `python -m pip install pulp`."
    ) from e


def _default_paths():
    """Return default input/output paths relative to the project root.

    Assumes this file lives in `.../Codes/one_calc_weights.py` and CSVs in `.../csv files/`.
    Falls back to paths next to this script if that layout isn't present.
    """
    here = Path(__file__).resolve()
    codes_dir = here.parent
    project_root = codes_dir.parent

    csv_dir = project_root / "csv files"
    if not csv_dir.exists():
        csv_dir = codes_dir

    input_path = csv_dir / "prev_month_forecast.csv"
    output_path = csv_dir / "calculated_weights.csv"
    return input_path, output_path


def weights_optimisation(input_path: Path | str | None = None,
                        output_path: Path | str | None = None) -> None:
    # Resolve defaults
    if input_path is None or output_path is None:
        def_in, def_out = _default_paths()
        input_path = def_in if input_path is None else Path(input_path)
        output_path = def_out if output_path is None else Path(output_path)
    else:
        input_path = Path(input_path)
        output_path = Path(output_path)

    if not input_path.exists():
        raise FileNotFoundError(
            f"Input CSV not found: {input_path}\n"
            "Tip: pass --input /path/to/prev_month_forecast.csv or move the file to the 'csv files' folder."
        )

    # Ensure output directory exists
    output_path.parent.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(input_path)

    required_cols = {"sap_forecast", "sop_orders_received", "actual_produced"}
    missing = required_cols - set(df.columns)
    if missing:
        raise ValueError(
            "Input CSV is missing required columns: " + ", ".join(sorted(missing)) +
            "\nExpected headers include: sap_forecast, sop_orders_received, actual_produced"
        )

    n = len(df)

    # Decision variables (nonnegative, sum to 1)
    alpha = LpVariable("alpha", lowBound=0)
    beta = LpVariable("beta", lowBound=0)
    errors = [LpVariable(f"e_{i}", lowBound=0) for i in range(n)]

    # Model: minimize sum of absolute errors
    model = LpProblem("MinimizeAbsoluteError", LpMinimize)
    model += lpSum(errors)
    model += alpha + beta == 1

    for i in range(n):
        pred = alpha * df.loc[i, "sap_forecast"] + beta * df.loc[i, "sop_orders_received"]
        actual = df.loc[i, "actual_produced"]
        model += pred - actual <= errors[i]
        model += pred - actual >= -errors[i]

    # Solve with default solver
    model.solve()

    # Write results
    with open(output_path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["weight_name", "value"])
        writer.writerow(["alpha", round(alpha.varValue, 4)])
        writer.writerow(["beta", round(beta.varValue, 4)])

    print(f"Optimal weights saved to {output_path}")


if __name__ == "__main__":
    import sys
    print("[debug] Using Python:", sys.executable)
    parser = argparse.ArgumentParser(description="Optimize alpha/beta weights for the forecasting model.")
    parser.add_argument("--input", type=str, default=None, help="Path to prev_month_forecast.csv")
    parser.add_argument("--output", type=str, default=None, help="Path to write calculated_weights.csv")
    args = parser.parse_args()

    weights_optimisation(input_path=args.input, output_path=args.output)