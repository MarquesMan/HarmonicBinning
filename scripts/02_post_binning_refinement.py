#!/usr/bin/env python3
"""
Title: Post-binning refinement of spectral features

Description:
    Filters low-intensity features and resolves near-duplicate m/z bins
    using a harmonic mean of purity and centrality.

    Near-duplicate resolution follows the manuscript (section 2.4): among
    up to three CONSECUTIVE 0.01 Da bins spanning at most 0.02 Da, the bin
    with the highest harmonic mean of purity and centrality is retained and
    the remaining bins in the window are discarded. Bins separated by more
    than 0.02 Da, or that are not adjacent on the 0.01 Da grid, are kept as
    distinct features.

Steps:
    1. Remove features with intensity < threshold (default 20; i.e. retain
       intensity >= 20)
    2. Compute harmonic mean of purity and centrality
    3. Group consecutive 0.01 Da bins within a `window` Da amplitude
       (at most three such bins) and retain the highest-harmonic-mean bin

Input:
    Directory containing CSV files produced by accurateData().
    Each file must contain columns: bin, mz, intensity, purity, centrality
    (if `bin` is absent, `mz` is used to derive the 0.01 Da grid).

Output:
    Refined CSV files written to a specified output directory
"""

import argparse
import os
import pandas as pd


def harmonic_mean(purity: float, centrality: float) -> float:
    """Compute harmonic mean of purity and centrality."""
    if purity + centrality == 0:
        return 0.0
    return 2.0 * (purity * centrality) / (purity + centrality)


def assign_window_groups(grid_index, window_steps: int):
    """Assign a group id to each bin following the manuscript window rule.

    Parameters
    ----------
    grid_index : sequence of int
        Bin positions on the 0.01 Da grid (m/z * 100, rounded), sorted
        ascending.
    window_steps : int
        Maximum amplitude of a group expressed in grid steps
        (0.02 Da -> 2 steps).

    A new group starts when the next bin is not adjacent on the 0.01 Da grid
    or when adding it would exceed `window_steps` from the group's first bin.
    This is the purely geometric rule used by the R validation workflow
    (Workflow_FIE-MS_R/01_matriz.R, `grupo_vizinhos`); a 0.02 Da amplitude
    admits at most three distinct 0.01 Da bins.
    """
    group_ids = []
    gid = -1
    start_idx = None
    prev_idx = None

    for idx in grid_index:
        if start_idx is None:
            gid += 1
            start_idx, prev_idx = idx, idx
        elif (idx - prev_idx) <= 1 and (idx - start_idx) <= window_steps:
            prev_idx = idx
        else:
            gid += 1
            start_idx, prev_idx = idx, idx
        group_ids.append(gid)

    return group_ids


def process_csv_file(
    input_path: str,
    output_path: str,
    intensity_threshold: float,
    window: float,
):
    """Process a single CSV file."""

    df = pd.read_csv(input_path, sep=";")

    # Ensure numeric types
    numeric_cols = ["purity", "centrality", "mz", "intensity"]
    if "bin" in df.columns:
        numeric_cols.append("bin")
    for col in numeric_cols:
        df[col] = df[col].astype(str).str.replace(",", ".", regex=False).astype(float)

    # Filter low-intensity features (retain intensity >= threshold)
    df = df[df["intensity"] >= intensity_threshold].copy()

    if df.empty:
        df.to_csv(output_path, sep=";", index=False)
        return

    # Compute harmonic mean
    df["harmonic_mean"] = df.apply(
        lambda row: harmonic_mean(row["purity"], row["centrality"]), axis=1
    )

    # Position each feature on the 0.01 Da grid.
    grid_source = "bin" if "bin" in df.columns else "mz"
    df["_grid"] = (df[grid_source] * 100).round().astype(int)
    df = df.sort_values("_grid", kind="stable").reset_index(drop=True)

    # Group consecutive 0.01 Da bins within `window` Da of each other.
    window_steps = round(window * 100)
    df["_group"] = assign_window_groups(df["_grid"].tolist(), window_steps)

    # Retain the highest-harmonic-mean bin in each window.
    df = (
        df.sort_values("harmonic_mean", ascending=False)
        .drop_duplicates(subset="_group", keep="first")
        .sort_values("_grid")
        .drop(columns=["_grid", "_group"])
    )

    df.to_csv(output_path, sep=";", index=False)


def main(
    input_dir: str,
    output_dir: str,
    intensity_threshold: float,
    window: float,
):

    os.makedirs(output_dir, exist_ok=True)

    for filename in os.listdir(input_dir):
        if not filename.lower().endswith(".csv"):
            continue

        input_path = os.path.join(input_dir, filename)
        output_path = os.path.join(output_dir, f"refined_{filename}")

        process_csv_file(input_path, output_path, intensity_threshold, window)
        print(f"Processed: {filename}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Post-binning refinement of spectral features"
    )

    parser.add_argument(
        "--input", required=True, help="Directory containing input CSV files"
    )

    parser.add_argument(
        "--output", required=True, help="Directory to store refined CSV files"
    )

    parser.add_argument(
        "--intensity-threshold",
        type=float,
        default=20.0,
        help="Minimum intensity for feature retention (retain intensity >= value)",
    )

    parser.add_argument(
        "--window",
        type=float,
        default=0.02,
        help="Maximum m/z amplitude (Da) of a near-duplicate window",
    )

    args = parser.parse_args()

    main(
        input_dir=args.input,
        output_dir=args.output,
        intensity_threshold=args.intensity_threshold,
        window=args.window,
    )
