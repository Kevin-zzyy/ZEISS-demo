"""
This is the second file.

Purpose:
- Produce monthly forecast using the optimised weights from one_calc_weights.py.

The csv file used for this code:
- current_month_data.csv: 
    -The data in this file contains forecasts from SAP and S&OP orders received for the current month.
- calculated_weights.csv:
    -Obtained from one_calc_weights.py, contains the optimized weights (alpha and beta).

Output:
- current_month_forecast.csv:
    -The column "forecast_by_weights" contains forecasted production quantities according to the optimised weights.
"""
import pandas as pd
from pathlib import Path
import argparse

def _default_paths():
    # Locate the project root (parent of this script's directory) and use its 'csv files' folder
    script_dir = Path(__file__).resolve().parent          # .../weekly production planner/Codes
    project_root = script_dir.parent                       # .../weekly production planner
    csv_dir = project_root / "csv files"                  # .../weekly production planner/csv files
    if not csv_dir.exists():
        # Fallback: use the script directory itself if the expected layout is missing
        csv_dir = script_dir
    input_data = csv_dir / "current_month_data.csv"
    weight_file = csv_dir / "calculated_weights.csv"
    output_path = csv_dir / "current_month_forecast.csv"
    return input_data, weight_file, output_path

def generate_forecast(input_data=None, weight_file=None, output_path=None):
    if input_data is None or weight_file is None or output_path is None:
        default_input, default_weights, default_output = _default_paths()
        input_data = input_data or default_input
        weight_file = weight_file or default_weights
        output_path = output_path or default_output

    input_data = Path(input_data)
    weight_file = Path(weight_file)
    output_path = Path(output_path)

    if not input_data.is_file():
        raise FileNotFoundError(f"Input data file not found: {input_data}")
    if not weight_file.is_file():
        raise FileNotFoundError(f"Weight file not found: {weight_file}")

    df = pd.read_csv(input_data)
    weights_df = pd.read_csv(weight_file)

    required_input_cols = {"sap_forecast", "sop_orders_received"}
    if not required_input_cols.issubset(df.columns):
        missing = required_input_cols - set(df.columns)
        raise ValueError(f"Input data missing required columns: {missing}")

    required_weight_cols = {"weight_name", "value"}
    if not required_weight_cols.issubset(weights_df.columns):
        missing = required_weight_cols - set(weights_df.columns)
        raise ValueError(f"Weight file missing required columns: {missing}")

    weights = dict(zip(weights_df["weight_name"], weights_df["value"]))

    df["forecast_by_weights"] = df["sap_forecast"] * weights["alpha"] + df["sop_orders_received"] * weights["beta"]
    df["forecast_by_weights"] = df["forecast_by_weights"].round(0).astype(int)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_path, index=False)
    print(f"Monthly forecast saved to {output_path}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate monthly forecast using optimized weights")
    parser.add_argument("--input", type=str, help="Path to current_month_data.csv")
    parser.add_argument("--weights", type=str, help="Path to calculated_weights.csv")
    parser.add_argument("--output", type=str, help="Path to save current_month_forecast.csv")
    args = parser.parse_args()

    generate_forecast(input_data=args.input, weight_file=args.weights, output_path=args.output)