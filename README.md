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
│ ├── 03_merge_samples.py
│ └── 04_prepare_manual_curation.py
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
- A bin width of 0.1 Da is used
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
1. Removal of low-intensity features (intensity ≤ 20)
2. Truncation of m/z values to one decimal place (no rounding)
3. Resolution of near-duplicate features using a harmonic mean of:
   - bin purity
   - bin centrality
4. Retention of the most representative feature per m/z class

**Output:**
- Refined per-sample CSV files

---

### Step 3 — Cross-sample feature consolidation (Python)

**Script:** `scripts/03_merge_samples.py`

This step consolidates partially overlapping features after samples have been merged into a single dataset.

Operations performed:
- Grouping of features by truncated m/z values
- Within-group filling of missing values using the most complete feature profile
- Preservation of missing values by default

**Output:**
- Consolidated dataset with missing values retained

---

### Step 4 — Preparation for manual curation (Python)

**Script:** `scripts/04_prepare_manual_curation.py`

This step prepares the merged dataset for manual inspection and curation.

Operations performed:
- Sample-wise aggregation of intensities (mean per bin)
- Construction of a feature × sample matrix
- Export to Excel format for manual review

Optional:
- Filling of remaining missing values with random numbers (0–1) to facilitate manual inspection  
  (This option is intended for visualization and manual filtering only and is not used for quantitative analyses.)

**Output:**
- Excel file used for manual removal of background noise, isotopic peaks, and blank-associated features

---

## Manual Curation

Manual curation was performed outside the automated pipeline using the Excel-formatted outp ut generated in Step 4.

This step was used to exclude features corresponding to:
- Background noise
- Isotopic signals
- Blank controls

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