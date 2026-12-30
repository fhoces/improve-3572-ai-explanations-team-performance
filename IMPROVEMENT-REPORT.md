# Improvement report: Does the Whole Exceed its Parts? AI explanations and team performance

| | |
|---|---|
| Study | Does the Whole Exceed its Parts? The Effect of AI Explanations on Complementary Team Performance |
| Authors | Gagan Bansal, Tongshuang Wu, Joyce Zhou, Raymond Fok, Besmira Nushi, Ece Kamar, Marco Tulio Ribeiro and Daniel S. Weld, 2021 |
| Version used | arXiv 2006.14779, version 3 (January 2021), https://arxiv.org/pdf/2006.14779v3. Page numbers are those of this PDF |
| Census score before | 3 of 6: code not published; the decisions of the participants and the survey answers are public |
| Census score after | 6 of 6: code written by the census project runs from the public decisions and gives Figure 4A; mark "our code" |
| Date | 25 December 2026 |
| Done by | Claude Opus 5.6 (search, code, checks, report, and a second check by a separate agent), under the census project's improvement protocol |
| Cost | 2.86 dollars at API list prices: 1.39 for the searches, the code and its checks and 1.47 for the second check and this repository |

## 1. Summary
The authors published every decision of their participants, but no code for the step from these decisions to their results. This work adds that code. It gives all 17 points of Figure 4A (page 8), the main
output of the paper, within 0.0015 on a scale from 0 to 1. With the axis of the figure read exactly, 16 of the 17 agree to four decimals and one is 0.0009 away. The finding is the same: no form of explanation makes a person and an AI together significantly more accurate than showing the AI's confidence alone.

## 2. What the authors published
- Their repository, https://github.com/uw-hai/Complementary-Performance (last change 20 September 2025): the decisions before and after the removal of participants, the survey answers, the task examples
  and a readme. No code. Looked at again on 25 December 2026: unchanged.
- The supplement on the publisher's page, opened in a browser on 23 December 2026: an appendix of the paper. No code and no data.
- GitHub, searched on 25 December 2026 by the title words and an author's name: only the repository above.
- Zenodo, Hugging Face and the web, searched on 22 December 2026: nothing more by the authors. OSF returned an error and Harvard Dataverse refused the script.

## 3. What was improved
- **From decisions to Figure 4** (folder `code`). The program reads the 66,040 posted decisions, computes the accuracy of each participant and then the mean, the standard deviation and the 95% interval of
  each condition. It does this for the three data sets: beer reviews, Amazon book reviews and law school admission questions (LSAT).
- **The tests of the paper.** The program runs the 11 comparisons printed on pages 7 and 8, and compares each explanation condition with the confidence condition.
- **The values of the figure.** Figure 4 is stored in the PDF as a drawing with exact positions. The program reads the position of each point, which gives a target with about four digits. The text prints
  only some values, with two digits.
- **The rule for removing participants.** A second run starts from the decisions before removal and applies the rule of page 7.

## 4. How it was checked
The match rule was fixed before the program was written. A point had to lie within 0.002 of the drawn point. The work was not blind: earlier reading notes of the census already held some of these means.
All checks are in `out/checks.txt`.
A separate agent then made its own version of the 17 means and its own reading of the figure before it opened this code. Its script is `test/second_check.py` and its output `log/second_check.txt`.

| Check | Ours | Paper | Result |
|---|---|---|---|
| Points of Figure 4A within 0.002 (the rule fixed before) | 17 of 17 | 17 | passed |
| Second check, axis read exactly: points of Figure 4A within 0.0001 | 16 of 17 | 17 | 1 is 0.0009 away (LSAT, top prediction explained) |
| Explanation conditions significantly better than confidence alone | 0 of 11 | 0 | passed |
| Beer, people alone | 0.816 (sd 0.092) | 0.82 (sd 0.09) | passed |
| Beer, with the AI's confidence | 0.895 (sd 0.049) | 0.89 (sd 0.05) | passed |
| Beer, with the top prediction explained | 0.885 (sd 0.058) | 0.88 (sd 0.06) | mean falls short: 0.8852 rounds to 0.89 |
| Gain from the AI's confidence over people alone, LSAT | 20.04% | 20.1% | falls short in the last digit |
| Gain from the AI's confidence over people alone, Amazon books | 3.4% | 2.2% | falls short |
| Printed tests, statistic and p | 8 of 11 | 11 | 3 fall short |
| Points of Figure 4B within 0.002 | 33 of 34 | 34 | 1 falls short (LSAT, top prediction explained, AI wrong) |
| Ends of the 95% intervals of Figure 4A within 0.003 | largest gap 0.0031 | | falls short |

About the checks that fall short:

- **Beer, top prediction explained, 0.88.** The point that the authors drew in Figure 4A reads 0.8852, the same as ours.
- **Amazon books, 2.2%.** The points drawn in Figure 4A also give 3.4%.
- **LSAT, 20.1%.** The points drawn in Figure 4A give 20.0%, the same as ours.
- **LSAT, top prediction explained.** The filtered file leaves out one participant whom the stated rule keeps (median time 3.4 seconds, limit 3). Page 7 says that 508 people took part for LSAT; the file holds 507, and 508 with this
  participant. With this participant, the point of Figure 4A, the two points of Figure 4B and the printed test against the top-two explanations (0.42, p .68) all agree. The p value of the test against
  confidence alone then agrees too (.64), and its statistic does not (0.466 against 0.427). This was found after the first run, and the result above does not use it.
- **Amazon books, last test.** The p value is 0.438 and the paper prints .43.
- **Intervals.** The paper does not say how they were computed. With the axis read exactly the largest gap is 0.0024.

**How the axis was read.** The main program takes the ends of the axis line as the ends of the scale. The marks of this kind of drawing sit half a pixel beside that line, so every drawn value in `out` is 0.0006 too
low (0.0015 in Figure 4B). The figure itself shows this: the line for the AI's own accuracy then reads 0.8393 and not the printed 0.84. The second check corrects the reading with that line, which does not depend on
the participants. The means do not change. The largest gap in Figure 4A goes from 0.0015 to 0.0009. With the LSAT participant put back, all 17 points of Figure 4A and all 34 of Figure 4B agree within 0.0001.

Four wrong versions were run to see that the rule can fail: no removal of participants (5 of 17 points), two conditions swapped (11), the AI's answer in place of the person's (0) and no difference between
conditions (2). All fail, as they should. A planted error in the code was also caught. A run from a clean copy gave the same files.

## 5. What it does not do
- It does not repeat the experiment, the training of the AI models or the choice of the 50, 50 and 20 examples.
- It does not cover the survey answers (Figures 7 and 8, Table 3) or the agreement with the AI (Figures 5 and 6).
- It says nothing on how far the result holds beyond paid online workers in the United States and these three tasks.

## 6. Choices the paper does not state
The full list is in `out/choices.tsv`. Those that matter:

- **Four ids with 100 answers.** In the beer data, four ids hold two full sets of 50 answers. Each set is counted as one participant. The files support this: each of the four ids also sent in the survey twice. The
  paper does too: page 7 says that 566 people were recruited for beer, and the filtered file holds 566 sets (562 ids). For Amazon books both numbers are 552. Also, the drawn points and the four printed beer tests agree only with this count. With one participant per
  id, 16 of the 17 points stay within 0.002. The means are then 0.8955 in place of 0.8946 (confidence), 0.8786 in place of 0.8759 (top two) and 0.8977 in place of 0.8974 (adaptive, expert). The first
  would round to 0.90, not to the printed 0.89. The finding stays the same.
- **Size of the groups.** Page 7 gives 93 to 101 participants per condition. In the filtered file the groups have 88 to 101 (beer), 90 to 95 (Amazon books) and 100 to 103 (LSAT).
- **Which file.** The authors' filtered file, because their readme says that the analyses use it. Our own use of the stated rule on the unfiltered file removes 66 participants against their 68 (the other two:
  the LSAT participant above, and one in beer with a median of 2.0007 seconds). It also gives 17 of 17 points.
- **Correction for many tests.** The paper names the Bonferroni correction and not the number of tests. The printed p values are those without correction. No comparison of an explanation with confidence
  alone is significant at 5 percent, with or without it. The smallest p without correction is 0.071, for a condition that is less accurate than confidence alone; among the 6 of 11 that are more accurate it is
  0.219. Not significant does not mean shown to be equal.

## 7. How to get the data
Both inputs are public and need no account. The addresses, dates and hashes are in `inputs/SOURCES.tsv`. The authors' repository states no licence, so their data are not copied here.

- `repo.zip`: the authors' repository at the commit named in `inputs/SOURCES.tsv`.
- `paper.pdf`: the paper, version 3 on arXiv.

## 8. How to run it
Python 3.11 with numpy 1.26.4, pandas 2.2.3, scipy 1.13.1 and PyMuPDF 1.27.2. From the folder `improved/`, with the two files in `inputs/`:

    python3 -I code/run_all.py inputs
    python3 -I test/diagnostics.py out inputs
    python3 -I test/second_check.py inputs

It takes a few seconds.

## 9. Files
There is no folder with files of the authors.

- `code/run_all.py`: the whole computation.
- `test/diagnostics.py`: the look at the misses, written after the first run.
- `test/second_check.py`: the second check, with its own means and its own reading of the figure.
- `inputs/SOURCES.tsv`: the inputs and where they come from.
- `log/frozen.txt`: the target, the match rule and the choices, fixed before the program was written, with dated additions.
- `log/diagnostics.txt` and `log/second_check.txt`: the output of the two scripts in `test`.
- `out`: `checks.txt`, `choices.tsv`, and the tables behind Figure 4A, Figure 4B and the tests.
