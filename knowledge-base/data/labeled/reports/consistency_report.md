# LLM vs Human Annotation Consistency Report

- **Reviewed records**: 293
- **Overall correction rate**: 14.7%

## Per-field Accuracy (LLM vs Human final)

| Field | Accuracy |
|-------|----------|
| job_type | 37.5% |
| sub_type | 100.0% |
| level | 100.0% |
| locale | 100.0% |
| channel | 89.1% |

## Notes

- Accuracy = fraction of reviewed records where LLM label matched human-corrected final label.
- Correction rate = 1 − mean(per_field_accuracy).
- Confusion matrices saved as `confusion_job_type.png` and `confusion_level.png`.