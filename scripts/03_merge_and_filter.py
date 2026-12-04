#!/usr/bin/env python3
"""
Title: Cross-injection merge, frequency filter and blank removal

Description:
    Merges the refined per-injection CSVs (output of
    02_post_binning_refinement.py) into a single bins x injections matrix
    and applies the two manuscript (section 2.4) filters that reduce the
    feature set before consolidation:

        step 4 (merge)      -- one column per injection, mean intensity per
                               0.01 Da bin;
        step 5 (frequency)  -- keep a bin detected in at least `min_injections`
                               injections OR with a maximum intensity of at
                               least `max_intensity`;
        step 6 (blanks)     -- drop any bin showing signal in a solvent-blank
                               injection.

    Blank injections are kept as columns at this stage (they are dropped
    only when the final matrix is assembled in 04); they are used here only
    to identify bins to remove.

Input:
    --input     directory of refined per-injection CSVs (from script 02),
                each with at least columns: bin, intensity
    --metadata  injection metadata CSV with columns:
                InjectionOrder, File, Code, Species, Family, Type

Output:
    --output    filtered bins x injections matrix (CSV; first column `bin`,
                one column per InjectionOrder). A `<output>.counts.csv`
                summary of the per-step bin counts is written alongside it.
"""

import argparse
import os
import pandas as pd


def load_metadata(path: str) -> pd.DataFrame:
    meta = pd.read_csv(path)
    required = {"InjectionOrder", "File", "Type"}
    missing = required - set(meta.columns)
    if missing:
        raise ValueError(f"Metadata is missing required columns: {sorted(missing)}")
    meta["InjectionOrder"] = meta["InjectionOrder"].astype(int)
    return meta


def match_injection(filename: str, meta: pd.DataFrame):
    """Map a refined CSV filename to its InjectionOrder via the metadata File."""
    stem = filename
    if stem.startswith("refined_"):
        stem = stem[len("refined_"):]
    if stem.lower().endswith(".csv"):
        stem = stem[:-4]

    # Exact match on the metadata File (with or without trailing extension),
    # then fall back to substring containment.
    for _, row in meta.iterrows():
        f = str(row["File"])
        f_noext = f[:-4] if f.lower().endswith((".csv",)) else f
        if stem == f or stem == f_noext or f in filename or f_noext in filename:
            return int(row["InjectionOrder"])
    return None


def read_injection(path: str) -> pd.Series:
    """Return mean intensity per 0.01 Da bin for one refined injection CSV."""
    df = pd.read_csv(path, sep=";")
    for col in ("bin", "intensity"):
        df[col] = df[col].astype(str).str.replace(",", ".", regex=False).astype(float)
    df["bin"] = df["bin"].round(2)
    return df.groupby("bin")["intensity"].mean()


def main(input_dir, metadata, output, min_injections, max_intensity):
    meta = load_metadata(metadata)
    blank_injections = set(meta.loc[meta["Type"] == "Blank", "InjectionOrder"])

    columns = {}
    for filename in sorted(os.listdir(input_dir)):
        if not filename.lower().endswith(".csv"):
            continue
        inj = match_injection(filename, meta)
        if inj is None:
            print(f"WARNING: no metadata match for {filename} -- skipped")
            continue
        columns[str(inj)] = read_injection(os.path.join(input_dir, filename))

    if not columns:
        raise SystemExit("No injection CSVs matched the metadata.")

    # ---------- step 4: merge into a bins x injections matrix ----------
    matrix = pd.DataFrame(columns)
    matrix.index.name = "bin"
    n_merge = len(matrix)

    # ---------- step 5: frequency filter ----------
    detected = matrix.notna().sum(axis=1)
    row_max = matrix.max(axis=1)
    matrix = matrix[(detected >= min_injections) | (row_max >= max_intensity)]
    n_frequency = len(matrix)

    # ---------- step 6: remove bins present in any blank ----------
    blank_cols = [c for c in matrix.columns if int(c) in blank_injections]
    if blank_cols:
        in_blank = matrix[blank_cols].notna().any(axis=1)
        n_blanks_removed = int(in_blank.sum())
        matrix = matrix[~in_blank]
    else:
        n_blanks_removed = 0
        print("WARNING: no blank injection columns found; blank filter skipped")

    matrix = matrix.sort_index().reset_index()
    matrix.to_csv(output, sep=";", index=False)

    counts = pd.DataFrame(
        {
            "step": [
                "4. merge (130 injections)",
                "5. frequency filter (>= %d injections or max >= %g)"
                % (min_injections, max_intensity),
                "6. bins present in a blank (removed)",
            ],
            "bins": [n_merge, n_frequency, n_blanks_removed],
        }
    )
    counts_path = f"{output}.counts.csv"
    counts.to_csv(counts_path, index=False)
    print(counts.to_string(index=False))
    print(f"\nFiltered matrix written to: {output}")
    print(f"Step counts written to:     {counts_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Merge refined injections, frequency-filter and remove blanks"
    )
    parser.add_argument(
        "--input", required=True, help="Directory of refined per-injection CSVs"
    )
    parser.add_argument(
        "--metadata",
        required=True,
        help="Injection metadata CSV (InjectionOrder, File, Type, ...)",
    )
    parser.add_argument(
        "--output", required=True, help="Output filtered bins x injections CSV"
    )
    parser.add_argument(
        "--min-injections",
        type=int,
        default=3,
        help="Frequency filter: minimum number of injections a bin is detected in",
    )
    parser.add_argument(
        "--max-intensity",
        type=float,
        default=50.0,
        help="Frequency filter: a bin is kept if its maximum intensity reaches this",
    )
    args = parser.parse_args()

    main(
        input_dir=args.input,
        metadata=args.metadata,
        output=args.output,
        min_injections=args.min_injections,
        max_intensity=args.max_intensity,
    )
