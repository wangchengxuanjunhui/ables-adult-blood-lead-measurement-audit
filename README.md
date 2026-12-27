# Measurement audit of the US NIOSH ABLES adult blood lead surveillance tables, 2010-2024

This repository contains the analysis code, frozen public data cache, derived panels, figures and checksums for a retrospective measurement audit of the NIOSH Worker Health Charts (WHC) Adult Blood Lead Epidemiology and Surveillance (ABLES) tables, 2010-2024, with external reconciliation against MMWR 2015/2016 and CDC documentation.

## Journal policy note

In line with the International Journal of Occupational Medicine and Environmental Health policy on prior publication, the manuscript text, cover letter, supplementary appendix text, STROBE checklist and pre-submission gate proofs are not deposited in this repository during journal review. The frozen raw cache, derived panels, analysis scripts, verification scripts and result files needed to reproduce the numerical results remain in this repository.

## What the study does

- Uses 240 frozen WHC ABLES JSON responses (7 official document snapshots) downloaded on 27 December 2026 and stored with SHA-256 hashes.
- Main window 2010-2024, main trend window 2010-2023 with 2011-2023 as co-primary because the 2010 start-year definition is contested; the 2024 seven-state cross-section is reported separately and not treated as a national estimate.
- National all-case BLL>=10 counts (L03) fell from 27,987 in 2010 (38 states; rate 23.218) to 15,534 in 2023 (27 states; 12.533) and 3,437 in 2024 (7 states; 8.766). The 2010-2023 trend was -3.603%/year (95% CI -4.423 to -2.775); the 2023-2024 fall was -77.87% (-78.68 to -77.04).
- The same seven states (CA, MA, MI, MT, NC, TN, WI) reported 3,210 cases in 2023 and 3,437 in 2024, an aggregate +7.07% (2.04 to 12.35), but state-level changes ranged from -7.29% to +46.43% and a between-state t interval included zero (-2.13% to +28.42%); the 6-state balanced panel rose 4.96% (-0.30 to 10.49). The seven states accounted for 20.66% of the 2023 national count.
- Residence gap (all cases minus state residents) fell from 2,029 (7.25%) in 2010 to 41 (1.19%) in 2024, mostly through non-7 states (1,494 of 1,988).
- Raw threshold ratios rose over 2010-2023 but were partly compositional: L03/L04 rose from 3.153 to 6.571 (raw +7.696%/year; common-state +4.398%/year; constant-state 21-state panel +4.281%/year), whereas the raw L06/L03 rise (+3.464%/year) disappeared in common-state (+0.294%/year, p=0.331) and constant-state panels (-0.022%/year, p=0.912).
- Published MMWR 2015/2016 values differ from current WHC by 6.60% to 18.35% in 2013 and 8.95% to 12.97% in 2010-2012; in 2010, state-set composition accounted for 103.31% of the 2,751-case MMWR-WHC gap and the common-state residual was -3.31% (+0.34%). Four documentation conflicts are documented.
- This is a descriptive measurement audit. It does not estimate incidence or causal effects and does not extrapolate the 7-state 2024 cross-section to the United States.

## Repository layout

- `figures/` - 600 dpi PNG and TIFF figures, figure source CSVs, `figure_sources.json` manifest and verification result.
- `data/` - six derived Stage 2 panels, results and verification JSON, Stage 3 additional sensitivity results, official document snapshots, reference metadata, analysis plan and data dictionary, and `cache/ables/` with the 240 raw WHC JSON responses.
- `scripts/` - Stage 1 checks, Stage 2 panel building, analysis and verification, Stage 3 additional sensitivity and figures, and verification scripts. API keys are never stored in the repository. Original directory paths in the scripts are machine-specific; adjust the ROOT paths when running on another machine.

## Data source and caveats

The source data are publicly available from NIOSH Worker Health Charts at https://wwwn.cdc.gov/NIOSH-WHC/chart/ables-ab/exposure (Data Updated: March 2025; accessed 27 December 2026). ABLES counts depend on state participation, blood lead threshold (5, 10, 25 ug/dL), residence definition and data version; 2024 covers seven states only and the reason is not stated in retrieved public documents; the 2010 BLL>=10 start year is contested in official documents. Trend intervals are descriptive precision intervals; HC1, Newey-West and state fixed-effects sensitivity models are reported, and 6/7-cluster fixed-effects rows are exploratory.

## Reproducing the checks

- `python scripts/verify_figures_ables.py` (figure resolution, source CSV and manifest hashes).
- `python scripts/analyze_ables_stage2.py` (main Stage 2 analysis; 116 internal assertions).
- `python scripts/verify_ables_stage2.py` (independent Stage 2 verification; 10,208 assertions).
- `python scripts/stage3_additional_sensitivity.py` and `extend_stage3_sensitivity.py` (constant-state panels, state fixed effects, Newey-West, between-state dispersion).

## Repository contents

Total files: 312 (including 240 cached raw WHC ABLES JSON responses and `repo_manifest.json`). The repository contains no individual-level data.

## License

MIT License; see LICENSE.
