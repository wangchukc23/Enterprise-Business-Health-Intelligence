# Independent Machine Learning Model Evaluation

This directory presents retrospective model evaluation evidence
for procurement classification and manufacturing duration estimation.

The assessment covers dataset partitioning, outcome censoring,
baseline comparisons, classification performance, estimation errors,
calibration, and model generalization.

## Key Test Results

| Model | Metric | Result |
|---|---|---:|
| Procurement | ROC-AUC | 0.529 |
| Procurement | Recall | 27.73% |
| Manufacturing | MAE | 22.14 days |
| Manufacturing | RMSE | 34.31 days |
| Manufacturing | Bias | -19.62 days |

Neither model demonstrated sufficient evidence to authorize
operational deployment or automated decision-making.
