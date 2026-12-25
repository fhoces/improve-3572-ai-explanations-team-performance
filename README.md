# Improvement of "Does the Whole Exceed its Parts? The Effect of AI Explanations on Complementary Team Performance" (Bansal, Wu, Zhou, Fok, Nushi, Kamar, Ribeiro and Weld)

CHI Conference on Human Factors in Computing Systems, 2021 (arXiv 2006.14779, version 3).

**What was improved, and how it was checked: see the report, [IMPROVEMENT-REPORT.md](IMPROVEMENT-REPORT.md).**

This repository holds one improvement made by the census of quantitative analyses of AI and the US economy: Python code that goes from the
authors' public decision data to the accuracies in Figure 4A, the main output of the paper, with checks. The authors published the data and no code
for this step. Everything is in `improved/`. It holds none of the authors' materials and no input data.

## Where to get the original materials

- **The paper**: https://arxiv.org/pdf/2006.14779v3. Save it as `paper.pdf`. Published version: https://doi.org/10.1145/3411764.3445717.
- **The authors' data** (public, no licence stated): https://github.com/uw-hai/Complementary-Performance. Save the zip file named in
  `improved/inputs/SOURCES.tsv` as `repo.zip`.

## Running

Python 3 with numpy, pandas, scipy and PyMuPDF. From `improved/`, with the two files in `inputs/`:

    python3 -I code/run_all.py inputs            # all results, written to out/
    python3 -I test/diagnostics.py out inputs    # a look at the checks that fall short
    python3 -I test/second_check.py inputs       # the second check, with its own reading of the figure

Each takes a few seconds.
