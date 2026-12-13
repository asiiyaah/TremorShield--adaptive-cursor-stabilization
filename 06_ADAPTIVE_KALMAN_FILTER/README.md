# 06_ADAPTIVE_KALMAN_FILTER

## Purpose
Develop an adaptive cursor filter that reduces tremor-related movement while keeping intended movement responsive.

## Current status
**Stage 1 foundation implemented; filtering is not implemented.** Typed contracts, sample validation, deterministic trajectory replay and a seeded adapter to the existing synthetic generator are present. No Kalman/EMA filter, live ML inference or desktop runtime is available.

- [Architecture and proposed module interfaces](ARCHITECTURE.md)
- [Adaptive Kalman and desktop development plan](DEVELOPMENT_PLAN.md)

## Intended work
- Estimate and smooth cursor position.
- Adapt filtering behavior to movement and interaction context.
- Integrate ML predictions from 05_ML_MODELS.
- Measure the balance between stability, responsiveness, and delay.

The initial filter work uses simulated or manually supplied contexts. These are not ML predictions. Real ML output remains behind a future adapter; the existing ML prediction CLI is batch-only and returns hard labels.

## Review note
The root overview describes implementation as in progress. Do not treat adaptive filtering or real-time stabilization as available functionality.
