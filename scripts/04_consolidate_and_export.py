#!/usr/bin/env python3
"""
Title: Neighbour-bin consolidation and final-matrix export

Description:
    Final step of the workflow (manuscript section 2.4, step 7). Takes the
    filtered bins x injections matrix from 03_merge_and_filter.py and
    consolidates neighbouring bins, then assembles the analysis matrix.

        consolidation -- group up to three CONSECUTIVE 0.01 Da bins spanning
                         at most 0.02 Da and keep, for each injection, the
                         HIGHEST intensity of the group. Absences are
                         preserved (a sample is empty for a group only when
                         empty in every bin of the group).
        final matrix  -- rows are the non-blank injections (Sample + QC),
                         with metadata columns, and one column per
                         consolidated feature. Blank injections are dropped
                         here.

    The feature label is the member bin detected in the most injections
    (ties broken toward the lowest bin), matching the R validation workflow
    (Workflow_FIE-MS_R/01_matriz.R).

Input:
    --input     filtered bins x injections CSV from script 03
    --metadata  injection metadata CSV (InjectionOrder, File, Type, Code,
                Species, Family)

Output:
    --output    Excel workbook with sheets: `dados` (final matrix),
                `grupos` (bins merged per feature) and `notas` (counts).
    --fill-random  also write a random-filled CSV for manual inspection.
"""

import argparse
import pandas as pd
import numpy as np


def assign_window_groups(grid_index, window_steps: int):
    """Group bins on the 0.01 Da grid by the purely geometric rule used by
    the R validation workflow (Workflow_FIE-MS_R/01_matriz.R,
    `grupo_vizinhos`): a new group starts when a bin is not adjacent on the
    0.01 Da grid or lies more than `window_steps` from the group's first bin
    (0.02 Da -> 2 steps; at most three distinct 0.01 Da bins per group)."""
    group_ids = []
    gid = -1
    start_idx = prev_idx = None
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


def consolidate(matrix: pd.DataFrame, window: float):
    """Collapse each neighbour-bin group to one feature (max per injection).

    `matrix` has a `bin` column plus one column per injection. Returns
    (features x injections DataFrame indexed by feature label, groups_table).
    """
    matrix = matrix.copy()
    matrix["bin"] = (
        matrix["bin"].astype(str).str.replace(",", ".", regex=False).astype(float)
    )
    sample_cols = [c for c in matrix.columns if c != "bin"]

    matrix["_grid"] = (matrix["bin"] * 100).round().astype(int)
    matrix = matrix.sort_values("_grid", kind="stable").reset_index(drop=True)
    matrix["_group"] = assign_window_groups(
        matrix["_grid"].tolist(), round(window * 100)
    )

    rows = {}
    group_records = []
    for _, group in matrix.groupby("_group", sort=True):
        values = group[sample_cols]

        # feature label = member bin detected in the most injections.
        # group is sorted by bin ascending, so idxmax() (first maximum)
        # breaks ties toward the lowest bin, as which.max() does in R.
        detections = values.notna().sum(axis=1)
        label_row = detections.idxmax()
        label = f"{group.loc[label_row, 'bin']:.2f}"

        rows[label] = values.max(skipna=True)  # highest intensity per injection
        group_records.append(
            {
                "feature": label,
                "bins_merged": "; ".join(f"{b:.2f}" for b in group["bin"]),
                "n_bins": len(group),
            }
        )

    features = pd.DataFrame(rows).T  # features x injections
    features.index.name = "feature"
    groups_table = pd.DataFrame(group_records)
    return features, groups_table


def main(input_file, metadata, output, window, fill_random):
    matrix = pd.read_csv(input_file, sep=";", on_bad_lines="skip")
    features, groups_table = consolidate(matrix, window)
    n_features = features.shape[0]

    meta = pd.read_csv(metadata)
    meta["InjectionOrder"] = meta["InjectionOrder"].astype(int)

    # Non-blank injections, in metadata order, that are present as columns.
    present = set(features.columns)
    keep = meta[(meta["Type"] != "Blank") & (meta["InjectionOrder"].astype(str).isin(present))]
    missing = meta[(meta["Type"] != "Blank") & (~meta["InjectionOrder"].astype(str).isin(present))]
    if len(missing):
        print(
            "WARNING: %d non-blank injections are absent from the matrix: %s"
            % (len(missing), ", ".join(map(str, missing["InjectionOrder"])))
        )

    order = keep["InjectionOrder"].astype(str).tolist()
    data = features[order].T  # rows = injections, cols = features
    data.index = keep["InjectionOrder"].values

    meta_cols = ["Code", "Species", "Family", "Type", "InjectionOrder"]
    meta_cols = [c for c in meta_cols if c in keep.columns]
    final = pd.concat(
        [keep[meta_cols].reset_index(drop=True), data.reset_index(drop=True)], axis=1
    )

    notes = pd.DataFrame(
        {
            "note": [
                "Matrix in 0.01 Da bins. Empty cell = not detected (intensity < 20).",
                "Consolidation: up to three consecutive 0.01 Da bins (<= 0.02 Da); "
                "highest intensity of the group kept per injection.",
                f"Final features after consolidation: {n_features}.",
                f"Non-blank injections (rows): {len(final)}.",
            ]
        }
    )

    with pd.ExcelWriter(output) as writer:
        final.to_excel(writer, sheet_name="dados", index=False)
        groups_table.to_excel(writer, sheet_name="grupos", index=False)
        notes.to_excel(writer, sheet_name="notas", index=False)

    print(f"Final matrix: {len(final)} injections x {n_features} features")
    print(f"Written to: {output}")

    if fill_random:
        feature_names = [c for c in final.columns if c not in meta_cols]
        filled = final.copy()
        filled[feature_names] = filled[feature_names].map(
            lambda x: np.random.uniform(0, 1) if pd.isna(x) else x
        )
        csv_output = output.rsplit(".", 1)[0] + "_filled.csv"
        filled.to_csv(csv_output, sep=";", index=False)
        print(f"Random-filled inspection copy: {csv_output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Consolidate neighbour bins and export the final matrix"
    )
    parser.add_argument("--input", required=True, help="Filtered matrix CSV from script 03")
    parser.add_argument(
        "--metadata", required=True, help="Injection metadata CSV"
    )
    parser.add_argument("--output", required=True, help="Output Excel workbook")
    parser.add_argument(
        "--window",
        type=float,
        default=0.02,
        help="Maximum m/z amplitude (Da) of a consolidation window",
    )
    parser.add_argument(
        "--fill-random",
        action="store_true",
        help="Also write a random-filled CSV (manual inspection only)",
    )
    args = parser.parse_args()

    main(
        input_file=args.input,
        metadata=args.metadata,
        output=args.output,
        window=args.window,
        fill_random=args.fill_random,
    )
