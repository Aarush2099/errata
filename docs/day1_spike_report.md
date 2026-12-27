# Day 1 validation spike

Offline validation completed on December 27, 2026. The five PDFs render at
1224 x 1584 pixels each. No hosted inference was performed.

| Study | Reference check | Offline result |
| --- | --- | --- |
| clean_control | All eight claims agree | PASS |
| table_arithmetic_bug | Page 1, Table 1, mean macro-F1 87.00 vs (82+84+86)/3 = 84.00 | DISCREPANCY |
| split_leakage_bug | Page 1, Methods, train/test share id001 and id002 despite 200 test IDs | DISCREPANCY |
| figure_mismatch_bug | Page 1, Figure 1, Proposed bar 95.00 vs (89+90+91)/3 = 90.00 | DISCREPANCY |
| insufficient_evidence_abstain | Page 1, Methods, external accuracy 76.00 has no raw column | ABSTAIN |

Scores use percentage points rounded to two decimal places, half up. A
missing or invalid raw seed makes run-dependent checks abstain. An incomplete
model field set is an extraction error. The offline control has zero false
positives. Live HTTP status, returned model ID, field accuracy, verdicts,
false positives, latency, usage, cost projection and chart vs table failure
modes remain unmeasured.

## Cost bound

[Model pricing](https://nebius.com/models/nvidia/Nemotron-3.5-Super-VL)
lists $0.30/M input, $0.90/M output and 1M context. Reserve 1,048,576
uncached tokens for the entire prompt including the image, plus 4,096
completion tokens per page. Five calls cost at most $1.591296 at these
rates under that context assumption. A 20% cushion gives $1.90955520.
This is a planning bound. Actual charges depend on provider accounting.
The live projection multiplies measured five-page token cost by ten.

Following the [PDF cookbook](https://dev.nebius.com/cookbook/benchmark-vision-models-pdfs),
score exact fields locally and keep answers out of requests. The client uses
the [direct endpoint](https://docs.tokenfactory.nebius.com/quickstart).
HTTP timing excludes rendering. A mismatched model or missing usage stops the batch.
