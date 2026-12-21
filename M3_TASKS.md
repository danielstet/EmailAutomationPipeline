# M3 tasks: who does what

**Deadline: Wednesday 23/12, 14:00** (the results page link goes into Moodle).
**Demo: 23/12, start of the session:** open the page and explain one row the model got wrong.

This file is the hand-off between the two of us (and our Claude sessions). If you're
Claude: read `CLAUDE.md` first, then this file, then do the tasks for the person
you're working with. Tick a box only after its check has passed.

## Where things stand (20/12)

- **PR #1 "M3: department model and results page" is approved by Daniel and merged into `main`** (20/12).
- **The page is live:** <https://danielstet.github.io/EmailAutomationPipeline/> (GitHub Pages from
  `main` / `/docs`). Checked in a fresh browser: 5 approaches in the table, 30 rows, 12 marked wrong,
  chart and headline shown, no errors.
- Daniel re-ran `model.ipynb` in a fresh venv (commit `c46acc8` on `main`): no error cells, results
  identical, only the "generated" date changed.
- Still open: Or's own wording of sections 2 and 4 (new branch + PR), the demo, both Moodle links.

What's on `main`:

- `model.ipynb`: baseline, keyword rule and three TF-IDF models (Logistic Regression,
  Linear SVM, Complement Naive Bayes) for `department`, test set only. Honest check
  (overfitting + leakage) in section 4. Its last cell writes the results into the page.
- `docs/index.html`: the results page (GitHub Pages). Sections 2 (our choice) and
  4 (what we see + one wrong row) are written.
- `requirements.txt`: `scikit-learn==1.9.*` added.
- `docs/.nojekyll` + `mkdocs.yml`: the page and the MkDocs docs site live side by side in `docs/`.
- Results (test): Linear SVM macro-F1 **0.76** / accuracy **91.3%**, Logistic Regression
  0.65, Complement NB 0.35, keyword rule 0.33, baseline 0.18.

## Rules from the M3 brief (don't break these)

1. The 30 page rows are drawn by code (6 per department, seed 42, decided in advance).
   **Never re-draw because a sample "looks bad."**
2. Results only from the **test** set. Model inputs are `subject` + `body` only.
3. Never edit the `m3-data` JSON block in `docs/index.html` by hand: re-run `model.ipynb`.
   The text sections of the page are safe; the notebook only rewrites that block.
4. Who did what is graded from GitHub: each of us commits our own role's work from our own account.
5. A model that doesn't beat the baseline is not a failure; say so and explain why.

## Daniel (Data, Developer)

Your role is graded on: **the table, the 30 rows, the honest check** (Data) and
**the notebook running end to end** (Developer).

- [x] **Review the pull request** and check the honest check sentences in `model.ipynb`
      section 4 and the 30 rows on the page. Push any fixes from your account to `m3-model`.
      *Check:* the numbers in each written conclusion match the table above it.
- [x] **Run the notebook yourself and commit the result** (your Developer evidence).
      In a fresh venv: `pip install -r requirements.txt`, then `jupyter notebook model.ipynb`
      → Kernel → *Restart & Run All*.
      *Check:* no error cell; `git diff docs/index.html` shows only the "generated" date
      changing. Commit `model.ipynb` + `docs/index.html` to `m3-model`.
      *Done 20/12 (`c46acc8`), committed straight to `main` after the merge.*
- [x] **Approve and merge the pull request** into `main` (the brief requires a teammate's approval).
      *Check:* the PR shows your approval before the merge.
      *Done 20/12. Note: the approval (18:31 UTC) came 5 minutes after the merge (18:26); the PR
      still shows "Approved". For the next PR: approve first, then merge.*
- [x] **Turn on GitHub Pages** (only the repo owner can): Settings → Pages →
      *Deploy from a branch* → `main` / `/docs` → Save.
      *Check:* after 1–2 minutes <https://danielstet.github.io/EmailAutomationPipeline/>
      opens the page from a private/incognito window, with the table and 30 rows filled in
      (not "Run model.ipynb to fill in the results").
      *Done: live, built from `c46acc8`.*
- [ ] **Paste the page link into Moodle** before 23/12 14:00.

## Or (Product, UX / UI)

Your role is graded on: **the choice and the demo** (Product) and **a page that's clear
to the reader** (UX / UI).

- [x] Sections 2 and 4 of the page (choice + explanation) written.
- [ ] **Read sections 2 and 4 and make them yours:** you'll be asked about them in the demo.
      Do it on a new branch from `main` and open a PR for Daniel to approve (approve, *then* merge).
- [ ] **Final read of the page** on the live link, on a laptop and on a phone.
      *Check:* every number on the page matches `model.ipynb`; nothing scrolls sideways on the phone.
- [ ] **Prepare the demo** (3 minutes): open the live page → the table (why Linear SVM) →
      the 30 rows (why 18/30 vs. 91.3%) → row 17 (why we think the label, not the model, is wrong).
- [ ] **Paste the page link into Moodle** before 23/12 14:00.

## Checks before submitting (either of us)

| Check | How | Expected |
|---|---|---|
| Notebook runs end to end | fresh venv, `jupyter nbconvert --to notebook --execute model.ipynb` (and `eda.ipynb`) | exit 0, no error cells |
| Results reproducible | re-run `model.ipynb`, then `git diff docs/index.html` | only the date changes |
| Page renders | open `docs/index.html` locally and the live link | 5 approaches in the table, 30 rows, 12 marked wrong |
| Docs site still builds | `mkdocs build --strict` | exit 0 |
| Live link | incognito window | page loads with results |
| Team table | README → Team & roles | both of us listed with roles |
