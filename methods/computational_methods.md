# Computational Methods

## Overview

This document describes the computational workflow used for spectral binning, feature refinement, and data integration of flow-infusion electrospray mass spectrometry (FIE-MS) data. The workflow integrates automated binning in R with post-processing and consolidation steps implemented in Python, followed by manual curation.

All scripts used in this workflow are available in the `scripts/` directory.

---

## Raw Data Preparation

Raw mass spectrometry data were acquired in proprietary `.d` format (Bruker Daltonics). Prior to analysis, files were converted to the open-source `.mzXML` format to ensure compatibility with downstream processing tools and to facilitate reproducibility.

Conversion from `.d` to `.mzXML` was performed outside this repository using standard vendor-compatible conversion software.

---

## Spectral Binning

Spectral binning was performed in R (v. 4.2.1) using the `binneR` package. The binning strategy was adapted from Finch et al. (2022) and optimized for the experimental conditions used in this study.

### Parameter Selection

Multiple bin widths (0.001, 0.01, and 0.1 Da) were evaluated. Due to peak overlap observed at higher resolution thresholds, a bin width of 0.1 Da was selected for all subsequent analyses.

Infusion scan ranges were automatically detected based on total ion current (TIC) profiles. In cases where automatic detection failed, infusion scans were re-identified using a relaxed TIC threshold prior to binning.

### Output

Spectral binning produced per-sample CSV files containing binned m/z values, intensities, and associated quality metrics (including bin purity and centrality).

---

## Post-Binning Feature Refinement

Post-binning refinement was implemented in Python (v. 3.10) to improve feature selection and spectral quality.

The following steps were applied independently to each sample:

1. **Low-intensity filtering**  
   Features with intensity values ≤ 20 were removed to reduce background noise.

2. **m/z truncation**  
   m/z values were truncated to one decimal place without rounding, defining m/z classes for feature consolidation.

3. **Harmonic mean-based feature selection**  
   When multiple features mapped to the same m/z class, a harmonic mean (HM) was calculated to combine bin purity and centrality:

   $HM = \frac{2 \times (\text{purity} \times \text{centrality})}{\text{purity} + \text{centrality}}$

   The feature with the highest harmonic mean was retained as the representative signal for each m/z class.

---

## Cross-Sample Feature Consolidation

After individual sample refinement, datasets were merged into a single matrix to allow integration of multiple plant species.

A secondary aggregation step was performed to consolidate overlapping features that reappeared after merging:

- Features were grouped by truncated m/z class
- Within each group, missing values were filled using the most complete feature profile
- Missing values were otherwise preserved to avoid artificial inflation of signal intensity

This step ensured consistent feature alignment across samples while minimizing data loss.

---

## Manual Curation Preparation

To facilitate manual inspection and curation, a feature × sample matrix was generated:

- Intensities were aggregated by m/z bin (mean intensity per bin)
- Samples were merged into a single table
- The resulting dataset was exported to Excel format

An optional step filled remaining missing values with random values between 0 and 1 to improve visualization during manual review. These values were used solely for inspection and were not included in downstream quantitative analyses.

---

## Manual Feature Curation

Manual curation was performed outside the automated pipeline to remove:

- Background noise
- Isotopic signals
- Features associated with blank controls

The curated dataset was used for all downstream statistical and biological analyses reported in the manuscript.

---

## Reproducibility Assessment

Reproducibility of the adapted binning workflow was evaluated using a quality control (QC) sample. Alignment of the ten most intense m/z features across fifteen analytical replicates confirmed robustness and consistency of feature assignment and peak grouping.

QC evaluation was conducted analytically and is described in the manuscript; it is not implemented as part of the automated pipeline.