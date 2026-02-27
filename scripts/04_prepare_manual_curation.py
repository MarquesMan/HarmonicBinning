#!/usr/bin/env python3
"""
Title: Sample-wise aggregation and export for manual curation

Description:
    Aggregates refined per-sample spectral features into a single
    feature-by-sample matrix and exports the result to Excel for
    manual inspection and curation.

    This script is intended to support manual removal of background,
    isotopic signals, and blank-associated features, as described in
    the Methods section.
"""

import argparse
import os
import pandas as pd
import numpy as np


def process_samples(input_dir, output_excel, fill_random):

    files = [f for f in os.listdir(input_dir) if f.lower().endswith('.csv')]

    dfs = []
    sample_names = []

    for file in files:
        print(f"Processing {file}")
        file_path = os.path.join(input_dir, file)

        df = pd.read_csv(file_path, sep=';', on_bad_lines='skip')

        # Ensure numeric columns
        for col in ('mz', 'bin', 'intensity'):
            if col in df.columns:
                df[col] = (
                    df[col]
                    .astype(str)
                    .str.replace(',', '.', regex=False)
                    .astype(float)
                )

        # Filter low-intensity features
        df = df[df['intensity'] >= 10]

        # Aggregate within sample
        df_agg = (
            df.groupby('bin', as_index=False)['intensity']
              .mean()
        )

        dfs.append(df_agg)
        sample_names.append(os.path.splitext(file)[0])

    # Merge all samples on bin
    merged_df = pd.concat(
        [df.set_index('bin') for df in dfs],
        axis=1
    )

    merged_df.columns = sample_names
    merged_df.reset_index(inplace=True)

    # Optional random filling (for manual curation only)
    if fill_random:
        merged_df = merged_df.applymap(
            lambda x: np.random.uniform(0, 1) if pd.isna(x) else x
        )

    merged_df.to_excel(output_excel, index=False)

    print(f"Manual curation file written to: {output_excel}")


if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="Prepare merged dataset for manual curation"
    )

    parser.add_argument(
        "--input",
        required=True,
        help="Directory containing per-sample refined CSV files"
    )

    parser.add_argument(
        "--output",
        required=True,
        help="Output Excel file path"
    )

    parser.add_argument(
        "--fill-random",
        action="store_true",
        help="Fill missing values with random numbers (manual curation only)"
    )

    args = parser.parse_args()

    process_samples(
        input_dir=args.input,
        output_excel=args.output,
        fill_random=args.fill_random
    )