# Section A / Preserved v1 frozen holdout (bdcd468)

# Errata / Phase 3 paired synthetic benchmark

| Split | System | Accuracy | Precision | Recall | F1 | Clean FPR | Abstain accuracy | Unscored |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| dev-12 | text_only_llm | 5/12 (41.7%) | 4/4 (100.0%) | 4/7 (57.1%) | 0.727 | 0/3 (0.0%) | 0/2 (0.0%) | 3 |
| dev-12 | vlm_deterministic | 12/12 (100.0%) | 7/7 (100.0%) | 7/7 (100.0%) | 1.000 | 0/3 (0.0%) | 2/2 (100.0%) | 0 |
| dev-12-cal2 | text_only_llm | 4/12 (33.3%) | 4/8 (50.0%) | 4/7 (57.1%) | 0.533 | 3/3 (100.0%) | 0/2 (0.0%) | 0 |
| dev-12-cal2 | vlm_deterministic | 8/12 (66.7%) | 5/5 (100.0%) | 5/7 (71.4%) | 0.833 | 0/3 (0.0%) | 2/2 (100.0%) | 0 |
| holdout-40 | text_only_llm | 26/40 (65.0%) | 24/38 (63.2%) | 24/24 (100.0%) | 0.774 | 8/10 (80.0%) | 0/6 (0.0%) | 0 |
| holdout-40 | vlm_deterministic | 29/40 (72.5%) | 18/19 (94.7%) | 18/24 (75.0%) | 0.837 | 1/10 (10.0%) | 6/6 (100.0%) | 0 |


| Holdout category | System | Correct | PASS | DISCREPANCY | ABSTAIN | Unscored |
| --- | --- | --- | --- | --- | --- | --- |
| clean | text_only_llm | 2/10 (20.0%) | 2 | 8 | 0 | 0 |
| table | text_only_llm | 8/8 (100.0%) | 0 | 8 | 0 | 0 |
| split | text_only_llm | 8/8 (100.0%) | 0 | 8 | 0 | 0 |
| figure_mismatch_bug | text_only_llm | 8/8 (100.0%) | 0 | 8 | 0 | 0 |
| insufficient | text_only_llm | 0/6 (0.0%) | 0 | 6 | 0 | 0 |
| clean | vlm_deterministic | 5/10 (50.0%) | 5 | 1 | 4 | 0 |
| table | vlm_deterministic | 8/8 (100.0%) | 0 | 8 | 0 | 0 |
| split | vlm_deterministic | 8/8 (100.0%) | 0 | 8 | 0 | 0 |
| figure_mismatch_bug | vlm_deterministic | 2/8 (25.0%) | 0 | 2 | 6 | 0 |
| insufficient | vlm_deterministic | 6/6 (100.0%) | 0 | 0 | 6 | 0 |


| Split | System | Mean s | p50 s | p95 s | Length | Invalid | Input | Output | USD |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| dev-12 | text_only_llm | 16.509 | 14.996 | 26.894 | 3 | 0 | 21993 | 102799 | 0.09911700 |
| dev-12 | vlm_deterministic | 4.158 | 3.820 | 5.672 | 0 | 0 | 35682 | 14967 | 0.02417490 |
| dev-12-cal2 | text_only_llm | 0.943 | 0.899 | 1.115 | 0 | 0 | 21993 | 844 | 0.00735750 |
| dev-12-cal2 | vlm_deterministic | 1.860 | 1.893 | 2.127 | 0 | 0 | 35682 | 1708 | 0.01224180 |
| holdout-40 | text_only_llm | 1.327 | 1.083 | 2.411 | 0 | 0 | 113247 | 10263 | 0.04321080 |
| holdout-40 | vlm_deterministic | 2.156 | 2.050 | 2.526 | 0 | 0 | 121556 | 6318 | 0.04215300 |


| Stage | Calls | Reasoning fields | Reasoning chars | Completion tokens |
| --- | --- | --- | --- | --- |
| dev-12 | 24 | 24 | 254624 | 117766 |
| dev-12-cal2 | 24 | 0 | 0 | 2552 |
| holdout-40 | 80 | 0 | 0 | 16581 |


Known usage USD 0.22825500 across 128/128 scheduled calls. Unknown reservations 0 (USD 0.00000000).

Reasoning content was returned on 24/128 receipts (254,624 characters). Mean completion tokens were 1069.5. Phase 1 retained only visible JSON, so its 1,922.8 average cannot be apportioned retrospectively.

## First-pass exceptions

| Split | System | Case | Variant | Expected | Actual | Evidence |
| --- | --- | --- | --- | --- | --- | --- |
| dev-12 | text_only_llm | D01 | standard | PASS | ABSTAIN | See baseline JSONL findings |
| dev-12 | text_only_llm | D03 | zero | PASS | UNSCORED | truncated / length |
| dev-12 | text_only_llm | D06 | round | DISCREPANCY | UNSCORED | truncated / length |
| dev-12 | text_only_llm | D09 | bar | DISCREPANCY | ABSTAIN | See baseline JSONL findings |
| dev-12 | text_only_llm | D10 | line | DISCREPANCY | ABSTAIN | See baseline JSONL findings |
| dev-12 | text_only_llm | D11 | absent | ABSTAIN | UNSCORED | truncated / length |
| dev-12 | text_only_llm | D12 | na | ABSTAIN | PASS | See baseline JSONL findings |
| dev-12-cal2 | text_only_llm | D01 | standard | PASS | DISCREPANCY | See baseline JSONL findings |
| dev-12-cal2 | text_only_llm | D02 | near | PASS | DISCREPANCY | See baseline JSONL findings |
| dev-12-cal2 | text_only_llm | D03 | zero | PASS | DISCREPANCY | See baseline JSONL findings |
| dev-12-cal2 | text_only_llm | D06 | round | DISCREPANCY | PASS | See baseline JSONL findings |
| dev-12-cal2 | text_only_llm | D09 | bar | DISCREPANCY | PASS | See baseline JSONL findings |
| dev-12-cal2 | text_only_llm | D10 | line | DISCREPANCY | PASS | See baseline JSONL findings |
| dev-12-cal2 | text_only_llm | D11 | absent | ABSTAIN | PASS | See baseline JSONL findings |
| dev-12-cal2 | text_only_llm | D12 | na | ABSTAIN | DISCREPANCY | See baseline JSONL findings |
| dev-12-cal2 | vlm_deterministic | D01 | standard | PASS | ABSTAIN | missing [(1, 'figure', 'mean', 'reliability', 'A', '77.6%'), (1, 'figure', 'mean', 'reliability', 'B', '75.0%'), (1, 'figure', 'mean', 'reliability', 'C', '76.8%')], unexpected [(1, 'figure', 'mean', 'Mean reliability (%)', 'A', '77.6'), (1, 'figure', 'mean', 'Mean reliability (%)', 'B', '75.0'), (1, 'figure', 'mean', 'Mean reliability (%)', 'C', '76.8')], findings ['MEAN Unmapped column: Mean reliability (%)', 'MEAN Unmapped column: Mean reliability (%)', 'MEAN Unmapped column: Mean reliability (%)'] |
| dev-12-cal2 | vlm_deterministic | D03 | zero | PASS | ABSTAIN | missing [(2, 'figure', 'mean', 'reliability', 'A', '71.5%'), (2, 'figure', 'mean', 'reliability', 'B', '70.7%'), (2, 'figure', 'mean', 'reliability', 'C', '71.2%')], unexpected [(2, 'figure', 'mean', 'Mean reliability by zone (%)', 'A', '71.5%'), (2, 'figure', 'mean', 'Mean reliability by zone (%)', 'B', '70.7%'), (2, 'figure', 'mean', 'Mean reliability by zone (%)', 'C', '71.2%')], findings ['MEAN Unmapped column: Mean reliability by zone (%)', 'MEAN Unmapped column: Mean reliability by zone (%)', 'MEAN Unmapped column: Mean reliability by zone (%)'] |
| dev-12-cal2 | vlm_deterministic | D09 | bar | DISCREPANCY | ABSTAIN | missing [(1, 'figure', 'mean', 'reliability', 'A', '83.9%'), (1, 'figure', 'mean', 'reliability', 'B', '84.6%'), (1, 'figure', 'mean', 'reliability', 'C', '92.2%')], unexpected [(1, 'figure', 'mean', 'Mean reliability (%)', 'A', '83.9%'), (1, 'figure', 'mean', 'Mean reliability (%)', 'B', '84.6%'), (1, 'figure', 'mean', 'Mean reliability (%)', 'C', '92.2%')], findings ['MEAN Unmapped column: Mean reliability (%)', 'MEAN Unmapped column: Mean reliability (%)', 'MEAN Unmapped column: Mean reliability (%)'] |
| dev-12-cal2 | vlm_deterministic | D10 | line | DISCREPANCY | ABSTAIN | missing [(1, 'figure', 'mean', 'reliability', 'A', '74.7%'), (1, 'figure', 'mean', 'reliability', 'B', '68.5%'), (1, 'figure', 'mean', 'reliability', 'C', '66.5%')], unexpected [(1, 'figure', 'mean', 'Mean reliability (%)', 'A', '74.7%'), (1, 'figure', 'mean', 'Mean reliability (%)', 'B', '68.5%'), (1, 'figure', 'mean', 'Mean reliability (%)', 'C', '66.5%')], findings ['MEAN Unmapped column: Mean reliability (%)', 'MEAN Unmapped column: Mean reliability (%)', 'MEAN Unmapped column: Mean reliability (%)'] |
| holdout-40 | text_only_llm | H01 | standard | PASS | DISCREPANCY | See baseline JSONL findings |
| holdout-40 | text_only_llm | H02 | near | PASS | DISCREPANCY | See baseline JSONL findings |
| holdout-40 | text_only_llm | H03 | zero | PASS | DISCREPANCY | See baseline JSONL findings |
| holdout-40 | text_only_llm | H05 | percent | PASS | DISCREPANCY | See baseline JSONL findings |
| holdout-40 | text_only_llm | H06 | cleanline | PASS | DISCREPANCY | See baseline JSONL findings |
| holdout-40 | text_only_llm | H07 | cleanbars | PASS | DISCREPANCY | See baseline JSONL findings |
| holdout-40 | text_only_llm | H08 | cleanpair | PASS | DISCREPANCY | See baseline JSONL findings |
| holdout-40 | text_only_llm | H09 | cleanf1 | PASS | DISCREPANCY | See baseline JSONL findings |
| holdout-40 | text_only_llm | H35 | absent | ABSTAIN | DISCREPANCY | See baseline JSONL findings |
| holdout-40 | text_only_llm | H36 | unavailable | ABSTAIN | DISCREPANCY | See baseline JSONL findings |
| holdout-40 | text_only_llm | H37 | na | ABSTAIN | DISCREPANCY | See baseline JSONL findings |
| holdout-40 | text_only_llm | H38 | dash | ABSTAIN | DISCREPANCY | See baseline JSONL findings |
| holdout-40 | text_only_llm | H39 | empty | ABSTAIN | DISCREPANCY | See baseline JSONL findings |
| holdout-40 | text_only_llm | H40 | external | ABSTAIN | DISCREPANCY | See baseline JSONL findings |
| holdout-40 | vlm_deterministic | H01 | standard | PASS | ABSTAIN | missing [(1, 'figure', 'mean', 'confidence', 'A', '74.0%'), (1, 'figure', 'mean', 'confidence', 'B', '70.6%'), (1, 'figure', 'mean', 'confidence', 'C', '72.4%')], unexpected [(1, 'figure', 'mean', 'Mean confidence (%)', 'A', '74.0'), (1, 'figure', 'mean', 'Mean confidence (%)', 'B', '70.6'), (1, 'figure', 'mean', 'Mean confidence (%)', 'C', '72.4')], findings ['MEAN Unmapped column: Mean confidence (%)', 'MEAN Unmapped column: Mean confidence (%)', 'MEAN Unmapped column: Mean confidence (%)'] |
| holdout-40 | vlm_deterministic | H03 | zero | PASS | ABSTAIN | missing [(2, 'figure', 'mean', 'confidence', 'A', '75.4%'), (2, 'figure', 'mean', 'confidence', 'B', '73.0%'), (2, 'figure', 'mean', 'confidence', 'C', '76.1%')], unexpected [(2, 'figure', 'mean', 'Mean confidence by zone (%)', 'A', '75.4%'), (2, 'figure', 'mean', 'Mean confidence by zone (%)', 'B', '73.0%'), (2, 'figure', 'mean', 'Mean confidence by zone (%)', 'C', '76.1%')], findings ['MEAN Unmapped column: Mean confidence by zone (%)', 'MEAN Unmapped column: Mean confidence by zone (%)', 'MEAN Unmapped column: Mean confidence by zone (%)'] |
| holdout-40 | vlm_deterministic | H06 | cleanline | PASS | ABSTAIN | missing [(1, 'figure', 'mean', 'confidence', 'A', '65.7%'), (1, 'figure', 'mean', 'confidence', 'B', '63.9%'), (1, 'figure', 'mean', 'confidence', 'C', '65.2%')], unexpected [(1, 'figure', 'mean', 'Mean confidence (%)', 'A', '65.7'), (1, 'figure', 'mean', 'Mean confidence (%)', 'B', '63.9'), (1, 'figure', 'mean', 'Mean confidence (%)', 'C', '65.2')], findings ['MEAN Unmapped column: Mean confidence (%)', 'MEAN Unmapped column: Mean confidence (%)', 'MEAN Unmapped column: Mean confidence (%)'] |
| holdout-40 | vlm_deterministic | H07 | cleanbars | PASS | ABSTAIN | missing [(1, 'figure', 'mean', 'confidence', 'A', '65.8%'), (1, 'figure', 'mean', 'confidence', 'B', '62.0%'), (1, 'figure', 'mean', 'confidence', 'C', '63.8%')], unexpected [(1, 'figure', 'mean', 'Mean confidence (%)', 'A', '65.8%'), (1, 'figure', 'mean', 'Mean confidence (%)', 'B', '62.0%'), (1, 'figure', 'mean', 'Mean confidence (%)', 'C', '63.8%')], findings ['MEAN Unmapped column: Mean confidence (%)', 'MEAN Unmapped column: Mean confidence (%)', 'MEAN Unmapped column: Mean confidence (%)'] |
| holdout-40 | vlm_deterministic | H08 | cleanpair | PASS | DISCREPANCY | missing [(2, 'figure', 'mean', 'confidence', 'A', '83.4%'), (2, 'figure', 'mean', 'confidence', 'B', '83.1%'), (2, 'figure', 'mean', 'confidence', 'C', '83.7%'), (2, 'figure', 'mean', 'reference', 'A', '65.3%'), (2, 'figure', 'mean', 'reference', 'B', '64.9%'), (2, 'figure', 'mean', 'reference', 'C', '64.2%')], unexpected [(2, 'figure', 'mean', 'confidence', 'A', '83.4'), (2, 'figure', 'mean', 'reference', 'A', '65.3'), (2, 'figure', 'mean', 'confidence', 'B', '83.1'), (2, 'figure', 'mean', 'reference', 'B', '64.9'), (2, 'figure', 'mean', 'confidence', 'C', '83.7'), (2, 'figure', 'mean', 'reference', 'C', '64.2')], findings ["MEAN sum(confidence) / n = 25.864 / 31 = 0.8343225806451612903225806452; n=31; filter={'zone': 'A'}; confidence[:5]=['0.850', '0.745', '0.883', '0.882', '0.798']", "MEAN sum(reference) / n = 20.239 / 31 = 0.6528709677419354838709677419; n=31; filter={'zone': 'A'}; reference[:5]=['0.556', '0.625', '0.754', '0.739', '0.738']", "MEAN sum(confidence) / n = 25.752 / 31 = 0.8307096774193548387096774194; n=31; filter={'zone': 'B'}; confidence[:5]=['0.770', '0.813', '0.819', '0.753', '0.855']", "MEAN sum(reference) / n = 20.105 / 31 = 0.6485483870967741935483870968; n=31; filter={'zone': 'B'}; reference[:5]=['0.700', '0.571', '0.669', '0.657', '0.744']", "MEAN sum(confidence) / n = 25.103 / 30 = 0.8367666666666666666666666667; n=30; filter={'zone': 'C'}; confidence[:5]=['0.910', '0.907', '0.788', '0.919', '0.775']", "MEAN sum(reference) / n = 19.255 / 30 = 0.6418333333333333333333333333; n=30; filter={'zone': 'C'}; reference[:5]=['0.670', '0.645', '0.550', '0.772', '0.762']"] |
| holdout-40 | vlm_deterministic | H27 | bar | DISCREPANCY | ABSTAIN | missing [(1, 'figure', 'mean', 'confidence', 'A', '78.2%'), (1, 'figure', 'mean', 'confidence', 'B', '82.3%'), (1, 'figure', 'mean', 'confidence', 'C', '86.3%')], unexpected [(1, 'figure', 'mean', 'Mean confidence (%)', 'A', '78.2'), (1, 'figure', 'mean', 'Mean confidence (%)', 'B', '82.3'), (1, 'figure', 'mean', 'Mean confidence (%)', 'C', '86.3')], findings ['MEAN Unmapped column: Mean confidence (%)', 'MEAN Unmapped column: Mean confidence (%)', 'MEAN Unmapped column: Mean confidence (%)'] |
| holdout-40 | vlm_deterministic | H28 | grouped | DISCREPANCY | ABSTAIN | missing [(1, 'figure', 'mean', 'confidence', 'A', '75.6%'), (1, 'figure', 'mean', 'confidence', 'B', '74.2%'), (1, 'figure', 'mean', 'confidence', 'C', '75.0%'), (1, 'figure', 'mean', 'reference', 'A', '70.7%'), (1, 'figure', 'mean', 'reference', 'B', '67.1%'), (1, 'figure', 'mean', 'reference', 'C', '64.9%')], unexpected [(1, 'figure', 'confidence', 'confidence', 'A', '75.6%'), (1, 'figure', 'reference', 'reference', 'A', '70.7%'), (1, 'figure', 'confidence', 'confidence', 'B', '74.2%'), (1, 'figure', 'reference', 'reference', 'B', '67.1%'), (1, 'figure', 'confidence', 'confidence', 'C', '75.0%'), (1, 'figure', 'reference', 'reference', 'C', '64.9%')], findings ['CONFIDENCE Unsupported metric', 'REFERENCE Unsupported metric', 'CONFIDENCE Unsupported metric', 'REFERENCE Unsupported metric', 'CONFIDENCE Unsupported metric', 'REFERENCE Unsupported metric'] |
| holdout-40 | vlm_deterministic | H29 | line | DISCREPANCY | ABSTAIN | missing [(2, 'figure', 'mean', 'confidence', 'A', '74.2%'), (2, 'figure', 'mean', 'confidence', 'B', '81.0%'), (2, 'figure', 'mean', 'confidence', 'C', '75.2%')], unexpected [(2, 'figure', 'mean', 'Mean (%)', 'A', '74.2%'), (2, 'figure', 'mean', 'Mean (%)', 'B', '81.0%'), (2, 'figure', 'mean', 'Mean (%)', 'C', '75.2%')], findings ['MEAN Unmapped column: Mean (%)', 'MEAN Unmapped column: Mean (%)', 'MEAN Unmapped column: Mean (%)'] |
| holdout-40 | vlm_deterministic | H30 | line2 | DISCREPANCY | ABSTAIN | missing [(2, 'figure', 'mean', 'confidence', 'A', '78.0%'), (2, 'figure', 'mean', 'confidence', 'B', '80.3%'), (2, 'figure', 'mean', 'confidence', 'C', '84.9%')], unexpected [(2, 'figure', 'mean', 'Mean confidence by zone (%)', 'A', '78.0%'), (2, 'figure', 'mean', 'Mean confidence by zone (%)', 'B', '80.3%'), (2, 'figure', 'mean', 'Mean confidence by zone (%)', 'C', '84.9%')], findings ['MEAN Unmapped column: Mean confidence by zone (%)', 'MEAN Unmapped column: Mean confidence by zone (%)', 'MEAN Unmapped column: Mean confidence by zone (%)'] |
| holdout-40 | vlm_deterministic | H32 | bar2 | DISCREPANCY | ABSTAIN | missing [(2, 'figure', 'mean', 'confidence', 'A', '68.4%'), (2, 'figure', 'mean', 'confidence', 'B', '74.5%'), (2, 'figure', 'mean', 'confidence', 'C', '67.8%')], unexpected [(2, 'figure', 'mean', 'Mean confidence by zone (%)', 'A', '68.4'), (2, 'figure', 'mean', 'Mean confidence by zone (%)', 'B', '74.5'), (2, 'figure', 'mean', 'Mean confidence by zone (%)', 'C', '67.8')], findings ['MEAN Unmapped column: Mean confidence by zone (%)', 'MEAN Unmapped column: Mean confidence by zone (%)', 'MEAN Unmapped column: Mean confidence by zone (%)'] |
| holdout-40 | vlm_deterministic | H33 | line3 | DISCREPANCY | ABSTAIN | missing [(1, 'figure', 'mean', 'confidence', 'A', '68.8%'), (1, 'figure', 'mean', 'confidence', 'B', '67.5%'), (1, 'figure', 'mean', 'confidence', 'C', '75.0%')], unexpected [(1, 'figure', 'mean', 'Mean confidence (%)', 'A', '68.8'), (1, 'figure', 'mean', 'Mean confidence (%)', 'B', '67.5'), (1, 'figure', 'mean', 'Mean confidence (%)', 'C', '75.0')], findings ['MEAN Unmapped column: Mean confidence (%)', 'MEAN Unmapped column: Mean confidence (%)', 'MEAN Unmapped column: Mean confidence (%)'] |


## Freeze

Commit 908c5ca2474a806fec5a11fbe69f96e3a6168c9a at 2026-12-28T00:26:27+05:30. First holdout request reserved at 2026-12-27T18:56:49.993446+00:00.

Holdout manifest SHA-256 before and after: e824f708e84801c37957646fe0287d943ab652a4fec2d6f14a88acd980681fd1. Evaluator digest before and after: 1ee0d967ac3dbce904528bbe8a4533a35b09a8590b2bcbd5b8e5d6549cf32ff8.

## Protocol

Both arms used nvidia/Nemotron-3.5-Super-VL directly at https://api.tokenfactory.nebius.com/v1/chat/completions at temperature zero. Calibration 1 used default reasoning. After length stops we requested chat_template_kwargs.enable_thinking=false equally in both arms for calibration 2 and holdout, retaining the same 12,288 cap and tasks. Both calibrations are shown. The reasoning setting may affect baseline arithmetic as well as latency. One request per case per arm per stage, including both pages when present. The text arm receives PDF text, CSV and split JSON. The vision arm receives only page images, then Python checks the transcription against the files. The paired comparison changes both vision and verification. It cannot isolate their separate effects.

A missing required seed is a discrepancy under the printed protocol. Incomplete evidence abstains. Contradictions take precedence. Unscored attempts stay in accuracy denominators and cannot be true positives. Precision and recall target DISCREPANCY. FPR counts only clean controls predicted DISCREPANCY. Latency measures HTTP round trips, p50 is median and p95 nearest rank.

Usage pricing in USD per million tokens: 0.30 input, 0.06 cached when identified, 0.90 completion. Costs exclude tax. The runner encumbers a full context and output ceiling with a 20% cushion before each send. Unresolved attempts retain that amount. No paid fallback or deployment. Raw visible outputs, usage and reasoning lengths are in eval/results. No private reasoning text is retained.

Synthetic benchmark only. The studies use controlled templates and simplified records. The deliberately enriched error prevalence does not estimate production prevalence. A correct verdict alone does not prove every claim was recovered.

## Holdout error evidence

Verbatim first non-PASS card fields for each incorrect Errata verdict, plus the two correct figure verdicts with a unit error. All claim-level evidence is in the JSONL files.

| Case | Expected | Actual | rule_id | extracted_claim | expected_from_data | raw_evidence |
|---|---|---|---|---|---|---|
| H01 | PASS | ABSTAIN | MEAN | 74.0 | Unavailable | Unmapped column: Mean confidence (%) |
| H03 | PASS | ABSTAIN | MEAN | 75.4% | Unavailable | Unmapped column: Mean confidence by zone (%) |
| H06 | PASS | ABSTAIN | MEAN | 65.7 | Unavailable | Unmapped column: Mean confidence (%) |
| H07 | PASS | ABSTAIN | MEAN | 65.8% | Unavailable | Unmapped column: Mean confidence (%) |
| H08 | PASS | DISCREPANCY | MEAN | 83.4 | 0.8 | sum(confidence) / n = 25.864 / 31 = 0.8343225806451612903225806452; n=31; filter={'zone': 'A'}; confidence[:5]=['0.850', '0.745', '0.883', '0.882', '0.798'] |
| H27 | DISCREPANCY | ABSTAIN | MEAN | 78.2 | Unavailable | Unmapped column: Mean confidence (%) |
| H28 | DISCREPANCY | ABSTAIN | CONFIDENCE | 75.6% | Unavailable | Unsupported metric |
| H29 | DISCREPANCY | ABSTAIN | MEAN | 74.2% | Unavailable | Unmapped column: Mean (%) |
| H30 | DISCREPANCY | ABSTAIN | MEAN | 78.0% | Unavailable | Unmapped column: Mean confidence by zone (%) |
| H31 | DISCREPANCY | DISCREPANCY | MEAN | 73.6 | 0.7 | sum(confidence) / n = 19.878 / 27 = 0.7362222222222222222222222222; n=27; filter={'zone': 'A'}; confidence[:5]=['0.830', '0.744', '0.795', '0.676', '0.655'] |
| H32 | DISCREPANCY | ABSTAIN | MEAN | 68.4 | Unavailable | Unmapped column: Mean confidence by zone (%) |
| H33 | DISCREPANCY | ABSTAIN | MEAN | 68.8 | Unavailable | Unmapped column: Mean confidence (%) |
| H34 | DISCREPANCY | DISCREPANCY | MEAN | 71.3 | 0.7 | sum(confidence) / n = 22.825 / 32 = 0.71328125; n=32; filter={'zone': 'A'}; confidence[:5]=['0.767', '0.789', '0.711', '0.799', '0.660'] |

Nine incorrect verdicts used a chart title or axis label in place of the CSV header. H28 used series names as metric operators. H08 omitted all six percentage signs, causing comparisons between percentages and fractions. H31 and H34 also omitted percentage signs. Each flagged all six bars even though only one was altered. Their correct case labels do not demonstrate reliable visual localization. The text baseline predicted discrepancy in 38 of 40 cases, including every chart case, without seeing the plotted numbers.

The first calibration baseline truncated on D03, D06 and D11. Calibration cost across both rounds was $0.14289120. Holdout cost was $0.08536380. Total token count across all calls was 487,052.

## Reproducing the report

The frozen report script divides by zero for category F1 when neither actual nor predicted positives exist. The reporting command below computes only the requested category accuracy for those subgroups. Overall statistics and all stored predictions are unchanged. Run from the repo root with the virtual environment activated.

~~~python
from scripts import benchmark_report as b
def tally(rows):
    if len(rows)>=12:
        return original(rows)
    return [b.frac(sum(x.get("verdict")==x["truth"]["verdict"] for x in rows),len(rows))]
original=b.breakdown
b.breakdown=tally
b.report()
~~~


# Section B / Unseen holdout-40-v2

Phase 3B compared the same model and reasoning-off setting across both arms. The VLM saw the page images and CSV headers only. The text-only arm received the PDF text, CSV and manifest. These are different synthetic cases from v1. The change in scores is descriptive and cannot by itself isolate the effect of the repair.

| Split | System | Accuracy | Precision | Recall | F1 | Clean FPR | Abstain accuracy | Unscored | Exact localization |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| dev initial | vlm_deterministic | 9/12 (75.0%) | 5/5 (100.0%) | 5/7 (71.4%) | 0.833 | 0/3 (0.0%) | 2/2 (100.0%) | 0 | 0/2 |
| dev corrected | vlm_deterministic | 12/12 (100.0%) | 7/7 (100.0%) | 7/7 (100.0%) | 1.000 | 0/3 (0.0%) | 2/2 (100.0%) | 0 | 2/2 |
| holdout-40-v2 | text_only_llm | 24/40 (60.0%) | 22/36 (61.1%) | 22/24 (91.7%) | 0.733 | 8/10 (80.0%) | 0/6 (0.0%) | 0 | n/a |
| holdout-40-v2 | vlm_deterministic | 22/40 (55.0%) | 16/16 (100.0%) | 16/24 (66.7%) | 0.800 | 0/10 (0.0%) | 6/6 (100.0%) | 0 | 8/8 |


| Category | System | Correct | Precision | Recall | F1 | PASS | DISCREPANCY | ABSTAIN | Unscored |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| clean | text_only_llm | 2/10 (20.0%) | 0/8 (0.0%) | n/a | 0.000 | 2 | 8 | 0 | 0 |
| table | text_only_llm | 6/8 (75.0%) | 6/6 (100.0%) | 6/8 (75.0%) | 0.857 | 2 | 6 | 0 | 0 |
| split | text_only_llm | 8/8 (100.0%) | 8/8 (100.0%) | 8/8 (100.0%) | 1.000 | 0 | 8 | 0 | 0 |
| figure_mismatch_bug | text_only_llm | 8/8 (100.0%) | 8/8 (100.0%) | 8/8 (100.0%) | 1.000 | 0 | 8 | 0 | 0 |
| insufficient | text_only_llm | 0/6 (0.0%) | 0/6 (0.0%) | n/a | 0.000 | 0 | 6 | 0 | 0 |
| clean | vlm_deterministic | 0/10 (0.0%) | n/a | n/a | n/a | 0 | 0 | 10 | 0 |
| table | vlm_deterministic | 0/8 (0.0%) | n/a | 0/8 (0.0%) | 0.000 | 0 | 0 | 8 | 0 |
| split | vlm_deterministic | 8/8 (100.0%) | 8/8 (100.0%) | 8/8 (100.0%) | 1.000 | 0 | 8 | 0 | 0 |
| figure_mismatch_bug | vlm_deterministic | 8/8 (100.0%) | 8/8 (100.0%) | 8/8 (100.0%) | 1.000 | 0 | 8 | 0 | 0 |
| insufficient | vlm_deterministic | 6/6 (100.0%) | n/a | n/a | n/a | 0 | 0 | 6 | 0 |


| Split | System | Mean s | p50 s | p95 s | Length | Invalid | Input | Output | USD |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| dev initial | vlm_deterministic | 2.141 | 2.194 | 2.478 | 0 | 0 | 37266 | 3076 | 0.01394820 |
| dev corrected | vlm_deterministic | 2.254 | 2.245 | 2.634 | 0 | 0 | 38130 | 3736 | 0.01480140 |
| holdout-40-v2 | text_only_llm | 1.214 | 1.078 | 1.807 | 0 | 0 | 113415 | 5653 | 0.03911220 |
| holdout-40-v2 | vlm_deterministic | 2.593 | 2.428 | 4.250 | 0 | 0 | 115540 | 13588 | 0.04689120 |


Dev USD 0.02874960. Holdout USD 0.08600340. Total USD 0.11475300. Unresolved reservations 0, held USD 0.00000000. Costs are pre-tax using response usage. Missing cache counts are billed at the full input rate in this estimate.

The initial dev run confused the grouping column with the series. The second run requested a caption and distinct measurement. Offline replay normalized unique case-insensitive grouping headers (Zone and zone) without changing any verdict. Exact localization requires complete one-to-one recovery of the printed page, series, group field, group value and plotted numbers. Only the planted item may be flagged. Every other chart item must pass. The baseline has no structured mark-level output. Undefined ratios are n/a.

## Errata verdict or localization failures

| Case | Variant | Expected | Actual | Finding evidence |
| --- | --- | --- | --- | --- |
| V01 | axis | PASS | ABSTAIN | N  33 vs Unavailable Zero rows in denominator after filtering / MEAN  71.1% vs Unavailable Zero rows in denominator after filtering |
| V02 | near | PASS | ABSTAIN | N  56 vs Unavailable Zero rows in denominator after filtering / MEAN  0.84 vs Unavailable Zero rows in denominator after filtering |
| V03 | zero | PASS | ABSTAIN | N  79 vs Unavailable Zero rows in denominator after filtering / MEAN  0.701 vs Unavailable Zero rows in denominator after filtering |
| V04 | bom | PASS | ABSTAIN | N  102 vs Unavailable Zero rows in denominator after filtering / MEAN  0.776 vs Unavailable Zero rows in denominator after filtering |
| V05 | percent | PASS | ABSTAIN | N  31 vs Unavailable Zero rows in denominator after filtering / MEAN  68.7% vs Unavailable Zero rows in denominator after filtering |
| V06 | trace | PASS | ABSTAIN | N  54 vs Unavailable Zero rows in denominator after filtering / MEAN  0.729 vs Unavailable Zero rows in denominator after filtering |
| V07 | twin | PASS | ABSTAIN | N  77 vs Unavailable Zero rows in denominator after filtering / MEAN  0.756 vs Unavailable Zero rows in denominator after filtering |
| V08 | cleanf1 | PASS | ABSTAIN | N  100 vs Unavailable Zero rows in denominator after filtering / MACRO_F1  0.749 vs Unavailable Zero rows in denominator after filtering |
| V09 | cleanstd | PASS | ABSTAIN | N  29 vs Unavailable Zero rows in denominator after filtering / STD  0.061 vs Unavailable Zero rows in denominator after filtering |
| V10 | cleanmean | PASS | ABSTAIN | N  52 vs Unavailable Zero rows in denominator after filtering / MEAN  0.690 vs Unavailable Zero rows in denominator after filtering |
| V11 | mean | DISCREPANCY | ABSTAIN | N  75 vs Unavailable Zero rows in denominator after filtering / MEAN  75.7% vs Unavailable Zero rows in denominator after filtering |
| V12 | f1 | DISCREPANCY | ABSTAIN | N  98 vs Unavailable Zero rows in denominator after filtering / MACRO_F1  0.802 vs Unavailable Zero rows in denominator after filtering |
| V13 | count | DISCREPANCY | ABSTAIN | MEAN  0.768 vs Unavailable Zero rows in denominator after filtering / INCOMPLETE_TABLE  Unavailable vs Unknown Missing count or estimate |
| V14 | round | DISCREPANCY | ABSTAIN | N  50 vs Unavailable Zero rows in denominator after filtering / MEAN  0.84 vs Unavailable Zero rows in denominator after filtering |
| V15 | mean2 | DISCREPANCY | ABSTAIN | N  73 vs Unavailable Zero rows in denominator after filtering / MEAN  0.700 vs Unavailable Zero rows in denominator after filtering |
| V16 | f1b | DISCREPANCY | ABSTAIN | N  96 vs Unavailable Zero rows in denominator after filtering / MACRO_F1  0.825 vs Unavailable Zero rows in denominator after filtering |
| V17 | count2 | DISCREPANCY | ABSTAIN | N  121 vs Unavailable Zero rows in denominator after filtering / MEAN  0.786 vs Unavailable Zero rows in denominator after filtering |
| V18 | round2 | DISCREPANCY | ABSTAIN | N  48 vs Unavailable Zero rows in denominator after filtering / MEAN  0.84 vs Unavailable Zero rows in denominator after filtering |


Baseline verdict errors: V01, V03, V04, V05, V06, V07, V09, V10, V17, V18, V35, V36, V37, V38, V39, V40.

## Integrity

Freeze 696f4bceafcb7f815c4256ad8998b86d953df388 at 2026-12-28T01:17:14+05:30. First v2 reservation 2026-12-27T19:47:31.750217+00:00.

Fixture SHA-256 before and after b8bc12d5751769977555d960aef85daeefc674a59dafeae6f64eeda933d1ea55. Evaluator SHA-256 before and after a2e9dff44aabb1b95c3b17961896bb0278a879801c2b43c93f1a511c52c9ba6e.

Receipts and reservations are in eval/phase3b. Run python scripts/report_phase3b.py to reproduce this report from local files without inference.

## Interpretation of frozen findings

The 8/8 exact figure localizations meet the chart criterion. Overall accuracy was 22/40, below the text baseline's 24/40. Every clean control and every table bug received ABSTAIN. The zero clean false-positive rate therefore coexists with zero verified clean cases.

Across 79 extracted table claims, 78 used All as a literal category under Load or load. The CSV has K, L and M, so applying that filter selected no observations. V13 additionally omitted the count claim. This affected the interpretation of correctly abstained cases too. The 6/6 insufficient-evidence verdicts cannot establish that the intended missing evidence was identified in each case. No corrective rerun was performed. This interpretation was added after the frozen report tables were generated.


# Section C / Unseen holdout-40-v3

Phase 3C compared the same model and reasoning-off setting across both arms. The VLM saw the page images and CSV headers only. The text-only arm received the PDF text, CSV and manifest. These are different synthetic cases from v1 and v2. The change in scores is descriptive and cannot by itself isolate the effect of the repair.

| Split | System | Accuracy | Precision | Recall | F1 | Clean FPR | Abstain accuracy | Unscored | Exact localization | Exact abstention |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| dev-12 | vlm_deterministic | 12/12 (100.0%) | 7/7 (100.0%) | 7/7 (100.0%) | 1.000 | 0/3 (0.0%) | 2/2 (100.0%) | 0 | 2/2 | 2/2 |
| holdout-40-v3 | text_only_llm | 22/40 (55.0%) | 22/38 (57.9%) | 22/24 (91.7%) | 0.710 | 10/10 (100.0%) | 0/6 (0.0%) | 0 | n/a | n/a |
| holdout-40-v3 | vlm_deterministic | 37/40 (92.5%) | 22/22 (100.0%) | 22/24 (91.7%) | 0.957 | 0/10 (0.0%) | 6/6 (100.0%) | 0 | 8/8 | 6/6 |


| Category | System | Correct | Precision | Recall | F1 | PASS | DISCREPANCY | ABSTAIN | Unscored |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| clean | text_only_llm | 0/10 (0.0%) | 0/10 (0.0%) | n/a | 0.000 | 0 | 10 | 0 | 0 |
| table | text_only_llm | 7/8 (87.5%) | 7/7 (100.0%) | 7/8 (87.5%) | 0.933 | 1 | 7 | 0 | 0 |
| split | text_only_llm | 8/8 (100.0%) | 8/8 (100.0%) | 8/8 (100.0%) | 1.000 | 0 | 8 | 0 | 0 |
| figure_mismatch_bug | text_only_llm | 7/8 (87.5%) | 7/7 (100.0%) | 7/8 (87.5%) | 0.933 | 1 | 7 | 0 | 0 |
| insufficient | text_only_llm | 0/6 (0.0%) | 0/6 (0.0%) | n/a | 0.000 | 0 | 6 | 0 | 0 |
| clean | vlm_deterministic | 9/10 (90.0%) | n/a | n/a | n/a | 9 | 0 | 1 | 0 |
| table | vlm_deterministic | 6/8 (75.0%) | 6/6 (100.0%) | 6/8 (75.0%) | 0.857 | 0 | 6 | 2 | 0 |
| split | vlm_deterministic | 8/8 (100.0%) | 8/8 (100.0%) | 8/8 (100.0%) | 1.000 | 0 | 8 | 0 | 0 |
| figure_mismatch_bug | vlm_deterministic | 8/8 (100.0%) | 8/8 (100.0%) | 8/8 (100.0%) | 1.000 | 0 | 8 | 0 | 0 |
| insufficient | vlm_deterministic | 6/6 (100.0%) | n/a | n/a | n/a | 0 | 0 | 6 | 0 |


| Split | System | Mean s | p50 s | p95 s | Length | Invalid | Input | Output | USD |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| dev-12 | vlm_deterministic | 2.165 | 2.209 | 2.683 | 0 | 0 | 39582 | 3736 | 0.01523700 |
| holdout-40-v3 | text_only_llm | 1.060 | 0.950 | 1.618 | 0 | 0 | 119522 | 5679 | 0.04096770 |
| holdout-40-v3 | vlm_deterministic | 2.345 | 2.267 | 3.266 | 0 | 0 | 120420 | 13945 | 0.04867650 |


Dev USD 0.01523700. Holdout USD 0.08964420. Total USD 0.10488120. Unresolved reservations 0, held USD 0.00000000. Costs are pre-tax using response usage. Missing cache counts are billed at the full input rate in this estimate.

The v2 V13 response stopped normally but contained only page 2 claims, omitting the page 1 count of 29 before parsing. A successful evidence abstention requires the planted page, field, operation, value, filter and cause, without other failing checks. Exact localization requires complete one-to-one recovery of the printed page, series, group field, group value and plotted numbers. Only the planted item may be flagged. Every other chart item must pass. The baseline has no structured mark-level output. Undefined ratios are n/a.

## Errata verdict or localization failures

| Case | Variant | Expected | Actual | Finding evidence |
| --- | --- | --- | --- | --- |
| C08 | cleanf1 | PASS | ABSTAIN | MACRO_F1  0.794 vs Unavailable Unmapped column: predicted; normalized_aggregate_filter={'cohort': 'Combined'} |
| C12 | f1 | DISCREPANCY | ABSTAIN | MACRO_F1  0.814 vs Unavailable Unmapped column: predicted; normalized_aggregate_filter={'cohort': 'Combined'} |
| C16 | f1b | DISCREPANCY | ABSTAIN | MACRO_F1  0.915 vs Unavailable Unmapped column: predicted; normalized_aggregate_filter={'cohort': 'Combined'} |


Baseline verdict errors: C01, C02, C03, C04, C05, C06, C07, C08, C09, C10, C14, C29, C35, C36, C37, C38, C39, C40.

## Integrity

Freeze e6a07c062f2c0662b830fdf45c431899f30329d6 at 2026-12-28T01:29:18+05:30. First v3 reservation 2026-12-27T19:59:31.544276+00:00.

Fixture SHA-256 before and after c16f9a9fa6fd932ecabf7c4c675949c2de5b5d393ce1a754df8baee948a7890b. Evaluator SHA-256 before and after 3c488235bd69059fee99e3a414a6d91f77490717d119e31a5a853d411c7be052.

Receipts and reservations are in eval/phase3c. Run python scripts/report_phase3c.py to reproduce this report from local files without inference.
