# TREMORSHIELD: Research Foundation and Technical Evidence Audit

**Purpose.** This document records the research concept, mathematical methods and evidence available for a planned ICHCSC 2027 Human-Centric Computing paper. It is an evidence audit, not a claim of clinical validation or complete desktop deployment. Statements below distinguish code, archived reports, local candidate artifacts, and proposed work.

**Inspection snapshot.** The active checkout is `feature/adaptive-kalman-desktop` at `a64133da89ba535c8e134755ade8387bae62bd5a`; `main` is at `78d89407996061f6344a0f5d6381f827e2c36dbd`. The active branch contains later Phase 06 and desktop implementation; `main` has placeholder Phase 06/07 scaffolding. The working tree was clean before this new report. Git commands required a per-command safe-directory setting because the checkout owner differs from the execution identity; no Git configuration was changed.

**Evidence labels.** “Implemented” means source exists. “Verified” means a named automated test or deterministic experiment exercised it. “Candidate evaluation” means an extant result table reports evaluation, but provenance is incomplete. “Proposed” means an intended component without an operational implementation. Native Windows and live-user behavior are not established by portable synthetic tests.

## 1. Research problem and motivation

TREMORSHIELD is intended to reduce unintended cursor displacement while preserving voluntary motion. A cursor driven directly by noisy hand movement may oscillate around the desired trajectory; suppressing every rapid change with one fixed smoothing strength can also delay intentional movement, impair target acquisition, or overshoot after a stop. This creates a responsiveness–stability trade-off. Context such as navigation, clicking, dragging and idle could help select different operating points, while user calibration could set bounded starting parameters.

The scientifically defensible framing is a **proposed context-aware assistive cursor stabilization framework**. It combines established elements—kinematic features, a task classifier, Kalman estimation, exponential smoothing, and calibration—under an intended coordinating policy. The combination alone is not a demonstrated novelty. A potential contribution is an empirically validated method that uses task context and individual calibration to trade off cursor stability and voluntary responsiveness, with transparent safety and performance measures. That contribution remains a hypothesis until tested with people and an integrated live system.

The intended flow is:

```text
timestamped cursor events
  → causal motion/window features
  → four-class interaction classifier
  → context/intent confidence policy (ICS is not implemented)
  → bounded adaptive filtering and optional smoothing
  → cursor output
```

| Element | Evidence/status |
| --- | --- |
| Motion metrics and offline feature-window extraction | Implemented in separate project phases; desktop/live feature parity is blocked by coordinate and extractor-interface questions. |
| Random Forest task classification | Training script, notebook output, local artifacts and candidate test evaluation exist; exact artifact-to-training-run provenance is not established. The predicted target is a task class, not a tremor label or direct intent confidence. |
| Standard Kalman, residual-adaptive Kalman, context policy, EMA baseline | Implemented and covered by portable tests/replay experiments. Parameter choices remain experimental. |
| Calibration and bounded personalization | Implemented as explicit offline calibration and starting-parameter estimation; only synthetic fixtures are reported. |
| Interaction Confidence Score (ICS) | Deferred. No defined score or calculation exists. `FilterResult.confidence_score` is optional and currently `None`. |
| Windows hook and desktop shell | Implemented in the active branch, but native hook/output behavior has not been established by the portable filtering experiments. Do not claim end-to-end real-time validation. |

## 2. Synthetic tremor mathematical model

The synthetic generator adds a one-dimensional oscillatory displacement along the normal to an intended path. It does not model independent x/y oscillators or a mixture of frequencies within a single trial. For event (i), define the clipped stochastic envelope (r_i) by an Euler–Maruyama-like discrete Ornstein–Uhlenbeck update:

\[
r_0=\operatorname{clip}(U(0.3,0.9),r_{\min},r_{\max}),\qquad
r_i=\operatorname{clip}\left[r_{i-1}+\theta(\mu-r_{i-1})\Delta t_i+\sigma\sqrt{\Delta t_i}\,\epsilon_i,\ r_{\min},r_{\max}\right],
\]

where (\epsilon_i\sim\mathcal{N}(0,1)), (\theta=1/\tau), (\tau=0.20\,s), (\mu=0.55), (\sigma=0.55), (r_{\min}=0.05), (r_{\max}=1.0), and (\Delta t_i=\max(dt_i,10^{-4}\,s)). The scalar disturbance is

\[
s_i=A r_i\sin(2\pi f t_i+\phi),
\]

with (A\in\{2,4,6,8\}\) pixels, (f\in\{4,6,8,10\}\) Hz, a trial-level random phase (\phi\), and local elapsed time (t_i) in seconds. The code samples one frequency and amplitude per tremor-assigned trial, rather than a changing frequency. Configured pipeline seed is 42; deterministic per-trial generators are derived from a SHA-256 key over seed offset and participant/session/trial identity. Actual experiment runners also use explicit seeds (the Phase 06 replay reports use 2027).

For ground-truth pixel path (p_i=(x_i,y_i)), the generator computes velocity using safe intervals and forms a unit normal (n_i=(-v_{y,i}/\|v_i\|,v_{x,i}/\|v_i\|)). If speed is below (10^{-6}\) px/s, it carries the last valid normal forward; leading undefined directions use ((0,1)). The observed position is

\[
\tilde p_i=p_i+s_i n_i
\]

for move, press, release and double-click event rows assigned tremor. Coordinates are stored normalized by screen width/height in the injection table, so pixel offsets are divided by each corresponding screen dimension before adding. Clipping to ([0,1]) is commented out and not performed. Non-tremor rows retain the input path. See `03_SYNTHETIC_TREMOR_GENERATION/src/tremor_model.py::generate_tremor`, `::_unit_normals`, `src/injection.py::inject_tremor_into_trial`, and `src/config.py`.

The model is a useful controlled perturbation, not a physiological tremor model. It assumes a sinusoid, a scalar frequency and phase per trial, a smooth stochastic amplitude envelope, and a displacement perpendicular to intended motion. It omits independently varying axes, harmonics or frequency drift, intermittent bursts, physiological/neurological diversity, device noise, and an empirical distribution fitted to consented tremor recordings. The amplitude/frequency ranges are generator settings, not evidence that all users fall within them. Synthetic perturbations support algorithm stress tests; they do not establish clinical validity.

The Phase 03 pipeline divides participants (configured 80/20) before window construction, assigns tremor to a seeded fraction of train trials (70%) and all selected test trials (100%), then recalculates observed kinematics. The Random Forest target remains the task label. `tremor_status` is metadata and is explicitly excluded from model inputs; the classifier is not trained to detect tremor.

## 3. Motion features and feature windows

### 3.1 Causal kinematics

The collection and Phase 03 code compute first differences from consecutive positions and times. With (\Delta t_i>0\):

\[
\Delta x_i=x_i-x_{i-1},\quad \Delta y_i=y_i-y_{i-1},\quad
v_{x,i}=\Delta x_i/\Delta t_i,\quad v_{y,i}=\Delta y_i/\Delta t_i,\quad
v_i=\sqrt{v_{x,i}^2+v_{y,i}^2}.
\]

The Phase 03 recalculator defines scalar acceleration as signed speed difference divided by elapsed time, (a_i=(v_i-v_{i-1})/\Delta t_i), not vector acceleration magnitude. Direction change is an absolute wrapped heading difference in ([0,\pi]); zero/undefined velocities require guarded handling. These formulas have units of coordinate-units/s, coordinate-units/s² and radians. They are not jerk: no jerk field occurs in the published 46-feature order. See `03_SYNTHETIC_TREMOR_GENERATION/src/features.py::recalculate_features` and `05_ML_MODELS/common/windowing.py`.

### 3.2 Window policy and exact feature order

The offline windowing constants are confirmed in source: 500 ms window, 100 ms stride, minimum five events, and minimum observed span 200 ms. Windows use sorted timestamps with inclusive start and exclusive end; adjacent normal windows overlap by 400 ms. A trial shorter than 200 ms becomes one window only when it has at least five events. Timestamp units must be explicitly declared as seconds or milliseconds. Feature calculations sort event time stably, rebuild button state causally on the full trial, and then slice windows.

The Random Forest schema is exactly the following 46 columns in order, from `05_ML_MODELS/models/feature_columns.json`:

| Group | Ordered names | Formula / units / interpretation |
| --- | --- | --- |
| Window and event counts (6) | `window_duration_sec`, `n_events`, `n_move_events`, `n_press_events`, `n_release_events`, `n_double_click_events` | Time span in seconds and integer row/event counts. |
| Speed (6) | `velocity_mean`, `velocity_std`, `velocity_median`, `velocity_p10`, `velocity_p90`, `velocity_max` | Population standard deviation and percentiles of scalar speed; coordinate-units/s. |
| Axis velocity (4) | `vx_mean`, `vx_std`, `vy_mean`, `vy_std` | Means and population standard deviations; coordinate-units/s. |
| Displacement increments (4) | `dx_mean`, `dx_std`, `dy_mean`, `dy_std` | Means and population standard deviations; coordinate units/event. |
| Acceleration (5) | `acceleration_mean`, `acceleration_std`, `acceleration_median`, `acceleration_p90`, `acceleration_max` | Statistics of signed scalar acceleration; coordinate-units/s². |
| Direction change (4) | `direction_change_mean`, `direction_change_std`, `direction_change_median`, `direction_change_p90` | Absolute heading change statistics; radians. |
| Path geometry (3) | `path_length`, `net_displacement`, `path_straightness` | (L=\sum_j\sqrt{dx_j^2+dy_j^2}); (D=\sqrt{(\sum_j dx_j)^2+(\sum_jdy_j)^2}); (D/L), NaN if (L=0). Coordinate units. |
| Pauses and spatial spread (5) | `pause_ratio`, `x_std`, `y_std`, `x_range`, `y_range` | Pause threshold is (v\le0.1\,\mathrm{median}(v>0)); if no positive speed, ratio 1; if no valid speeds, NaN. Position standard deviations/ranges in coordinate units. |
| Button state (9) | `held_fraction`, `held_at_start`, `held_at_end`, `n_button_changes`, `hold_duration_end`, `time_since_press_end`, `time_since_release_end`, `path_while_held`, `held_move_ratio` | Reconstructed press/release state, capped time-since values at 5 s; movement path while held and ratio to path. |

For aggregate fields, implementation uses NumPy mean, population standard deviation (`ddof=0`), median, percentile, max and finite-value filtering. Missing/invalid feature values become NaN; the fitted ML pipelines use median imputation. When no valid source values exist, the feature extractor returns NaN (event counts default to zero when the event field is absent). Infinite model inputs are replaced with missing values. SVM additionally standardizes; Random Forest does not.

No jerk, spectral energy, frequency, tremor amplitude, coordinate normalization, or screen/DPI correction is among the 46 model features. The candidate feature table uses mouse-event and coordinate-derived quantities; a coordinate scale change affects speed/acceleration, displacement, path, spread, and ranges. Translation alone cancels out of relative differences and ranges, except absolute position is used internally to calculate spread (translation invariant mathematically). The browser collector obtains `MouseEvent.clientX/clientY` (viewport-relative CSS coordinates); the Windows hook reports physical desktop pixels. No proven scale conversion or matching training-side DPI policy is established. Negative desktop origins add a translation and do not themselves change relative kinematics, but screen scale, CSS zoom, device-pixel ratio and sampling differences can. **The current offline extractor cannot yet be asserted feature-equivalent to live Windows events.** The Stage 8.4 desktop builder was blocked rather than reimplementing an approximate extractor.

## 4. Random Forest training methodology and available results

### 4.1 Dataset and label semantics

The project’s root `docs/LOCAL_DATASET_MANIFEST.md:L1-L32`, `L117-L137` records an anonymized/cleaned candidate with 555,321 rows, 66 participants and nine original task values. It records that collection source, source version/date, consent and redistribution permission are unknown. The combined archive was already cleaned/combined rather than untouched participant recordings. The original tasks are mapped to four classes: `fast/normal/slow → Navigation`; `click/double_click/precision/target_selection → Clicking`; `drag → Dragging`; `idle → Idle`. There are semantic questions in that grouping (e.g. target selection, precision and the 2,444-row “idle” category contains mouse-move and button events). The mapping is a task label proxy, not independently annotated intention or tremor.

The manifest recorded candidate four-class window CSVs of 103,778 training windows (53 participants) and 28,404 test windows (13 participants), with no participant overlap. Their reported label counts are train: navigation 45,490, clicking 35,271, dragging 12,538, idle 10,479; test: navigation 11,287, clicking 10,631, dragging 3,461, idle 3,025. The manifest records hashes for both, but **at this inspection the train CSV and cleaned source CSV are absent from the checkout; the test CSV and Random Forest artifact are present locally and ignored by Git**. The manifest’s figures are historical local-workspace evidence, not a fresh recomputation here. The current four-class feature-table generation lineage and exact relationship to the cleaned archive have not been confirmed.

The notebook `05_ML_MODELS/experiments/TremorShield (1).ipynb` has saved Colab-style output and a training/evaluation workflow; the provenance audit discusses path/output mismatch at `05_ML_MODELS/experiments/historical_training_provenance_audit.md:L40-L61`. However, the historical audit found its input paths (`data/processed/...`) do not match the currently documented candidate windows, those present-day processed files are historical five-class/47-column outputs, and the notebook neither stores input hashes/split manifests nor exports the artifact inspected here. The user reports that the Random Forest was trained on Google Colab; the repository does not prove which exact Colab run, inputs, code revision, package environment or artifact hash produced the local `.joblib`. Accordingly, describe it as “reported as trained in Google Colab; repository training provenance incomplete,” not as independently reproduced Colab training.

### 4.2 Implemented script and model

`05_ML_MODELS/scripts/train_all_4_models_task_classification.py` takes explicit train and test CSV paths. It normalizes the four display labels, drops rows missing target labels, checks participant disjointness and consistent numeric features, excludes IDs, target, tremor status, task and window metadata, replaces infinities with NaN, and places median imputation inside model pipelines. The script defines four classifiers. Random Forest configuration is `n_estimators=300`, `max_depth=None`, `min_samples_split=2`, `min_samples_leaf=1`, `class_weight='balanced_subsample'`, `random_state=42`, `n_jobs=-1`; no separate criterion override appears, so scikit-learn default Gini is used. There is no hyperparameter search/cross-validation in this script. A forest vote can be written (\hat y=\mathrm{mode}_{m=1}^{M} h_m(x)), with bootstrap/tree feature randomness reducing correlation among individual tree errors (Breiman, 2001). That describes the classifier, not evidence of deployment.

### 4.3 Candidate artifact evaluation (not a verified historical training score)

The project’s `05_ML_MODELS/experiments/historical_training_provenance_audit.md:L100-L124`, `L220-L225` reports a fresh inference/evaluation of four local fitted artifacts against the local candidate four-class test table, without retraining. The Random Forest result is accuracy **0.941804**, balanced accuracy **0.915353**, macro precision **0.954650**, macro recall **0.915353**, macro F1 **0.931007**, weighted F1 **0.939962**, MCC **0.9138**, Cohen’s (\kappa=0.9129), (n=28{,}404). Per class (precision / recall / F1; support): Clicking .929926/.954943/.942268; 10,631; Dragging .953374/.726669/.824725; 3,461; Idle 1/1/1; 3,025; Navigation .935301/.979800/.957033; 11,287. The confusion matrix (actual rows, predicted columns in Clicking, Dragging, Idle, Navigation order) is:

```text
             Clicking  Dragging  Idle  Navigation
Clicking        10152        35     0         444
Dragging          625      2515     0         321
Idle                0         0  3025           0
Navigation         140        88     0       11059
```

This is **candidate artifact evaluation**, not a verified canonical benchmark or confirmed metric from the exact Colab training run. The audit notes that displayed notebook/screenshot metrics match this evaluation to reported precision, but input hashes and run identity are missing; candidate windows overlap in time, so they are not independent observations. Participant disjointness helps limit person-level leakage, but it does not resolve unknown source lineage, label validity or the effective dependence among windows. No documented cross-validation or independent external dataset evaluation is available. Perfect Idle scores merit specific audit due to the small class and label construction. The weaker Dragging recall also warrants targeted analysis. Do not call the reported accuracy a clinical/user outcome, real-time accuracy, or proof of generalization.

Other current candidate artifact results in the same audit: KNN accuracy .800591 / macro F1 .736052; Logistic Regression .928003 / .911564; linear SVM .904063 / .854601. They are only contextual candidate evaluations; RF was selected according to macro F1 metadata. Existing per-model historical metric exports contain five classes, including `target_selection`, and are not comparable to the four-class table above. Training time and trustworthy feature-importance values are not established by the audited outputs for the exact artifact/run; do not invent them.

## 5. User-specific movement profiling

`calibration.py` defines explicit baseline, precision, general and stationary tasks. It validates sample counts, timing regularity and task quality; reports speed percentiles, acceleration, position variability, direction consistency, stationary per-axis variance, and optional explicitly configured spectral descriptors. It does not diagnose a movement disorder or classify tremor. The spectral diagnostic requires a supplied frequency band and adequate regular sampling; its example 5–7 Hz probe is not a clinically established band.

`personalization.py::estimate_personalized_parameters` converts reliable calibration metrics into **initial** filter values within bounds. Specifically, reliable baseline median speed v_b sets Q_0 = clip(Q_default * clip(sqrt(max(v_b / v_ref, 10^-6)), 0.75, 1.25), Q_min, Q_max); the baseline speed also becomes the policy speed reference after clipping to 10–2,000 px/s. Reliable general (p90) speed sets initial velocity variance to clipped ((v_{90})^2). Measurement noise (R_0) is adjusted only when stationary and precision tasks are reliable and precision variability is at most 3 px; it uses the mean of stationary x/y variances scaled relative to default measurement noise and clipped to a 0.5–1.0 multiplier. Unreliable measures retain defaults. Safety limits include process noise 25–10,000, measurement/position variance 0.25–100 px² and initial velocity variance 100–40,000 px²/s². Exact default and override sources are recorded on the resulting profile.

Profiles are generated after user-initiated calibration and persisted through Phase 06 APIs; they provide bounded initialization and do not continuously learn. This is operational code, but the report’s synthetic validation is not evidence that the inferred settings improve real-user control. Generalization, test–retest stability, calibration burden, accessibility, user consent/data retention, and whether a particular statistic should tune a particular covariance remain open research questions.

## 6. Interaction Confidence Score (ICS)

There is **no implemented ICS equation, feature list, coefficient set, normalization, threshold, or validation**. The code’s optional `confidence_score` contract validates `[0,1]` if a value is supplied, but the standard KF, RSA-KF and EMA return `None`. The deferred decision is deliberate: there are no defined ground-truth labels for confidence, outcomes for calibration, or agreed semantics.

An ICS could eventually represent confidence that current motion/context evidence warrants a particular adaptation, but it must not be conflated with Random Forest class probability. Classifier probability concerns class prediction under its training distribution; a control confidence score needs a stated target, calibrated reliability, and decision consequences. A future study would need an independently specified construct, pre-registered formula or learned calibrator, calibration/held-out protocol, thresholds selected from safety/user outcomes, and analysis of whether it improves performance over context and innovation alone. Until then, ICS is a proposed module and must not appear as a functioning part of the method.

## 7. Standard and adaptive Kalman filtering

### 7.1 Standard filter

The implementation in `filters/kalman.py::StandardKalmanFilter` uses the constant-velocity state

\[
x_k=[x_k,y_k,v_{x,k},v_{y,k}]^T,\quad z_k=Hx_k+v_k,\quad H=\begin{bmatrix}1&0&0&0\\0&1&0&0\end{bmatrix}.
\]

For actual interval (\Delta t), (F_k=\begin{bmatrix}1&0&\Delta t&0\\0&1&0&\Delta t\\0&0&1&0\\0&0&0&1\end{bmatrix}). The continuous white-acceleration process-noise density (q) (px²/s³) gives, independently on x/y position–velocity pairs,

\[
Q_k=q\begin{bmatrix}\Delta t^3/3&\Delta t^2/2\\\Delta t^2/2&\Delta t\end{bmatrix},\qquad R_k=rI_2,
\]

where (r) is measurement position variance in px². Prediction and correction are

\[
\hat x^-_k=F_k\hat x_{k-1},\;P^-_k=F_kP_{k-1}F_k^T+Q_k,\;
\nu_k=z_k-H\hat x^-_k,\;S_k=HP^-_kH^T+R_k,\;K_k=P^-_kH^TS_k^{-1},
\]
\[
\hat x_k=\hat x^-_k+K_k\nu_k,\qquad P_k=(I-K_kH)P^-_k(I-K_kH)^T+K_kR_kK_k^T.
\]

The implementation solves the linear system instead of forming (S^{-1}), uses the Joseph covariance expression, and checks finite values, symmetry and positive semidefiniteness. On initialization, position is the first measurement, velocity is zero, and default covariance diagonal is ((25,25,10000,10000)) in corresponding position/velocity variance units. Parameter defaults are configuration inputs, not validated user-optimal values.

### 7.2 Residual-adaptive filter

`AdaptiveKalmanFilter` translates the RSA-KF method of Chen and Tu (2022) to TREMORSHIELD’s two-dimensional constant-velocity state and variable time steps. Let (\epsilon_k=\|\nu_k\|_2) and (\sigma_k=\sqrt{\operatorname{tr}(R_k^-)/2}). The code computes

\[
\Omega_k=\begin{cases}1,&\epsilon_k\le\sigma_k\\\sigma_k/\epsilon_k,&\epsilon_k>\sigma_k.\end{cases}
\]

The measurement covariance candidate blends the re-based previous covariance with an outer product of the previous posterior residual and previous corrected covariance contribution, then bounds eigenvalues relative to base (R). In code notation, (R_k=\Omega_kR_k^-+(1-\Omega_k)R_{target,k}); exact terms are derived in `_step` and cited below. The (Q) candidate blends prior scaled (Q) with (K_k\mu_k\mu_k^TK_k^T), then projects the candidate to a scalar trace scale of the existing continuous-white-acceleration (Q(\Delta t)) template. Q scale is clipped to [0.05,20]; R eigenvalue scale to [0.25,25]. Joseph covariance update and numerical reset checks are retained.

The paper’s equations derive adaptive (Q) and (R) for a fixed-step target-tracking model. TREMORSHIELD keeps its cursor state/actual-(dt) model and uses a scalar-trace projection for (Q); this projection is a repository-specific adaptation, not the paper’s exact full-matrix recurrence. The adaptive filter uses prediction residual and covariance recursion. It does **not** directly consume a tremor spectrum, speed, ML label, ICS or user identity. Those external inputs affect only the surrounding context policy or safe initialization when used there.

### 7.3 Context-dependent parameter policy

`ParameterPolicy` maps four canonical labels to provisional multipliers, plus movement speed. Defaults in source: navigation (Q,R) multipliers 1.0/1.0; clicking 1.15/0.90; dragging 1.40/0.75; idle 1.0/1.0. With (u=\min(v/v_{ref},2)), speed gain (g=0.5), the intended targets for active labels are (Q^*=\operatorname{clip}(Q_0m_Q(1+gu))) and (R^*=\operatorname{clip}(R_0m_R/(1+gu))). Without an active label or in idle, base (Q,R) are retained. Per-update relative changes are capped at 10%; new context requires three distinct fresh prediction confirmations. Unknown/stale/missing contexts fall back safely. These factors are hypotheses, not user-tested constants, and may produce increased responsiveness as speed rises; their impact needs trade-off evaluation.

The policy can consume scripted/manual/simulated contexts. Stage 8.2 freshness handling prevents repeatedly consuming one prediction as multiple confirmations. A prediction provider and asynchronous inference scaffolding exist, but the desktop’s live feature builder is unresolved and there is no claim of the trained model supplying real live contexts.

## 8. Robust Kalman reference comparison

The reference specifically identified in Phase 06 is Chen & Tu’s RSA-KF, “Robust self-adaptive Kalman filter with application in target tracking,” *Measurement and Control* 55(9–10), 935–944 (2022), DOI [10.1177/00202940221083548](https://doi.org/10.1177/00202940221083548). It proposes simultaneous residual-driven adaptation of process and measurement covariance, with an adaptive factor based on innovation magnitude and measurement uncertainty. The paper evaluates a three-dimensional constant-acceleration target-tracking model; it does not demonstrate cursor tremor reduction.

| Aspect | Chen & Tu RSA-KF paper | TREMORSHIELD implementation |
| --- | --- | --- |
| State model | Paper’s target-tracking state and fixed sampling formulation | 2D cursor position/velocity ([x,y,v_x,v_y]); variable observed (dt) |
| Noise adaptation | Recursive adaptive covariance equations for Q and R | Residual-driven R blend; Q candidate projected by trace to scalar CV white-acceleration template |
| Robustness mechanism | Adaptive factor from innovation magnitude vs uncertainty; simultaneous covariance updates | Same conceptual residual factor; explicit eigenvalue/scale bounds and numerical checks |
| Outlier rejection | Not a hard event-dropper; adapts noise influence | Does not discard input samples; adjusts covariance weighting |
| Context / user adaptation | Not part of cited method | Separate policy adjusts base scalar Q/R; personalization supplies bounded initial parameters |
| Validation | Target-tracking experiments reported in paper | Seeded synthetic cursor scenarios only; no equivalence or efficacy claim |

Another relevant but distinct assistive precedent is Raya et al. (2012), *A Robust Kalman Algorithm to Facilitate Human-Computer Interaction for People with Cerebral Palsy, Using a New Interface Based on Inertial Sensors*, *Sensors* 12(3), 3049–3067, DOI [10.3390/s120303049](https://doi.org/10.3390/s120303049). That system characterizes involuntary movement using inertial sensing and applies a Huber M-estimator robust KF in an interface evaluated with people with cerebral palsy. It is not this project’s RSA-KF implementation, and its users, sensing modality and setup differ. Rocon, Miranda and Pons’ TechFilter (2006), *Technology and Disability* 18(1), 3–8, DOI [10.3233/TAD-2006-18101](https://doi.org/10.3233/TAD-2006-18101), is a mouse-cursor tremor-filtering precedent involving voluntary/involuntary movement distinction; it should be cited as related work rather than evidence for TREMORSHIELD.

## 9. EMA and hybrid stabilization

`filters/ema.py::EmaFilter` is an independent coordinate smoother, not a post-Kalman stage. At reference interval (\Delta t_{ref}=1/60\,s), the parameter (\alpha\) weights the new observation. For actual elapsed interval (\Delta t),

\[
\alpha_{eff}=1-(1-\alpha)^{\Delta t/\Delta t_{ref}},\qquad
y_k=\alpha_{eff}z_k+(1-\alpha_{eff})y_{k-1}.
\]

The first sample and a timestamp-gap reset pass through as the starting position. The comparison harness evaluates raw, EMA, standard KF, RSA-KF and context-aware adaptive paths separately. The currently implemented comparison is not a serial hybrid such as Kalman→EMA; final coordinates come from the selected filter strategy. Combining filters should be a separate experiment because cascade order changes phase lag and response.

## 10. Complete framework formulation and operational boundary

If the intended end-to-end method is eventually validated, let (w_k) be the event window, (\phi(w_k)\in\mathbb R^{46}) the exact agreed schema, and (c_k=f_{ML}(\phi(w_k))\) the four-class prediction. A context policy may combine a fresh context, motion metrics (m_k), and calibrated user parameters (\psi_u) into bounded (Q^*_k,R^*_k). The adaptive state estimator then computes

\[
\hat x_k=\operatorname{RSAKF}(z_{1:k},Q^*_k,R^*_k),\quad
z_k=[x_k,y_k]^T.
\]

An optional confidence term (\gamma_k=\operatorname{ICS}(w_k,c_k,m_k,\ldots)\) is **only a placeholder concept**; there is no basis to specify its function or to include it in an operational equation. Likewise an optional EMA output could be (y_k=\alpha_{eff}z_k+(1-\alpha_{eff})y_{k-1}), but the present filters are alternatives and not a hybrid cascade. The currently operational Phase 06 path is sample→motion metrics→selected filter; context policy is usable with scripted/manual providers, and personalization can configure initial values. A real prediction source/desktop feature parity and ICS are not operational. Cursor output is a separate Windows I/O concern and has not been validated as a complete end-to-end adaptive classifier system.

## 11. Experimental methodology and available evidence

Phase 06 contains deterministic seeded replay and result JSON for standard comparisons, RSA-KF/context comparisons, Stage 4 validation, and Stage 6 personalization. Synthetic trajectories include stationary noise, generated tremor, straight/diagonal/curved, direction changes, fast/slow, drag-like movement, pauses/holds, irregular sampling, timestamp gaps and context transitions. The metrics include output-to-intended RMS Euclidean error, tracking lag from a bounded time-shift search, overshoot when an intended final hold exists, plus filter residual/stability diagnostics and local update timing. Raw input is a useful comparator; for a clean trajectory where observed equals intended, zero raw error is a property of the fixture, not a filter failure.

The Stage 4 result file (seed 2027; 19 synthetic scenarios) reports synthetic-tremor RMS position error in pixels: raw 0.672, EMA 4.496, standard KF 0.351, RSA-KF 0.378, context-aware adaptive 0.410. For fast intentional motion the corresponding values are 0.000, 18.679, 0.796, 3.319, 2.753; for sudden movement-and-hold 0.000, 12.550, 14.745, 19.847, 17.291. These examples demonstrate scenario-dependent tradeoffs and can be used as reproducible simulation evidence, subject to exact result-generation/environment caveats. They do not show that adaptive filtering beats standard KF, and no aggregate universal winner should be claimed. Stage 6 results likewise compare calibration-seeded parameters under deterministic fixtures and show both improvements and regressions by scenario; they are not user-specific efficacy results.

The project reports local update timing around 1 ms/update in some synthetic runs; this depends on host Python/NumPy, excludes native hook scheduling, Qt, asynchronous inference, Windows `SendInput`, and end-to-end queueing. It is not a real-time latency guarantee. Recorded trajectory replay exists, but documentation states recorded-data validation is blocked pending an approved, consented recording and provenance sidecar. No verified user study, clinical trial, task success/throughput evaluation, native cursor-output experiment, or live ML-to-filter evaluation was found in this evidence set.

### Recommended experiments (future, not results)

1. Pre-register outcomes: target acquisition rate/time, endpoint error, path efficiency, unintended clicks, subjective workload/comfort, and safety/bypass events.
2. Compare raw, EMA, standard KF, RSA-KF, context policy, personalization, and ablations on identical held-out trajectories, then in a counterbalanced user study.
3. Stratify intentional movement and tremor intensity/frequency; test latency/lag and target-size/distance effects, not only RMS stability.
4. Use consented participant/session-separated data, a locked split and canonical data/feature/model hashes; report per-user results and uncertainty intervals.
5. Test calibration repeatability and benefit against population defaults; treat profile changes as pre/post within-subject comparisons.
6. Validate the classifier on an untouched, participant-held-out set and separately measure probability calibration, confusion costs, context transition delay and end-to-end feature parity.
7. Measure queue saturation, dropped events, native hook/output latency, bypass recovery and failure handling on supported Windows versions without conflating those with offline filter timing.

## 12. Related research and research gaps

Established research includes Kalman state estimation (Kalman, 1960), ensemble tree classification (Breiman, 2001), robust estimation (Huber, 1964), and assistive cursor/interface filtering. Raya et al. demonstrate a robust Kalman approach with inertial sensing and a small cerebral-palsy user evaluation; TechFilter addresses tremorous PC mouse cursor movements. Chen & Tu is the algorithmic source for the RSA-KF residual adaptation but studies target tracking. These works provide theoretical and application context, not validation of this implementation.

Potential research gap: integrating fresh interaction context and user-calibrated bounded filter parameters into a low-latency assistive cursor pipeline with transparent stability–responsiveness evaluation. This gap must be grounded in a current literature review and careful comparison with prior assistive cursor systems. Do not claim first, novel, clinically effective, universally accessible, or superior based only on combining established components. Browser-to-Windows coordinate equivalence, target class validity, participant-level data provenance, consent and live classifier quality are prerequisites for strong claims.

## 13. Potential contributions, limitations and verified claims

### Potential contributions (conditional)

- A reproducible cursor-domain variable-(dt) RSA-KF translation with bounded covariance behavior.
- An explicit four-context policy with prediction freshness, hysteresis and gradual bounded parameter changes.
- A calibration process that supplies bounded initial values while refusing unreliable calibration evidence.
- A safety-conscious, measured Windows deployment architecture.

Each is a potential contribution, not a publication claim until the final implementation is compared against prior work and validated with representative participants and tasks.

### Limitations

- Synthetic tremor is a perpendicular scalar sinusoid with a clipped OU amplitude; it is not a clinically calibrated model.
- The current candidate data and model artifact have incomplete lineage; source, consent, training run and exact Colab inputs are not verifiable from saved metadata.
- Windows physical-pixel samples and browser viewport CSS pixels are not demonstrated to have equivalent scaling or event semantics.
- Model windows overlap; the test set has only 13 participants according to the historical manifest; no external cohort is documented.
- Classifier labels denote task categories, not tremor or objectively verified intent. Class aggregation/idle semantics need review.
- Context multipliers and speed policy are provisional; policy may worsen error in abrupt or fast movements.
- ICS is absent. EMA is a baseline/alternative, not an integrated hybrid. Live production feature extraction/model inference is not complete.
- Synthetic replay and mocked/native lifecycle tests do not demonstrate user benefit, clinical validity, or native output safety.

### Claims currently supportable

1. Phase 06 implements a 2D, actual-(dt), constant-velocity KF and a residual-adaptive RSA-KF-derived method with bounded covariance adaptation.
2. Phase 06 implements an independent time-normalized EMA and a context policy accepting scripted/manual/simulated or fresh prediction contexts.
3. Phase 03 implements a seeded, stochastic-amplitude sinusoidal perturbation along the intended path normal, with configured 4/6/8/10 Hz and 2/4/6/8 px choices.
4. The offline ML code defines 46 ordered window features and the 500 ms/100 ms/5-event/200 ms window configuration.
5. A local candidate four-class Random Forest artifact evaluation reports macro F1 0.9310 on 28,404 windows, but exact historical training/run provenance and dataset canonical status are unresolved.
6. Seeded synthetic comparisons demonstrate scenario-specific stability/responsiveness tradeoffs; they are not human efficacy findings.

## 14. Paper-ready figures, tables and equations

Recommended figures: (1) architecture with solid boxes for implemented modules, dashed boxes for missing ICS/live inference and a separate safety-bypass path; (2) one intended and perturbed synthetic trajectory annotated with (s(t)), normal direction and timestamp; (3) KF/RSA-KF state and covariance update with context policy shown outside filter mathematics; (4) participant-split/data provenance diagram with hashes and feature-window construction; (5) per-scenario error-versus-lag plot, including raw baseline and uncertainty across participants when real data exists.

Recommended tables: (1) implementation evidence/status matrix from Section 2; (2) all 46 schema fields and units from Section 3; (3) Random Forest candidate test metrics, per-class results and class supports with provenance caveat; (4) reference-paper versus repository RSA-KF; (5) scenario-level synthetic metrics clearly marked simulated; (6) limitations/validation gates.

Equations appropriate for the manuscript are the actual discrete OU envelope and sinusoidal normal displacement in Section 2, the window feature definitions in Section 3, the constant-velocity KF prediction/correction in Section 7, the RSA residual scale and covariance recursions in Section 7, and the time-normalized EMA in Section 9. Do not include an ICS formula until independently specified and validated.

## 15. Unverified assumptions and future work

1. Confirm source collection protocol, dataset/version, consent, allowed research/redistribution, and exact data cleaning/augmentation lineage.
2. Establish the exact training and test file hashes, participant split manifest, Colab runtime, package versions and script/notebook revision that produced the submitted RF artifact; archive a reproducible manifest.
3. Review the mapping of `precision`, `target_selection`, `double_click`, and `idle`; define whether classes represent task, motor intent, or UI mode.
4. Have the ML and desktop teams agree on coordinate-space, DPI, timestamp, event semantics, feature-window builder API, 46-feature golden fixtures and schema/model versions. Do not silently rescale browser features to desktop features.
5. Decide whether RF probabilities are required; measure calibration and context transition risk separately from class accuracy.
6. Define or explicitly omit ICS. Any score needs a construct definition, independent reference outcome, calibration data and ablation evidence.
7. Tune policy multipliers and bounds against pre-registered response/stability outcomes; consider participant-specific and task-specific uncertainty.
8. Conduct approved recorded-data replay, then an ethics-approved user study; include assistive-technology experts and end users in protocol design.
9. Verify Windows hook lifecycle, DPI and cursor-output safety natively on a controlled test environment before any user trial; portable tests are not this verification.
10. Resolve coordinate jump/reset policy, stale prediction expiry based on actual inference cadence, output failure behavior, and whether a serial hybrid filter is justified.

## 16. References

1. Kalman, R. E. “A New Approach to Linear Filtering and Prediction Problems.” *Journal of Basic Engineering* 82(1), 35–45 (1960). [DOI: 10.1115/1.3662552](https://doi.org/10.1115/1.3662552).
2. Breiman, L. “Random Forests.” *Machine Learning* 45, 5–32 (2001). [DOI: 10.1023/A:1010933404324](https://doi.org/10.1023/A:1010933404324).
3. Huber, P. J. “Robust Estimation of a Location Parameter.” *Annals of Mathematical Statistics* 35(1), 73–101 (1964). [DOI: 10.1214/aoms/1177703732](https://doi.org/10.1214/aoms/1177703732).
4. Chen, Y.-W., and Tu, K.-M. “Robust self-adaptive Kalman filter with application in target tracking.” *Measurement and Control* 55(9–10), 935–944 (2022). [DOI: 10.1177/00202940221083548](https://doi.org/10.1177/00202940221083548).
5. Raya, R., Rocon, E., Gallego, J. A., Ceres, R., and Pons, J. L. “A Robust Kalman Algorithm to Facilitate Human-Computer Interaction for People with Cerebral Palsy, Using a New Interface Based on Inertial Sensors.” *Sensors* 12(3), 3049–3067 (2012). [DOI: 10.3390/s120303049](https://doi.org/10.3390/s120303049).
6. Rocon, E., Miranda, J. A., and Pons, J. L. “TechFilter: Filtering undesired tremorous movements from PC mouse cursor.” *Technology and Disability* 18(1), 3–8 (2006). [DOI: 10.3233/TAD-2006-18101](https://doi.org/10.3233/TAD-2006-18101).

## 17. Repository evidence index

The following source locations are the primary implementation evidence; line numbers refer to the inspected active branch snapshot and may shift with later edits.

| Topic | Repository evidence |
| --- | --- |
| Synthetic envelope, normal and injection | `03_SYNTHETIC_TREMOR_GENERATION/src/tremor_model.py` (`generate_tremor`, `_unit_normals`); `src/injection.py::inject_tremor_into_trial`; `src/config.py` (OU and amplitude/frequency constants); `src/pipeline.py` (seeded per-trial generation). |
| Recalculated kinematics / dataset split | `03_SYNTHETIC_TREMOR_GENERATION/src/features.py::recalculate_features`; `src/splitting.py::split_participants`, `split_training_trials`, `assign_test_trials`; `scripts/run_pipeline.py`. |
| Browser event coordinates | `01_DATA_COLLECTION/frontend/app.js` (move/click/drag handlers use `clientX/clientY`). |
| 46 features, windows, missing behavior | `05_ML_MODELS/models/feature_columns.json`; `common/windowing.py` (`WINDOW_SIZE_SEC`, `_iter_trial_window_bounds`, `extract_window_features`, `_extract_window_features_from_arrays`). |
| Model training and outputs | `05_ML_MODELS/scripts/train_all_4_models_task_classification.py`; `models/training_metadata.json`; local artifacts under `models/`; `experiments/TremorShield (1).ipynb`; `experiments/historical_training_provenance_audit.md`; `docs/LOCAL_DATASET_MANIFEST.md`. |
| Kinematic analysis and filters | `06_ADAPTIVE_KALMAN_FILTER/src/tremorshield_filter/analysis.py::MotionAnalyzer`; `filters/kalman.py::StandardKalmanFilter`; `filters/adaptive_kalman.py::AdaptiveKalmanFilter::_step`; `filters/ema.py::EmaFilter`. |
| Context and personalization | `policy.py::ParameterPolicy`; `context.py`; `calibration.py`; `personalization.py::estimate_personalized_parameters`; `profiles.py`. |
| ICS status | `types.py::FilterResult` (optional bounded score); KF, RSA-KF and EMA results set it to `None`; Phase 06 `DEVELOPMENT_PLAN.md` records deferral. |
| Experimental records | `06_ADAPTIVE_KALMAN_FILTER/experiments/results/stage2_reference_comparison.json`, `stage3_reference_comparison.json`, `stage4_validation.json`, `stage6_personalization_validation.json`; runners under `experiments/`. |
| Desktop/ML blockers | `07_DESKTOP_APPLICATION/DEVELOPER_SETUP.md` documents absence of production feature builder and unresolved browser/Windows coordinate parity; `07_DESKTOP_APPLICATION/src/tremorshield_desktop/services/ml_contract.py` captures the agreed feature contract boundary. |

Line-addressable evidence for key equations and controls: synthetic envelope and path normal at `03_SYNTHETIC_TREMOR_GENERATION/src/tremor_model.py:L11-L54`; injection at `03_SYNTHETIC_TREMOR_GENERATION/src/injection.py:L9-L57`; feature windows at `05_ML_MODELS/common/windowing.py:L15-L19` and `L255-L312`; 46 feature extraction at `L321-L785`; RF training configuration at `05_ML_MODELS/scripts/train_all_4_models_task_classification.py:L264-L314`; standard KF at `06_ADAPTIVE_KALMAN_FILTER/src/tremorshield_filter/filters/kalman.py:L24-L175`; adaptive covariance update at `06_ADAPTIVE_KALMAN_FILTER/src/tremorshield_filter/filters/adaptive_kalman.py:L274-L335`; context parameter selection at `06_ADAPTIVE_KALMAN_FILTER/src/tremorshield_filter/policy.py:L145-L228`; EMA update at `06_ADAPTIVE_KALMAN_FILTER/src/tremorshield_filter/filters/ema.py:L41-L69`; personalization mapping at `06_ADAPTIVE_KALMAN_FILTER/src/tremorshield_filter/personalization.py:L110-L204`.

## 18. Proposed 10-page Springer conference paper

| Pages | Content |
| ---: | --- |
| 1.0 | Title, abstract, keywords, motivation and precise research questions. |
| 1.0 | Related work: assistive cursor stabilization, tremor filtering, context-aware interaction, adaptive estimation. |
| 1.0 | TREMORSHIELD architecture and implementation/evidence status; separate classifier, filter and output. |
| 1.0 | Data provenance, task labels, participant split, synthetic perturbation methodology and limitations. |
| 1.0 | 46-feature window definition and Random Forest training/evaluation with provenance-qualified results. |
| 1.5 | Standard KF and cursor-domain RSA-KF equations; contrast with source paper and context policy. |
| 0.75 | Calibration/personalization and ICS status; avoid presenting absent ICS as a method. |
| 1.0 | Experimental protocol, baselines, outcome metrics, latency/safety measurements. |
| 1.0 | Results with scenario-level plots, per-class model performance, uncertainty and ablations. |
| 0.75 | Discussion, limitations, ethics/consent, reproducibility and conclusions. |

If user-study evidence is not available by submission, the paper should be framed as a methods/system-design and offline simulation study, with explicit limitations; it must not claim demonstrated assistance or clinical effectiveness.
