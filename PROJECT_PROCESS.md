# AITIP Implementation Process — Follow This Order

## Phase 1 — Make the baseline run
1. Install Python 3.11+.
2. Open the project in VS Code.
3. Create/activate the backend virtual environment.
4. Install `backend/requirements.txt`.
5. Copy `.env.example` to `.env`.
6. Run `python scripts/init_db.py` from the `backend` directory.
7. Start FastAPI with Uvicorn.
8. Verify `/health` and `/docs`.
9. Scan the supplied example URL and message.
10. Run `pytest`.

**Milestone:** API returns risk, classification, modality/context scores, and evidence.

## Phase 2 — Connect dashboard and Flutter
1. Start Streamlit dashboard.
2. Verify URL/message/file scans.
3. Install Flutter; run `flutter doctor -v`.
4. Run Flutter on Chrome first.
5. Once Chrome works, configure Android Studio/emulator if needed.
6. For Android emulator use `10.0.2.2:8000` instead of `127.0.0.1:8000`.

**Milestone:** guide can see a working user UI and analyst dashboard.

## Phase 3 — Freeze research datasets
1. Select at least two URL datasets from different sources.
2. Select at least one phishing email corpus.
3. Select a message/social-engineering corpus if doing cross-domain email→message evaluation.
4. Select a static malware-feature dataset if file classification will be part of the measured paper contribution.
5. Record DOI/URL/license/version in `data/DATASET_LOG.md`.
6. Do not redistribute restricted datasets in GitHub or the conference supplementary ZIP.

**Milestone:** dataset table for paper is finalized.

## Phase 4 — Preprocess correctly
1. Standardize labels to 0=benign, 1=malicious/phishing for binary experiments.
2. Remove exact duplicates.
3. For URLs, consider grouping by registrable domain so the same domain does not leak across train/test.
4. For files, group by hash/family where appropriate.
5. Keep a validation set separate from final test.
6. Record every transformation.

**Milestone:** fixed train/validation/test split manifests.

## Phase 5 — Train baselines
1. Train URL model using `train_url_model.py`.
2. Train message model using `train_message_model.py`.
3. Save metrics before adding context.
4. Record random seed and runtime.

**Milestone:** unimodal baseline table.

## Phase 6 — Threat intelligence + graph
1. Add verified research indicators to local KB.
2. Store source, confidence, and timestamp.
3. Scan artifacts and confirm URL/domain/hash relationships appear in the graph JSON.
4. Validate that benign context cannot automatically turn every scan malicious.
5. Run the same test set with TI disabled/enabled and graph disabled/enabled.

**Milestone:** TI/graph ablation results.

## Phase 7 — Adaptive memory
1. Scan a fixed test artifact.
2. Submit verified feedback through `/feedback`.
3. Re-scan the same or linked indicator.
4. Confirm `history` context changes.
5. For the paper, use a chronological simulation: earlier verified outcomes may influence later samples, never vice versa.

**Milestone:** temporal/adaptive experiment.

## Phase 8 — Cross-dataset generalization
1. Train on URL dataset A only.
2. Test untouched dataset B.
3. Train on B only; test A.
4. Compare with within-dataset split.
5. Report generalization gap.

**Milestone:** cross-dataset table/plot.

## Phase 9 — Domain adaptation research extension
1. Choose the exact source and target domain.
2. Implement one defensible UDA method (e.g. CORAL or DANN).
3. Keep target labels hidden during unsupervised adaptation.
4. Compare source-only vs adapted on the same target test set.
5. If adaptation does not improve results, report that rather than hiding it.

**Milestone:** evidence for or against H3.

## Phase 10 — Explainability
1. For tree-based URL model, add SHAP TreeExplainer if desired.
2. For text model, use coefficient/feature or LIME/SHAP explanations on a representative held-out subset.
3. Compare explanation stability under harmless perturbations.
4. Include 2–3 case studies in paper.

**Milestone:** explanation figure/table.

## Phase 11 — Generate paper results
Create one master CSV per experiment containing:
- sample_id
- ground_truth
- probability/risk
- predicted label
- configuration
- dataset
- latency_ms

From those files compute all reported metrics. Never copy metrics manually from console if they can be exported.

## Phase 12 — Demo order for review
1. Show architecture image.
2. Start backend and Swagger.
3. Scan benign URL.
4. Scan suspicious URL.
5. Scan phishing-style message containing a URL.
6. Show fused modality + TI + graph scores.
7. Show dashboard recent scans.
8. Submit verified feedback.
9. Re-scan and show history context.
10. Show experiment CSVs and explain that final IEEE tables come from measured data.
