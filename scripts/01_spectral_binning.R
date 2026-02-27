#!/usr/bin/env Rscript

# ------------------------------------------------------------
# Title: Spectral binning using binneR
# Description:
#   Performs spectral binning of infusion MS data using binneR.
#   Supports positive and negative ionization modes.
#   Calibration regions are assumed to be removed prior to analysis.
#
# Requirements:
#   R >= 4.2.1
#   binneR
#
# Output:
#   - Chromatogram plots
#   - Fingerprint plots
#   - Binned spectral data (.csv)
# ------------------------------------------------------------

suppressPackageStartupMessages({
  library(binneR)
  library(ggplot2)
  library(tibble)
  library(stringr)
  library(fs)
})

options(binner_dp = 2)

# ------------------------------------------------------------
# Helper function: safely detect binning parameters
# ------------------------------------------------------------
get_binning_parameters <- function(mzxml_file) {

  parameters <- tryCatch(
    {
      detectParameters(mzxml_file)
    },
    error = function(e) {

      message(
        paste0(
          "detectParameters failed for ",
          basename(mzxml_file),
          " — using fallback threshold = 0.1"
        )
      )

      infusion_scans <- detectInfusionScans(
        mzxml_file,
        thresh = 0.1
      )

      binParameters(scans = infusion_scans)
    }
  )

  return(parameters)
}

# ------------------------------------------------------------
# Main processing function
# ------------------------------------------------------------
process_files <- function(input_dir, output_dir) {

  files <- list.files(
    path = input_dir,
    full.names = TRUE
  )

  files <- fs::as_fs_path(files)

  if (!dir.exists(output_dir)) {
    dir.create(output_dir, recursive = TRUE)
  }

  csv_dir <- file.path(output_dir, "csvs")
  if (!dir.exists(csv_dir)) {
    dir.create(csv_dir, recursive = TRUE)
  }

  for (file in files) {

    message("Processing: ", basename(file))

    parameters <- get_binning_parameters(file)
    if (is.null(parameters)) next

    scan_info <- tibble(
      fileOrder = seq_len(length(scans(parameters))),
      fileName  = basename(file),
      injOrder  = seq_len(length(scans(parameters))),
      name      = str_c("Scan ", scans(parameters)),
      class     = NA,
      batch     = 1,
      block     = 1
    )

    tryCatch(
      {

        analysis <- binneRlyse(
          file,
          scan_info,
          parameters,
          verbose = FALSE
        )

        chrom_plot  <- plotChromatogram(analysis)
        finger_plot <- plotFingerprint(analysis)

        base_name <- basename(file)

        ggsave(
          filename = paste0("chromatograms/", base_name, ".png"),
          plot = chrom_plot,
          height = 4,
          width = 8,
          units = "in",
          dpi = 600,
          path = output_dir
        )

        ggsave(
          filename = paste0("fingerprints/", base_name, ".png"),
          plot = finger_plot,
          height = 4,
          width = 8,
          units = "in",
          dpi = 600,
          path = output_dir
        )

        write.csv2(
          accurateData(analysis),
          file = file.path(csv_dir, paste0("qc_alignment/", base_name, ".csv"))
        )

        message(base_name, " — success")

      },
      error = function(e) {
        message(base_name, " — failed")
      }
    )
  }
}

# ------------------------------------------------------------
# Execution
# ------------------------------------------------------------

# Negative mode
process_files(
  input_dir  = "data/mzxml/negative/",
  output_dir = "results/negative/"
)

# Positive mode
process_files(
  input_dir  = "data/mzxml/positive/",
  output_dir = "results/positive/"
)