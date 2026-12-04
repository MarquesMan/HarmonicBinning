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

Spectral binning was performed at 0.01 Da resolution (`binner_dp = 2`). Residual near-duplicate bins arising from peak overlap were subsequently merged during post-binning refinement by grouping up to three consecutive 0.01 Da bins within a 0.02 Da window (see below).

Infusion scan ranges were automatically detected based on total ion current (TIC) profiles. In cases where automatic detection failed, infusion scans were re-identified using a relaxed TIC threshold prior to binning.

### Output

Spectral binning produced per-sample CSV files containing binned m/z values, intensities, and associated quality metrics (including bin purity and centrality).

---

## Post-Binning Feature Refinement

Post-binning refinement was implemented in Python (v. 3.10) to improve feature selection and spectral quality.

The following steps were applied independently to each sample:

1. **Low-intensity filtering**  
   Features with intensity values below 20 were removed (i.e. features with intensity ≥ 20 were retained) to reduce background noise.

2. **Near-duplicate grouping**  
   Consecutive 0.01 Da bins were grouped within a maximum amplitude of 0.02 Da (up to three consecutive bins per group), defining near-duplicate feature groups. Bins separated by more than 0.02 Da, or not adjacent on the 0.01 Da grid, were kept as distinct features.

3. **Harmonic mean-based feature selection**  
   When multiple bins fell within the same group, a harmonic mean (HM) was calculated to combine bin purity and centrality:

   $HM = \frac{2 \times (\text{purity} \times \text{centrality})}{\text{purity} + \text{centrality}}$

   The bin with the highest harmonic mean was retained as the representative signal for each group.

---

## Cross-Injection Merge and Filtering

After individual injection refinement, the per-injection features were merged into a single bins × injections matrix (mean intensity per 0.01 Da bin) to allow integration of multiple plant species.

Two filters were then applied to the merged matrix:

- **Frequency filter.** A bin was retained if it was detected in at least three injections or if its maximum intensity across injections reached 50.
- **Blank removal.** Bins showing signal in any solvent-blank injection were discarded.

## Cross-Injection Feature Consolidation

Overlapping features that reappeared after merging were consolidated:

- Features were grouped using the same window rule (up to three consecutive 0.01 Da bins within 0.02 Da)
- Within each group, the highest intensity observed in each injection was retained
- Missing values were preserved: a sample was treated as missing for a group only when absent from every bin in the group

The consolidated matrix (non-blank injections × features) formed the basis for downstream analysis.

---

## Manual Curation Preparation

The consolidated matrix was exported to Excel to support manual inspection and curation.

An optional step filled remaining missing values with random values between 0 and 1 to improve visualization during manual review. These values were used solely for inspection and were not included in downstream quantitative analyses.

---

## Manual Feature Curation

Blank-associated features were removed automatically during cross-injection filtering. Manual curation was performed outside the automated pipeline to remove the remaining:

- Background noise
- Isotopic signals

The curated dataset was used for all downstream statistical and biological analyses reported in the manuscript.

---

## Reproducibility Assessment

Reproducibility of the adapted binning workflow was evaluated using a quality control (QC) sample. Alignment of the ten most intense m/z features across fifteen analytical replicates confirmed robustness and consistency of feature assignment and peak grouping.

QC evaluation was conducted analytically and is described in the manuscript; it is not implemented as part of the automated pipeline.