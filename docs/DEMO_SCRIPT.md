# Errata · 2:35 recording script

Warm the demo first. Record only the desk and repository. Use the verified bundles throughout. Read only the quoted lines.

## 0:00–0:20 · Open Figure mismatch and expand Deterministic proof

> Look at the red outline around Figure One. The paper reports ninety-five percent. The raw scores are eighty-nine, ninety and ninety-one. Divide their sum by three and you get ninety percent. That five-point error lives entirely inside the chart. Searching the PDF text would miss it.

## 0:20–0:55 · Select Split leakage, open the manifest, then Table arithmetic, Reverify and export Markdown

> Now check the split manifest. These two records, id001 and id002, appear in both training and test data. That overlap can make a model look better than it is. A reviewer can take those exact identifiers back to the experiment.
>
> Here the table says eighty-seven, but the mean is eighty-four. I can reverify the saved extraction in Python for free and export the proof for my coauthor.

## 0:55–1:25 · Select insufficient_evidence_abstain, then open and close Live upload audit

> What if the authors left out the ablation data? Errata refuses to bluff when raw data is missing. It marks this claim as an abstention and explains what evidence we need.
>
> You can explore five examples without a key. To try your own public paper, bring your own Nebius key, a CSV and a split manifest. The key stays in memory for that request.

## 1:25–2:05 · Open Benchmark and point to the two columns, then the three misses

> We tested the same Nemotron model on forty unseen synthetic papers through Nebius Token Factory. Text alone scored fifty-five percent and falsely flagged every clean paper. Errata scored ninety-two point five percent with zero clean false alarms.
>
> It pinpointed all eight planted chart errors and correctly explained all six evidence gaps. Text alone abstained on none. Three other cases returned abstentions because extraction missed a prediction column called output. The vision pipeline averaged about 0.12 cents per paper.

## 2:05–2:35 · Show the README pipeline and MIT license, then return to Figure 1

> Here’s how it works. We send rendered pages and column names directly to Nemotron on Nebius Token Factory. Python checks the extracted claims against the original records. Each finding links the paper to a calculation you can reproduce.
>
> The code, frozen tests and receipts are on GitHub under the MIT license. Before you publish a result, check the number behind the chart.
