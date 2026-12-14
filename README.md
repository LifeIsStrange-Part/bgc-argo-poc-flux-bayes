# BGC-Argo POC flux distribution

Log-normal models of particulate organic carbon (POC) flux at 100, 200, 500 and 900 m from BGC-Argo floats, with no
profile effect. Part of a Bayesian statistics course project. The method follows Edwards et al. (2026, GRL).

## Final state (2026-12-14)

The course project is finished. Everything needed to inspect the results is in this repository; nothing has to be rerun.

- **Start here:** [`presentation/result_collection/result_collection.ipynb`](presentation/result_collection/result_collection.ipynb) follows the talk (background, data, likelihoods, priors, fits, posterior results, model comparison, tables). Each figure is shown with the code that made it (data preparation, Stan models, fit calls, plotting); fits and other long steps run only with `RUN_EXPENSIVE = True`, otherwise the saved draws are loaded. `presentation/result_collection/fitted_models.py` loads the saved posterior draws and predicts ln F for new SST, Chl-a and pressure.
- **Workflow notebooks:** [`presentation/parts/`](presentation/parts) (`part-0` to `part-12`), one per step of the Bayesian workflow (build, simulate, fit, check, compare). All outputs are stored in the notebooks.
- **Tables:** posterior tables, convergence, percentiles per depth, p_B, WAIC/LOO, held-out scores, PIT, Bayes factors, BIC and K-S are in Part 8 of the same notebook; the CSV files are in `presentation/result_collection/tables/` (copies of `presentation/for_merlin/`).

### Main results, 651,590 bins of 100 dbar (100–1000 dbar), five likelihoods with depth

| Likelihood | BIC difference to best | LOO elpd difference to best (SE) | K-S D | Held-out log density per bin (71 floats, 67,958 bins) |
|---|---:|---:|---:|---:|
| log-normal | 56,243 | −28,137 (410) | 0.038 | −0.759 |
| Student-t | 24,049 | −12,030 (149) | 0.024 | −0.720 |
| skew-normal | 13,428 | −6,725 (369) | 0.018 | −0.712 |
| skew-t | 0 | 0 | 0.007 | no result |
| two log-normals | 1,559 | −708 (101) | 0.014 | −0.693 |

- All fits: 4 chains, 1000 + 1000 iterations, 0 divergent transitions, max R-hat ≤ 1.0092.
- r² of ln F is 0.486 for every model with depth; the single-bin model without depth (200–300 dbar) has r² 0.143.
- Sinking speeds 5 m/d (sPOC) and 74 m/d (lPOC); SST and Chl-a averaged over a 10-day window centred z/10 days before the profile.

### Repository layout

| Path | Content |
|---|---|
| [`steps/`](steps) | Exploration steps 0–16 (`step0-2_data_cleaning.ipynb` … `step16c_*.ipynb`) and their result tables (`step*.csv`) |
| [`presentation/parts/`](presentation/parts), [`presentation/common.py`](presentation/common.py) | Final workflow notebooks (Parts 0–12) and shared helpers |
| `presentation/fits/` | Bin table (`bins_100dbar.parquet`), posterior draws (`draws_*.npz`), summaries, posterior predictive replicates (`merlin_*.npz`), held-out scores |
| `presentation/figures/`, `presentation/for_merlin/` | Figures and tables of the final analysis |
| [`presentation/scripts_merlin/`](presentation/scripts_merlin) | Scripts for posterior predictive replicates, LOO, BIC/K-S, held-out refits; `logs/` holds their run logs |
| [`presentation/scripts_figures/`](presentation/scripts_figures) | Scripts for the warm-up demonstration runs, warm-up and trace figures, and predicted against observed |
| `presentation/slides_intro/`, `slides/` | Figure scripts and decks of the talk |
| `presentation/result_collection/` | Self-contained summary notebook with its own figures, tables and draws |
| `model/*.stan` | Stan models (log-normal, Student-t, skew-normal, skew-t, two log-normals); compiled executables are not included |
| `scripts/` | Data building: all-level data set, daily and windowed satellite covariates, inventories, lagged windows |
| `source/` | Input tables (per-depth concentrations, deep BBP, profile tags, covariates, Edwards et al. and Cael et al. 2018 comparison data) |
| `figures/`, `fits/` | Figures and posterior draws of steps 3–16 |

### Large data files (GitHub release)

Two files are larger than the GitHub file limit and are attached to the release
[`v1.0`](https://github.com/LifeIsStrange-Part/bgc-argo-poc-flux-bayes/releases/tag/v1.0). `python scripts/download_release_data.py` puts them in the repository root and checks their SHA-256.

| File | Size | Content |
|---|---:|---|
| `source_data_alldepths.parquet` | 1.9 GB | Every measured level of every profile, nothing removed |
| `cleaned_data_alldepths.parquet` | 1.6 GB | Levels passing the step 2 rules; input of `presentation/part-0_prepare_bins.ipynb` |

Both are written by `scripts/build_alldepth_dataset.py` from the per-profile level files, which are not included. The later notebooks read `presentation/fits/bins_100dbar.parquet` (in the repository), so the release files are only needed to rebuild the bin table.

### Reproducing after a fork or clone

```
git clone https://github.com/<you>/bgc-argo-poc-flux-bayes.git
cd bgc-argo-poc-flux-bayes
python3.10 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
python -m cmdstanpy.install_cmdstan --version 2.40.0      # Stan compiler; jf_skew_t needs CmdStan >= 2.35
python scripts/download_release_data.py                   # optional, 3.6 GB; see below
```

Notebooks and scripts change to the repository root themselves, so they run from their own folder wherever the repository is. What each check needs:

| To check | Run | Needs | Time |
|---|---|---|---|
| Every figure and table from the saved posterior draws | `presentation/result_collection/result_collection.ipynb` with `RUN_EXPENSIVE = False` | repository only, except the slide 7 figure (needs `cleaned_data_alldepths.parquet`) | estimated 30 min (not timed) |
| The bin table used by every fit | `presentation/parts/part-0_prepare_bins.ipynb` | `cleaned_data_alldepths.parquet` | about 10 min |
| A fit itself | `presentation/parts/part-5a` … `part-5f`, or `RUN_EXPENSIVE = True` in the result notebook | repository only | 1 min (5a) to 6 h (two log-normals) |
| Exploration steps 0–11, 14, 15 | `steps/step*.ipynb` | repository only | minutes each |
| Exploration steps 12, 13, 16 | `steps/step12…`, `step13…`, `step16…` | `cleaned_data_alldepths.parquet` | minutes to an hour each |

Not reproducible from this repository alone: `scripts/build_alldepth_dataset.py` and `scripts/extract_inventory.py` start from one CSV per BGC-Argo profile (the output of the BBP pipeline, not included), and `scripts/covariates_*.py` read OISST files and the CMEMS GlobColour product (free accounts; their outputs are in `source/covariates/`).

## Phase 1 (steps 0–4, 2026-11-04)

The sections below describe the first phase and are kept as written then.

## Data

| Quantity | Source |
|---|---|
| POC flux F, date, position | BGC-Argo floats: BBP converted to sPOC and lPOC concentrations by the existing pipeline (Galí et al. 2022) |
| Chl-a | Satellite, not the float: [Copernicus GlobColour](https://data.marine.copernicus.eu/product/OCEANCOLOUR_GLO_BGC_L4_MY_009_104/description), `cmems_obs-oc_glo_bgc-plankton_my_l4-gapfree-multi-4km_P1D` |
| SST | Satellite, not the float: [NOAA OISST](https://www.ncei.noaa.gov/products/optimum-interpolation-sst), daily |

- Flux: F = 5 × sPOC + 12 × lPOC, in mmol C m⁻² d⁻¹. The sinking speeds of 5 and 12 m/d are assumed, not measured.
- Each depth value is the arithmetic mean over ±10 dbar.
- Chl-a and SST are the same-day median in a ±0.5° box around the profile. `source_data_perdepth.xlsx` also holds 1° monthly means, which are not used in the notebooks.
- Edwards et al. use other products (OC-CCI v6 for Chl-a, Merged Hadley-NOAA/OI for SST) at 1° monthly resolution.

## Data cleaning

Rows left after each rule, applied in order:

| Rule | 100 m | 200 m | 500 m | 900 m |
|---|---:|---:|---:|---:|
| All profiles | 80,645 | 80,645 | 80,645 | 80,645 |
| F exists | 80,573 | 80,359 | 78,903 | 77,439 |
| Median BBP below 500 dbar ≤ 0.005 m⁻¹, or no data there | 80,462 | 80,248 | 78,792 | 77,331 |
| Same-day SST exists | 79,127 | 78,913 | 77,448 | 75,993 |
| Same-day Chl-a exists | 75,276 | 75,062 | 73,614 | 72,170 |

- lPOC is averaged over `zoo_excluded = 0` levels only; sPOC is averaged over all levels.
- The deep BBP rule removes whole profiles and is what removes the extreme values: without it the largest F is 1.7–7.6 × 10⁶, with it 298–852. The tail of deep BBP is continuous, so 0.005 is a choice, not a natural break.
- No low-value cut and no percentile cut are applied.

## Models

```
ln F ~ Normal(mu, sigma)
Step 3, per depth:  mu, ln sigma = linear in T, C, T C
Step 4, all depths: mu, ln sigma = linear in T, C, Z, T C, T Z, C Z
T = ln(SST + 2), C = ln(Chl-a), Z = ln(depth), each standardized
```

Stan NUTS, 4 chains, 1000 warm-up and 1000 sampling iterations, priors Normal(0, 5) on mu terms and Normal(0, 2) on ln sigma terms. All fits converged: R-hat ≤ 1.003, ESS above 2,300, no divergent transitions.

Differences from Edwards et al.: ln σ instead of σ is linear in the predictors, weakly informative priors, SST + 2 instead of SST + 1.79, same-day instead of monthly predictors, and four fixed depths.

## Results

| Per-depth model (step 3) | 100 m | 200 m | 500 m | 900 m |
|---|---:|---:|---:|---:|
| K-S with σ | 0.048 | 0.053 | 0.070 | 0.075 |
| K-S with σ = 0 | 0.426 | 0.300 | 0.223 | 0.221 |
| K-S with no predictors | 0.057 | 0.068 | 0.076 | 0.079 |
| Model / observed at P50 | 1.03 | 1.02 | 1.02 | 1.02 |
| Model / observed at P99 | 0.78 | 0.78 | 0.71 | 0.73 |
| Model / observed at P99.9 | 0.49 | 0.37 | 0.31 | 0.28 |
| r², σ = 0 | 0.01 | 0.08 | 0.09 | 0.09 |
| Within ±30%: model | 56.4% | 64.7% | 68.7% | 67.6% |
| Within ±30%: depth median only | 57.0% | 63.8% | 66.6% | 65.0% |

1. **Distribution:** the main body is reproduced. P1–P95 are within ±30%.
2. **Upper tail:** it is not reproduced. P99 is 22–29% too low and P99.9 is 51–72% too low.
3. **Why the distribution fits:** mainly because the flux is close to log-normal. One mean and one SD per depth, taken from the POC data, already give K-S 0.06–0.08. SST and Chl-a improve it by 0.004–0.015.
4. **Individual values, within one depth:** SST and Chl-a explain 1–9% of the variance of ln F, and the model is almost no better than one median per depth.
5. **Individual values, all depths together:** depth does most of the work.

   | Prediction | Within ±30% | Typical error factor | r² |
   |---|---:|---:|---:|
   | One median, no depth | 20.7% | 1.92 | −0.01 |
   | One median per depth | 63.1% | 1.25 | 0.750 |
   | Per-depth model | 64.3% | 1.24 | 0.767 |
   | All-depth model | 61.1% | 1.26 | 0.750 |

6. **Against Edwards et al.:**

   | | This work (step 4) | Edwards et al. |
   |---|---:|---:|
   | Observations | 296,122 | 12,936 |
   | K-S with σ / σ = 0 | 0.040 / 0.138 | 0.044 / 0.12 |
   | r with σ / σ = 0 | 0.75 / 0.87 | 0.45 / 0.68 |
   | SST, Chl-a, depth effect on μ | 0.04, 0.10, −0.73 | 0.39, 0.73, −0.73 |

   Our SST and Chl-a effects are clearly smaller than those they report. Each effect is per 1 SD of the predictor in its own data set, so the exact ratio cannot be read from these numbers. Our r comes mostly from four widely spaced depths, and they do not report how much of their r comes from depth alone.

## Limits

- All numbers in the notebooks are in-sample. Earlier random 90/10 splits gave similar values (K-S 0.049–0.079), but those splits share floats between training and test data.
- There is no float effect, so profiles of one float are treated as independent and posterior widths are too narrow.
- The results for σ and the upper tail change with the sinking speeds. With 5 and 74 m/d, median σ is 0.53–0.68 and K-S at 500 and 900 m falls to about 0.035, while the P99 ratio drops to 0.62–0.72. This run is not in this repository.
- Same-day Chl-a is missing mostly at |lat| > 50°, so high latitudes are under-sampled.
- Each profile appears up to four times in step 4.
- The density scatter in `steps/step4_pooled_fit.ipynb` has a colour scale that saturates at 800, while the largest count is 10,202.

## Open tasks

1. **Unseen floats:** hold out whole floats and check whether the results hold.
2. **Weak SST and Chl-a:** try monthly satellite values, Chl-a from days or weeks earlier, or the float's own temperature and chlorophyll. The float chlorophyll needs care: check that adjusted values are used, because the existing pipeline stored raw ones.
3. **Flux values:** compare with sediment trap data, and test other sinking speeds.
4. **Upper tail:** try a heavier-tailed distribution, e.g. Student-t.
5. **Profile effect:** is a high profile high at all depths, and does this capture the highest values?

## Files

| File | Content |
|---|---|
| `steps/step0-2_data_cleaning.ipynb` | Source data, raw distributions, data cleaning |
| `steps/step3_fit_model.ipynb` | One model per depth |
| `steps/step4_pooled_fit.ipynb` | All depths in one model, comparison with Edwards et al. |
| `source_data_perdepth.xlsx` | Per-depth values and profile information (README sheet explains the columns) |
| `cleaned_data.csv` | The rows used in the fits |
| `source/` | Input tables for step 0: per-depth concentrations, deep BBP, profile tags, SST and Chl-a |
| `model/` | Stan model |
| `fits/`, `figures/` | Posterior draws and figures |

## Running the notebooks

They change to the repository root themselves; run them in order. Steps 3 and 4 need CmdStan, and they refit the models, so they take several minutes per fit.

```
pip install numpy pandas scipy matplotlib seaborn cmcrameri openpyxl xlsxwriter cmdstanpy ipykernel
python -m cmdstanpy.install_cmdstan
```

The per-level profile files are not included: `source/` starts from ±10 dbar window means.
