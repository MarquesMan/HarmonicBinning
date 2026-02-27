#!/usr/bin/env python3
"""
Title: Cross-sample feature consolidation

Description:
    Consolidates partially overlapping spectral features after
    merging multiple samples into a single data matrix.

    Features are grouped by truncated m/z values, and missing
    values are filled within each group using the row with the
    highest number of observed (non-missing) values as reference.

    Optional random filling of remaining missing values can be
    applied for downstream compatibility when required.
"""

import argparse
import math
import pandas as pd
import numpy as np


def truncate_mz(value: float, decimals: int = 1) -> float:
    """Truncate m/z value to a fixed number of decimals without rounding."""
    factor = 10 ** decimals
    return math.floor(value * factor) / factor


def consolidate_group(group: pd.DataFrame) -> pd.DataFrame:
    """
    Consolidate rows within a single m/z class by filling missing values
    using the row with the highest number of non-null entries.
    """
    group = group.copy()
    group['non_null_count'] = group.notna().sum(axis=1)

    base_row = group.loc[group['non_null_count'].idxmax()]

    for _, row in group.iterrows():
        base_row = base_row.combine_first(row)

    return pd.DataFrame([base_row])


def main(input_file, output_prefix, fill_random):

    df = pd.read_csv(input_file, sep=';', on_bad_lines='skip')

    # Ensure numeric bin column
    df['bin'] = (
        df['bin']
        .astype(str)
        .str.replace(',', '.', regex=False)
        .astype(float)
    )

    # Assign m/z classes
    df['mz_class'] = df['bin'].apply(truncate_mz)

    # Consolidate features within each m/z class
    df_consolidated = (
        df.groupby('mz_class', as_index=False)
          .apply(consolidate_group)
          .reset_index(drop=True)
    )

    # Remove helper columns if present
    df_consolidated = df_consolidated.drop(
        columns=['non_null_count'],
        errors='ignore'
    )

    # Save NA-preserving version
    excel_output = f"{output_prefix}_with_na.xlsx"
    df_consolidated.to_excel(excel_output, index=False)

    # Optional random filling
    if fill_random:
        df_filled = df_consolidated.applymap(
            lambda x: np.random.uniform(0, 1) if pd.isna(x) else x
        )

        csv_output = f"{output_prefix}_filled.csv"
        df_filled.to_csv(csv_output, sep=';', index=False)


if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="Cross-sample feature consolidation"
    )

    parser.add_argument(
        "--input",
        required=True,
        help="Merged input CSV file"
    )

    parser.add_argument(
        "--output-prefix",
        required=True,
        help="Prefix for output files"
    )

    parser.add_argument(
        "--fill-random",
        action="store_true",
        help="Fill remaining missing values with random numbers (0–1)"
    )

    args = parser.parse_args()

    main(
        input_file=args.input,
        output_prefix=args.output_prefix,
        fill_random=args.fill_random
    )