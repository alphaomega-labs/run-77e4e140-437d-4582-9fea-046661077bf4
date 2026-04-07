# Knowledge Notes: Sunspot Cycles, Climate Risk, and Social Conflict Causality

## 1) Scope and corpus status

This synthesis integrates 41 DOI-backed sources covering climate-conflict evidence, conflict-event data quality, panel-causal identification methods, forecasting systems, and solar-activity measurement/prediction. The objective is to support causal design for testing whether sunspot emergence, intensity, and duration influence social tensions and population harm in developing countries.

Core subdomains represented:
- Climate-conflict empirical and synthesis studies: [S001], [S002], [S003], [S005], [S006], [S007], [S017], [S041]
- Conflict-event datasets and measurement validity: [S018], [S019], [S020], [S036]
- Causal panel/event-study methodology: [S021], [S022], [S023], [S024], [S025], [S026], [S027], [S035], [S040]
- Forecasting and early warning systems: [S008], [S009], [S010], [S011], [S012], [S013], [S014], [S015], [S016], [S034]
- Solar activity and sunspot-cycle science: [S028], [S029], [S030], [S031], [S032], [S033]
- Climate baseline inputs and governance controls: [S037], [S038], [S039]

## 2) High-value factual anchors for downstream phases

### 2.1 Climate as a conflict risk factor is plausible but not dominant

- Synthesis and expert-elicitation evidence indicates climate variability can increase conflict risk, but institutional, economic, and political drivers are usually stronger first-order determinants ([S001], [S002], [S005]).
- This implies solar activity should be treated as a candidate risk modifier rather than a standalone primary driver.

### 2.2 Measurement choices can change sign/magnitude conclusions

- Event datasets differ in coding rules, actor definitions, and coverage; this can materially alter estimated conflict relationships ([S018], [S019], [S020], [S036]).
- Any main finding must be cross-validated at minimum on ACLED and UCDP GED with consistent temporal aggregation and event filters.

### 2.3 Causal panel design must avoid naive TWFE interpretation

- Staggered-adoption and dynamic-treatment heterogeneity can bias conventional TWFE/event-study coefficients ([S021], [S022], [S024], [S026]).
- Prefer group-time ATT estimands and robust event-study estimators with explicit identification checks ([S021], [S023], [S040]).

### 2.4 Solar signal definition is nontrivial

- Sunspot measurements were revised (Version 2.0), and forecast model performance is sensitive to record definitions and calibration ([S030], [S031], [S032], [S033]).
- Solar-exposure construction should therefore report alternative operationalizations (sunspot number, phase indicators, amplitude windows) to avoid specification fragility.

## 3) Equation and definition seeds linked to source IDs

These are reusable templates for methodology and notation harmonization.

### 3.1 Climate/conflict reduced-form templates

- Baseline panel structure from climate-conflict/economic-literature conventions:
  - `y_it = alpha_i + lambda_t + beta * ClimateShock_it + X_it'gamma + epsilon_it` ([S001], [S004], [S007])
- Interaction model for social-fragility moderation:
  - `conflict_it = alpha_i + lambda_t + beta * shock_it + psi * (shock_it * fragility_i) + epsilon_it` ([S006])

### 3.2 DID/event-study templates for staggered exposure windows

- Group-time ATT estimand:
  - `ATT(g,t) = E[Y_t(g) - Y_t(0) | G = g]` ([S021])
- Contamination-prone conventional event-study form (for diagnostic contrast):
  - `Y_it = alpha_i + lambda_t + sum_k beta_k D_it^k + epsilon_it` ([S022])
- Multiway cluster variance decomposition:
  - `V_hat = V_1 + V_2 - V_1,2` ([S025])

### 3.3 Solar forcing and sunspot definitions

- Radiative forcing approximation from TSI changes:
  - `DeltaF = ((1 - alpha)/4) * DeltaTSI` ([S028])
- International sunspot number definition:
  - `R = k(10g + s)` ([S029], [S033])

## 4) Comparator lineage and baseline design implications

Comparator stack for downstream experiment design:
- Baseline A (non-solar): socioeconomic + governance + weather controls with country and time fixed effects ([S002], [S004], [S038]).
- Baseline B (forecasting): established conflict warning models and lagged conflict dynamics ([S008], [S009], [S010], [S014]).
- Baseline C (climate-only): weather/climate covariates without solar variables to test incremental predictive value ([S003], [S037], [S039]).
- Proposed model adds solar terms incrementally to Baselines A-C and compares out-of-sample skill and ATT stability.

## 5) Assumption ledger for causal identification

Primary assumptions extracted from corpus:
- Exogeneity proxy assumption: short-run solar-cycle fluctuations are not driven by domestic political conflict conditions (methodological premise to be tested via placebo/lead checks; informed by [S028]-[S033]).
- Parallel trends / counterfactual assumptions for event-style estimands ([S021], [S022], [S026]).
- Measurement stability assumption for outcome coding across time/countries, explicitly stress-tested across ACLED/UCDP ([S018]-[S020], [S036]).
- No single-mechanism dominance assumption: economic stress, governance quality, and existing violence dynamics may mediate observed effects ([S002], [S005], [S006], [S017]).

## 6) Similarities and differences across papers

Similarities:
- Broad agreement that climate can shape conflict risk conditional on vulnerability and institutions ([S001], [S002], [S005], [S006]).
- Strong agreement in causal-method papers that naive TWFE is fragile under heterogeneity ([S021]-[S024], [S026]).
- Forecasting papers agree that data quality and uncertainty communication are central for operational use ([S010]-[S012], [S015]).

Differences:
- Climate-conflict magnitude differs across outcomes, regions, and model choices ([S001], [S007], [S017], [S041]).
- Event datasets disagree in event counts and coding resolution, yielding potential estimate divergence ([S019], [S036]).
- Solar literature emphasizes data revision and cyclical nonstationarity, which can shift inferred periodicity and predictive skill ([S030]-[S033]).

## 7) Limitations and uncertainty inventory relevant to this project

- Limited direct literature on sunspot-to-social-conflict causality specifically in developing-country panels (coverage gap despite broader climate-conflict evidence).
- Paywalled access constrained full-text extraction for part of the corpus; deep extraction is strongest for open-access core papers.
- Potential omitted-variable pathways remain extensive: macroeconomic shocks, governance transitions, spillover conflict dynamics, and reporting quality.
- Forecast gains from adding solar features may be modest even if in-sample associations exist ([S005], [S010], [S012]).

## 8) Practical extraction outputs for downstream use

- Structured source records with assumptions, claims, equations, and evidence atoms are stored in `knowledge/refs.jsonl`.
- Compact per-source lookup for fast retrieval is stored in `knowledge/source_index.json`.
- Full-text-extracted papers currently include:
  - `knowledge/pdfs/10_1038_s41586_019_1300_6.txt`
  - `knowledge/pdfs/10_1007_s10584_013_0868_3.txt`
  - `knowledge/pdfs/10_1007_lrsp_2015_4.txt`
  - `knowledge/pdfs/10_1007_s41116_020_0022_z.txt`
  - `knowledge/pdfs/10_1007_s11207_016_0969_z.txt`
  - `knowledge/pdfs/10_12942_lrsp_2010_6.txt`
  - `knowledge/pdfs/10_1177_0192512115622046.txt`

## 9) Immediate recommendations for next phases

- In `knowledge_distillation`, partition hypotheses into direct-solar, climate-mediated, and null-effect families.
- In `hypothesis_methodology`, lock ATT estimands and pretrend diagnostics before model fitting.
- In `experiment_design`, enforce dataset-robustness checks (ACLED vs UCDP GED), lag-window sweeps, and placebo windows around solar-cycle phase markers.


## Recovery Iteration Addendum (2026-04-07)

### Citation normalization and corpus reconciliation
- Normalized all bibliography strings to explicit full-author citations without placeholder `et al.` tokens.
- Reconciled authoritative corpus alignment across `knowledge/refs.jsonl`, `knowledge/source_index.json`, and `phase_outputs/knowledge_acquisition.json`.

### Newly added full-text sources
- **S042** (`https://doi.org/10.1007/s10113-023-02054-x`): Micro-level Uganda panel evidence that flood exposure raises support for violence; mediation checks show limited explanatory power of tested economic/governance channels.
- **S043** (`https://doi.org/10.1186/s40066-023-00447-z`): Household-level Ethiopia/Malawi causal estimates of conflict effects on food consumption scores with explicit fixed-effects and DiD equations; losses increase under conflict-climate compound shocks.

### Methodological carryover for downstream phases
- Significance: new micro-level evidence tightens mechanism framing from climate hazard to social-tension attitudes and food-security degradation.
- Assumption: mediation conclusions require sequential-ignorability diagnostics; DiD conclusions require credible treated/untreated comparability with fixed effects and shock controls.
- Comparator: baseline FE/OLS and modified DiD estimators should be benchmarked against modern staggered-treatment estimators in later design phases.
- Uncertainty and limitation: attitudinal outcomes are not equivalent to observed violence behavior; transferability across countries remains constrained.
- Appendix cue: preserve Eq. (1) and Eq. (2) notation seeds for manuscript appendix and robustness reporting templates.

## Iteration 4 Additions (Knowledge Acquisition Retry)

- `S044` adds trimmed aggregate ATT notation for staggered DID and clarifies weighting/composition assumptions needed for causal interpretation in event-time analysis.
- `S045` provides practical design guidance for decomposing staggered DID into valid 2x2 comparisons and avoiding contaminated treated-vs-treated contrasts.
- Combined relevance: these additions tighten comparator logic and appendix-ready robustness procedures for the planned panel/event-study causal workflow.

