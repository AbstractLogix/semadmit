# Data Model — Pooling definition compatibility

| Entity | Content and rule |
| --- | --- |
| Outcome definition | Event, observation process, window, and a list of thresholds. The [adopted wire schema](../001-semantic-oracle-v0-1/contracts/wire-protocol.md#isoprax-subject-and-sample) controls validation and the effect of each optional field. |
| Observation process | Kind and raw text use ASCII comparison. Parameter keys are distinct and parameter values compare exactly. |
| Window | Known durations compare exactly. An unknown duration does not hide a known difference in unit or anchor. |
| Threshold row | Metric, operator, sustain, and sustain unit identify a group. Each row has an unknown, text, or decimal value. A successful pairing uses every occurrence once. |
| Comparison | Known mismatch fields and unknown fields per side. If a mismatch exists, the outcome is fail. With unknowns alone it is missing. Otherwise it is pass. |
| Fixture bridge | Text is a list of scalar values. Decimal values are integers in units of 10⁻¹². The focused comparison checks mismatch categories and unknown counts. The pack has the exact diagnostic pointers after wire normalization. |
