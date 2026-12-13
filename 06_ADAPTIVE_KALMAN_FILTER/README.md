# 06_ADAPTIVE_KALMAN_FILTER

## Purpose
Develop an adaptive cursor filter that reduces tremor-related movement while keeping intended movement responsive.

## Current status
**Stages 1–2 baseline foundation implemented.** Typed contracts, motion analysis, deterministic replay, standard constant-velocity Kalman and independent EMA baselines are present with comparison experiments. Adaptive Kalman, live ML inference and desktop runtime are not implemented.

- [Architecture and proposed module interfaces](ARCHITECTURE.md)
- [Adaptive Kalman and desktop development plan](DEVELOPMENT_PLAN.md)

## Intended work
- Estimate and smooth cursor position.
- Adapt filtering behavior to movement and interaction context.
- Integrate ML predictions from 05_ML_MODELS.
- Measure the balance between stability, responsiveness, and delay.

The baselines do not infer or consume interaction labels. Simulated/manual contexts remain explicit fixture inputs and are not ML predictions. Real ML output remains behind a future adapter; the existing ML prediction CLI is batch-only and returns hard labels.

## Review note
The root overview describes implementation as in progress. Do not treat adaptive filtering or real-time stabilization as available functionality.
