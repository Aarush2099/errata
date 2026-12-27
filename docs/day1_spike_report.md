# Day 1 validation spike

Offline validation completed on December 27, 2026. The five PDFs render at
1237 x 1600 pixels each. No hosted inference was performed.

| Study | Reference check | Offline result |
| --- | --- | --- |
| clean_control | All eight claims agree | PASS |
| table_arithmetic_bug | Page 1, Table 1, mean macro-F1 87.00 vs (82+84+86)/3 = 84.00 | DISCREPANCY |
| split_leakage_bug | Page 1, Methods, train/test share id001 and id002 despite 200 test IDs | DISCREPANCY |
| figure_mismatch_bug | Page 1, Figure 1, Proposed bar 95.00 vs (89+90+91)/3 = 90.00 | DISCREPANCY |
| insufficient_evidence_abstain | Page 1, Methods, external accuracy 76.00 has no raw column | ABSTAIN |

The validators normalize fractional scores and explicit percentages, then
round half up at reported precision. Integer fixture scores represent two
decimal places. Unrecognized evidence and empty extractions abstain.
All 16 offline tests passed. The control had zero offline false positives.
Case 4 has identical text to the control, no 95 in its PDF text layer,
and pixel differences confined to the embedded Figure 1 image.

## Preflight

[Direct base URL](https://docs.tokenfactory.nebius.com/quickstart)
`https://api.tokenfactory.nebius.com/v1/`, POST chat/completions.
Requested model `nvidia/Nemotron-3.5-Super-VL`, temperature 0. Each request
contains a fixed prompt and a PNG only. Rendering targets 150 DPI with
a 1600 pixel longest edge. No text layer, expected answers or raw data
enter the model request.

[Serverless prices](https://nebius.com/models/nvidia/Nemotron-3.5-Super-VL)
in USD per million tokens are 0.30 input, 0.06 cached input, 0.90 output.
Charge all input at the regular rate unless usage identifies cached tokens.
Use completion_tokens for output. Project 50 cases by multiplying measured
five-case token cost by ten. These figures exclude tax and any invoice rounding.

[NVIDIA configuration](https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Super-VL-120B-A12B-BF16/blob/main/config.json)
specifies 16-pixel patches and a 13,312 patch limit. Allow one token per
patch before pooling, 661 prompt bytes at one token each and 2,048 tokens
for formatting. This 16,021 input allowance is a conservative estimate.
With 4,096 output tokens and 20% headroom the five-page reserve is
$0.05095620. Before each request, independently check cumulative usage
plus the greater of the remaining reserve and one worst-case request
at the published context ceiling rounded up to 1,048,576 plus output.
Stop on missing usage, unexpected model, input overshoot or budget failure.
No retries. The lock is created only after credential checks.

## Live measurements

No API request was made. No local credential was detected. Total spend
was $0. Returned model ID, latency, usage, per-case costs, projected cost,
accuracy, clean false positives and extraction failures are unavailable.

| case_id | expected | live_verdict | match | latency_s | prompt_tokens | completion_tokens | actual_cost_usd | pixels |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| clean_control | PASS | unrun | - | - | - | - | - | 1237x1600 |
| table_arithmetic_bug | DISCREPANCY | unrun | - | - | - | - | - | 1237x1600 |
| split_leakage_bug | DISCREPANCY | unrun | - | - | - | - | - | 1237x1600 |
| figure_mismatch_bug | DISCREPANCY | unrun | - | - | - | - | - | 1237x1600 |
| insufficient_evidence_abstain | ABSTAIN | unrun | - | - | - | - | - | 1237x1600 |
