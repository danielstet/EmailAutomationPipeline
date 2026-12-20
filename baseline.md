# Baseline: always "support"

The simplest possible router: **send every email to `support`**, without reading it.
It's the number every model in M3 has to beat.

## What it's based on

`support` is by far the most common department. Of the 16,338 labelled emails in
`data/emails_clean.csv`, **12,826 (78.5%) are support**:

| Department | Emails | Share |
|---|---|---|
| support | 12,826 | 78.5% |
| billing | 2,415 | 14.8% |
| sales | 513 | 3.1% |
| hr | 348 | 2.1% |
| unclear | 236 | 1.4% |
| marketing | 0 | 0% (no data yet) |

For a classification task, the standard baseline is to always predict the most
common class (in scikit-learn, `DummyClassifier(strategy="most_frequent")`).
It needs no training and no features: it only knows how the labels are distributed.

## How well it does

| Data | Emails | Accuracy | Macro-F1 |
|---|---|---|---|
| All labelled emails | 16,338 | **78.5%** | **0.18** |
| Test set (20%, stratified, seed 42) | 3,268 | **78.5%** | **0.18** |

F1 per department on the test set: support **0.88**; billing, sales, hr and
unclear all **0.00**.

## Why accuracy alone is misleading

78.5% accuracy sounds good, but the baseline **never routes a single email to
billing, sales, hr or unclear**: every one of those emails (21.5% of the mail) ends
up in the wrong mailbox. Those small departments are exactly what the operations
manager needs the system for.

That's why our main metric is **macro-F1**: the average of the F1 scores of the
departments, each counting equally. The baseline gets 0.88 on support and 0 on the
other four, so its macro-F1 is (0.88 + 0 + 0 + 0 + 0) / 5 = **0.18**. A model can
only beat that by actually getting the small departments right.

## The bar for M3

| Approach (test set) | Macro-F1 | Accuracy |
|---|---|---|
| **Baseline: always support** | **0.18** | **78.5%** |
| Keyword rule | 0.33 | 83.9% |
| Linear SVM (chosen) | 0.76 | 91.3% |

Full comparison, with all three models: [`model.ipynb`](model.ipynb) and the
[results page](https://danielstet.github.io/EmailAutomationPipeline/).

*The spam baseline ("always not spam": 88.5% accuracy) is in the README; M3 models the department.*
