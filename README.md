# Spectral Binning and Feature Alignment for FIE-MS Data

## Overview

This repository contains the computational workflows used for spectral binning, feature refinement, and data integration of flow-infusion electrospray mass spectrometry (FIE-MS) data, as described in the accompanying manuscript.

The pipeline combines automated spectral binning in **R** with post-processing and data integration steps implemented in **Python**, followed by a manual curation step to remove background signals, isotopic features, and blank-associated peaks.

The repository is designed to support reproducibility and transparency of the computational analyses reported in the study.

---

## Repository Structure
```
├── scripts/
│ ├── 01_spectral_binning.R
│ ├── 02_post_binning_refinement.py
│ ├── 03_merge_and_filter.py
│ └── 04_consolidate_and_export.py
├── data/
│ └── README.md
├── results/
│ └── README.md
├── methods/
│ └── computational_methods.md
├── environment.yml
├── requirements.txt
├── CITATION.cff
├── LICENSE
└── README.md
```

---

## Dependencies and Known Installation Requirements

This repository combines R- and Python-based workflows for spectral binning and downstream data processing. While package dependencies are fully specified, some R packages rely on external system libraries that must be available prior to installation.

### R Environment

R dependencies are managed using `renv`. Exact package versions and sources (CRAN, Bioconductor, GitHub) are recorded in `renv.lock`.

- R ≥ 4.2.1
- Required R packages:
  - binneR
  - ggplot2
  - tibble
  - stringr
  - fs

To restore the R environment, run the following commands in R:

    install.packages("renv")
    renv::restore()


### Bioconductor Dependencies

Some R packages used in this workflow (e.g., `mzR`, required by `binneR`) are provided via Bioconductor rather than CRAN. These dependencies are handled automatically by `renv` during restoration.

### System-Level Dependencies

Certain R packages depend on external system libraries that are not installed by R itself. In particular:

- `mzR` depends on the R package `ncdf4`
- `ncdf4` requires the NetCDF system library to be available on the host system

If NetCDF is missing, installation of `ncdf4` and downstream packages may fail.

Platform-specific notes:

- Windows: Installing `ncdf4` from CRAN binaries is usually sufficient.
- macOS: NetCDF can be installed via Homebrew (`brew install netcdf`).
- Linux: NetCDF development libraries must be installed via the system package manager (e.g., `libnetcdf-dev`).

Users encountering installation errors related to `mzR` or `ncdf4` should ensure that NetCDF is correctly installed before re-running `renv::restore()`.

### Python Environment

Python scripts were developed using Python 3.10. Dependencies should be installed using the provided `requirements.txt` (or equivalent), ideally within a virtual environment.

- Python ≥ 3.10
- Required Python packages:
  - pandas
  - numpy

### Notes on Reproducibility

- The `renv.lock` and `.Rprofile` files are committed to this repository and should not be modified.
- The `renv/` directory is intentionally excluded from version control.
- Large data files and intermediate outputs are not tracked in Git and should be generated locally.

---

## Data Availability

Raw mass spectrometry data were generated in proprietary `.d` format and converted to `.mzXML` format prior to analysis.

Due to data size and/or experimental constraints, raw data are not hosted directly in this repository. Please refer to the Data Availability statement in the manuscript for access instructions.

Example directory structures and expected file formats are described in `data/README.md`.

---

## Reproducing the Computational Workflow

### Step 1 — Spectral binning (R)

**Script:** `scripts/01_spectral_binning.R`

This step performs spectral binning of individual samples using the `binneR` package.

- Separate processing is performed for positive and negative ionization modes
- Calibration scan ranges are assumed to be removed prior to analysis ("sem_calibrante")
- Spectral binning is performed at 0.01 Da resolution (`binner_dp = 2`)
- When automatic parameter detection fails, infusion scans are re-identified using a relaxed total ion current threshold prior to binning

**Outputs:**
- Chromatogram plots
- Fingerprint plots
- Per-sample binned spectral data (`.csv`)

---

### Step 2 — Post-binning refinement (Python)

**Script:** `scripts/02_post_binning_refinement.py`

This step refines binned spectra on a per-sample basis.

Operations performed:
1. Removal of low-intensity features (intensity < 20; i.e. features with intensity ≥ 20 are retained)
2. Grouping of up to three consecutive 0.01 Da bins spanning at most 0.02 Da
3. Resolution of near-duplicate features within each group using a harmonic mean of:
   - bin purity
   - bin centrality
4. Retention of the bin with the highest harmonic mean in each group

**Output:**
- Refined per-sample CSV files

---

### Step 3 — Cross-injection merge, frequency filter and blank removal (Python)

**Script:** `scripts/03_merge_and_filter.py`

This step merges the refined per-injection CSVs into a single bins × injections matrix and applies the two filters that precede consolidation. Injection metadata (`--metadata`) identifies blank injections.

Operations performed:
- Merging of all injections into a bins × injections matrix (mean intensity per 0.01 Da bin)
- Frequency filter: a bin is kept if detected in ≥ 3 injections or if its maximum intensity reaches 50
- Blank removal: bins showing signal in any solvent-blank injection are discarded

**Output:**
- Filtered bins × injections matrix (CSV) and a per-step bin-count summary

---

### Step 4 — Neighbour-bin consolidation and final matrix (Python)

**Script:** `scripts/04_consolidate_and_export.py`

This step consolidates neighbouring bins and assembles the final analysis matrix. Injection metadata (`--metadata`) supplies the sample annotations and drops blank injections.

Operations performed:
- Grouping of features by the same window rule (up to three consecutive 0.01 Da bins, ≤ 0.02 Da)
- Retention of the highest intensity per injection within each group (missing values preserved)
- Assembly of the final matrix: non-blank injections (rows, with metadata) × consolidated features (columns)
- Export to Excel (`dados`, `grupos`, `notas` sheets)

Optional:
- Filling of remaining missing values with random numbers (0–1) to facilitate manual inspection  
  (visualization and manual filtering only; not used for quantitative analyses)

**Output:**
- Excel workbook with the final feature matrix, the bins merged per feature, and per-step notes

---

## Manual Curation

Manual curation was performed outside the automated pipeline using the Excel-formatted output generated in Step 4.

Blank-associated features are removed automatically in Step 3; manual curation was used to exclude the remaining features corresponding to:
- Background noise
- Isotopic signals

Manual curation decisions are reflected in the final datasets used for downstream analyses.

---

## Reproducibility Notes

- Quality control (QC) samples were used to evaluate the reproducibility of feature alignment
- QC assessment was conducted analytically and is described in the Methods section of the manuscript
- QC evaluation is not implemented as part of the automated pipeline

---

## Citation

If you use this code, please cite both the accompanying manuscript and this repository.

Citation metadata is provided in `CITATION.cff`.

---

## License

This project is released under the license specified in the `LICENSE` file.