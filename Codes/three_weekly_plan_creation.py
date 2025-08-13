"""
This is the third file.

Purpose:
- Create the weekly production plan, based on the forecast, and export it into an Excel file with a specific format.

csv files used for this code:
- current_month_forecast.csv

Output:
- weekly_plan.xlsx
"""
import pandas as pd
from pathlib import Path
import argparse
from datetime import datetime
import calendar

# Optional dependency hinting for Excel writing
try:
    import openpyxl  # noqa: F401  (used by pandas to write .xlsx)
except Exception:
    # We'll still try to write; pandas will raise a clear error if engine missing.
    pass


def _default_paths():
    """Return defaults relative to project layout.

    Assumes this file lives in `.../Codes/` and CSVs in `.../csv files/`.
    Falls back to the script directory if that structure doesn't exist.
    """
    here = Path(__file__).resolve()
    codes_dir = here.parent
    project_root = codes_dir.parent

    csv_dir = project_root / "csv files"
    if not csv_dir.exists():
        csv_dir = codes_dir

    input_file = csv_dir / "current_month_forecast.csv"
    output_path = csv_dir / "weekly_plan.xlsx"
    # Default month: current year-month in local time
    month = datetime.now().strftime("%Y-%m")
    return input_file, output_path, month


def _month_last_day(ym: str) -> int:
    """Return the last day (28..31) for a given 'YYYY-MM' string without using pandas freq codes."""
    try:
        year_str, month_str = ym.split("-")
        year = int(year_str)
        month = int(month_str)
        return calendar.monthrange(year, month)[1]
    except Exception as e:
        raise ValueError(f"Invalid month format '{ym}'. Use YYYY-MM, e.g., 2025-08.") from e


def weekly_plan(input_file: str | Path | None = None,
                output_path: str | Path | None = None,
                month: str | None = None):
    # Resolve defaults
    if input_file is None or output_path is None or month is None:
        def_in, def_out, def_month = _default_paths()
        input_file = def_in if input_file is None else Path(input_file)
        output_path = def_out if output_path is None else Path(output_path)
        month = def_month if month is None else month
    else:
        input_file = Path(input_file)
        output_path = Path(output_path)

    if not input_file.exists():
        raise FileNotFoundError(
            f"Input forecast CSV not found: {input_file}\n"
            "Tip: place current_month_forecast.csv in the 'csv files' folder or pass --input."
        )

    # Ensure output directory exists
    output_path.parent.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(input_file)

    # Validate required columns
    required_cols = {"material_number", "product_name", "forecast_by_weights"}
    missing = required_cols - set(df.columns)
    if missing:
        raise ValueError(
            "Input CSV is missing required columns: " + ", ".join(sorted(missing)) +
            "\nExpected headers include: material_number, product_name, forecast_by_weights"
        )

    # Build calendar for the month using the actual last day
    last_day = _month_last_day(month)
    calendar = pd.date_range(start=f"{month}-01", end=f"{month}-{last_day:02d}", freq="D")
    calendar_df = pd.DataFrame({
        "Date": calendar,
        "Day": calendar.day_name(),
        "Label": calendar.day_name().str[:3] + " " + calendar.day.astype(str),
        "SortOrder": calendar.dayofweek,
    }).sort_values(["Date"]).reset_index(drop=True)

    weekdays = calendar_df[calendar_df["Day"].isin(["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"])]
    weekends = calendar_df[~calendar_df["Day"].isin(["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"])]

    # Start plan with weekday labels
    plan_df = pd.DataFrame({"Date": weekdays["Label"].tolist()})

    # Distribute forecast evenly across weekdays per SKU
    for _, row in df.iterrows():
        forecast = int(row["forecast_by_weights"])  # ensure int
        sku = row["material_number"]
        base = forecast // len(weekdays)
        remainder = forecast % len(weekdays)
        daily = [base] * len(weekdays)
        for i in range(remainder):
            daily[i] += 1
        plan_df[sku] = daily

    # Append weekend rows (blank production)
    for _, row in weekends.iterrows():
        empty_row = pd.DataFrame([[row["Label"]] + [None] * (len(df))], columns=plan_df.columns)
        plan_df = pd.concat([plan_df, empty_row], ignore_index=True)

    # Sort plan_df by original date order using the numeric day extracted from label
    plan_df["_sort"] = plan_df["Date"].apply(
        lambda x: int(x.split(" ")[1]) if isinstance(x, str) and len(x.split(" ")) > 1 and x.split(" ")[1].isdigit() else 0
    )
    plan_df = plan_df.sort_values(by="_sort").drop(columns="_sort")

    material_numbers = df["material_number"].tolist()
    component_names = df["product_name"].tolist()
    forecast_values = [int(v) for v in df["forecast_by_weights"].tolist()]

    header_row = pd.DataFrame([[f"Production Plan for {month}"] + [""] * len(material_numbers)],
                               columns=["Date"] + material_numbers)
    component_row = pd.DataFrame([["Component name"] + component_names],
                                 columns=["Date"] + material_numbers)
    total_row = pd.DataFrame([["Total required"] + forecast_values],
                              columns=["Date"] + material_numbers)
    total_units_row = pd.DataFrame([["Total units"] + [int(pd.to_numeric(plan_df[col], errors='coerce').sum())
                                                        for col in material_numbers]],
                                   columns=["Date"] + material_numbers)

    combined = pd.concat([header_row, total_row, plan_df, total_units_row], ignore_index=True)
    combined["Total working hours"] = ""
    combined["According to plan (Y/N)"] = ""

    with pd.ExcelWriter(output_path) as writer:
        combined.to_excel(writer, sheet_name="T1 weekly planning", index=False)

    print(f"Weekly plan and Excel file saved to {output_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Create weekly production plan Excel from monthly forecast CSV.")
    parser.add_argument("--input", type=str, default=None, help="Path to current_month_forecast.csv")
    parser.add_argument("--output", type=str, default=None, help="Path to write weekly_plan.xlsx")
    parser.add_argument("--month", type=str, default=None, help="Month in YYYY-MM (e.g., 2025-08). Defaults to current month.")
    args = parser.parse_args()

    weekly_plan(input_file=args.input, output_path=args.output, month=args.month)