"""Accuracy of people and AI together, from the posted decisions to Figure 4 and the tests of the paper.

python3 -I code/run_all.py <inputs folder> [--out <folder>]
The inputs folder holds repo.zip (the authors' repository) and paper.pdf (arXiv 2006.14779 version 3).
"""
import argparse, io, os, re, sys, zipfile
import numpy as np, pandas as pd, fitz
from scipy import stats

TOL, TOL_CI = 0.002, 0.003
TASKS = ['beer', 'amzbook', 'lsat']
ROWS = {t: ['Human', 'Conf.', 'Conf.+Single', 'Conf.+Double', 'Conf.+Adaptive', 'Conf.+Adaptive (Expert)'] for t in TASKS}
ROWS['lsat'] = ROWS['lsat'][:5]
NAMES = {'Human': 'Human', 'Conf.': 'Team (Conf)', 'Conf.+Single': 'Team (Explain-Top-1)', 'Conf.+Double': 'Team (Explain-Top-2)',
         'Conf.+Adaptive': 'Team (Adaptive, AI)', 'Conf.+Adaptive (Expert)': 'Team (Adaptive, Expert)'}
S, D, A, AE, C, H = 'Conf.+Single', 'Conf.+Double', 'Conf.+Adaptive', 'Conf.+Adaptive (Expert)', 'Conf.', 'Human'
# The tests in the order in which the paper prints them (pages 7 and 8): data set, first condition, second condition
PAIRS = [('beer', S, D), ('amzbook', S, D), ('lsat', S, D), ('beer', S, C), ('amzbook', S, C), ('lsat', S, C),
         ('beer', A, C), ('amzbook', A, C), ('lsat', A, C), ('beer', AE, A), ('amzbook', AE, A)]


def stop(msg):
    sys.exit('STOP: ' + msg)


def load(zpath, name):
    with zipfile.ZipFile(zpath) as z:
        hit = [n for n in z.namelist() if n.endswith('experiment-data/' + name)]
        if len(hit) != 1:
            stop(name + ' not found in repo.zip')
        d = pd.read_csv(io.BytesIO(z.read(hit[0])), index_col=0, dtype={'choice': str, 'y': str, 'pred': str, 'pred2': str})
    if d[['assignmentId', 'questionId', 'task', 'condition', 'time', 'choice', 'y', 'pred']].isna().any().any():
        stop('missing values in ' + name)
    d['part'] = d.groupby(['assignmentId', 'questionId']).cumcount()          # C3: a second full set of answers = a second assignment
    d['unit'] = d.assignmentId + '_' + d.part.astype(str)
    d['correct'] = (d.choice == d.y).astype(float)                            # C2
    d['ai_right'] = d.pred == d.y
    return d


def units(d, by='unit'):
    return d.groupby(['task', 'condition', by]).correct.mean().rename('acc').reset_index()


def means(d, by='unit'):
    g = units(d, by).groupby(['task', 'condition']).acc.agg(['mean', 'std', 'size'])
    return pd.DataFrame([dict(task=t, condition=c, **g.loc[(t, c)]) for t in TASKS for c in ROWS[t]])


def own_filter(d):
    """C1, variant: the rule of page 7 on the unfiltered file."""
    g = d.groupby('unit').agg(task=('task', 'first'), med=('time', 'median'), n=('choice', 'nunique'))
    bad = (g.med < np.where(g.task == 'lsat', 3, 2)) | ((g.task != 'lsat') & (g.n == 1))
    return d[~d.unit.isin(g.index[bad])], int(bad.sum())


def tint(x):
    c = x.get('color') or x.get('fill')
    if not c: return None
    for name, rgb in dict(axis=(.533,) * 3, blue=(.192, .510, .741), red=(.839, .153, .157), green=(.173, .627, .173)).items():
        if max(abs(a - b) for a, b in zip(c, rgb)) < .004: return name


def read_figure(pdf):
    """C9: positions of the marks of Figure 4 from the vector drawing on page 8."""
    page = pdf[7]
    dr = [(tint(x), x['type'], x['rect']) for x in page.get_drawings()]
    words = page.get_text('words')
    axes = sorted({tuple(round(v, 2) for v in r) for k, t, r in dr if k == 'axis' and r.width > 50}, key=lambda r: (r[0] > 300, r[1]))
    if len(axes) != 6: stop('Figure 4 axes not found')
    out, scales = [], []
    for i, (x0, y0, x1, _) in enumerate(axes):
        px = (x1 - x0) / 200
        ticks = sorted(r.x0 for k, t, r in dr if k == 'axis' and r.width < .01 and 2.5 < r.height < 4 and abs(r.y0 - y0) < .1 and x0 - 1 < r.x0 < x1 + 1)
        labs = sorted((w[0], float(w[4])) for w in words if re.fullmatch(r'[01]\.\d+', w[4]) and 0 < w[1] - y0 < 8 and x0 - 8 < w[0] < x1 + 8)
        if len(ticks) != len(labs): stop('ticks and labels differ')
        at = [round((t - x0) / px) for t in ticks]
        fits = [(lo, hi) for lo in range(0, 100) for hi in range(lo + 10, 101)
                if all(round((round(v * 100) - lo) / (hi - lo) * 200) == a for (_, v), a in zip(labs, at))]
        if len(fits) != 1: stop('axis limits not unique: %s' % fits)
        lo, hi = (v / 100 for v in fits[0])
        scales.append((i, lo, hi))
        val = lambda x: lo + (x - x0) / (x1 - x0) * (hi - lo)
        task = TASKS[i % 3]
        for colour in (['blue'] if i < 3 else ['red', 'green']):
            near = [(t, r) for k, t, r in dr if k == colour and x0 - 1 < r.x0 < x1 + 1 and 0 < y0 - r.y0 < 62]
            dots = sorted([r for t, r in near if t == 'f' and r.width < 8], key=lambda r: r.y0)
            bars = sorted([r for t, r in near if t == 's' and r.height < .01 and r.width > 1], key=lambda r: r.y0)
            if len(dots) != len(ROWS[task]) or len(bars) != len(dots):
                stop('marks of Figure 4: %s %s %d %d' % (task, colour, len(dots), len(bars)))
            for c, r, b in zip(ROWS[task], dots, bars):
                out.append(dict(panel='A' if i < 3 else 'B', task=task, condition=c, colour=colour,
                                drawn=val((r.x0 + r.x1) / 2), drawn_lo=val(b.x0), drawn_hi=val(b.x1)))
    return pd.DataFrame(out), scales


def read_text(pdf):
    t = ' '.join((pdf[6].get_text() + pdf[7].get_text()).split()).replace('𝑧', 'z').replace('𝑝', 'p').replace('𝜇', 'mu').replace('𝜎', 'sigma')
    z = re.findall(r'z ?= ?([-−]?[\d.]+), ?p ?= ?(\.\d+)', t)
    if len(z) != len(PAIRS): stop('printed tests found: %d' % len(z))
    g = re.search(r'gains of ([\d.]+)% and ([\d.]+)% over', t)
    a = re.search(r'mu ?= ?([\d.]+) ?± ?sigma ?= ?([\d.]+)\).*?accuracy \(([\d.]+) ?± ?([\d.]+)\)', t)
    b = re.search(r'being ([\d.]+) ?± ?([\d.]+) vs\. ([\d.]+) ?± ?([\d.]+)', t)
    if not (g and a and b): stop('printed values not found in the text')
    return z, g.groups(), a.groups(), b.groups()


def half_up(x, printed):
    n = len(printed.split('.')[1])
    return '%.*f' % (n, np.floor(abs(x) * 10 ** n + .5) / 10 ** n)


def rule(m, fig):
    """Rule 2a: every mean within the tolerance, and the signs of the differences from Team (Conf)."""
    j = m.merge(fig[fig.panel == 'A'], on=['task', 'condition'], validate='1:1')
    j['gap'] = j['mean'] - j.drawn
    sign = True
    for t in TASKS:
        k = j[j.task == t].set_index('condition')
        for c in ROWS[t][2:]:
            a, b = k['mean'][c] - k['mean'][C], k.drawn[c] - k.drawn[C]
            if abs(b) > TOL and np.sign(a) != np.sign(b): sign = False
    return j, bool((j.gap.abs() <= TOL).all() and sign), int((j.gap.abs() <= TOL).sum()), sign


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('inputs'); ap.add_argument('--out', default=None)
    a = ap.parse_args()
    out = a.out or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'out')
    os.makedirs(out, exist_ok=True)
    zp, pp = os.path.join(a.inputs, 'repo.zip'), os.path.join(a.inputs, 'paper.pdf')
    for p in (zp, pp):
        if not os.path.exists(p): stop('missing input ' + os.path.basename(p))
    pdf = fitz.open(pp)
    fig, scales = read_figure(pdf)
    ztxt, gains, conf_human, conf_top1 = read_text(pdf)
    d, raw = load(zp, 'decision-result-filter.csv'), load(zp, 'decision-result-prefilter.csv')
    lines = []
    def check(kind, name, ours, paper, ok):
        lines.append('%s\t%s\t%s\t%s\t%s' % (kind, name, ours, paper, 'passed' if ok else 'FAILED'))

    # Figure 4A
    m = means(d)
    j, ok, n, sign = rule(m, fig)
    j['name'] = [NAMES[c] if not (t == 'lsat' and c == A) else 'Team (Adaptive, Expert)' for t, c in zip(j.task, j.condition)]
    j['lo'], j['hi'] = j['mean'] - 1.96 * j['std'] / np.sqrt(j['size']), j['mean'] + 1.96 * j['std'] / np.sqrt(j['size'])
    j.drop(columns=['panel', 'colour']).round(5).to_csv(os.path.join(out, 'figure4a.csv'), index=False)
    check('MAIN 2a', 'Figure 4A, points within %.3f, largest gap %.4f' % (TOL, j.gap.abs().max()), '%d of 17' % n, '17', ok)
    for r in j.itertuples():
        check('point', '%s, %s' % (r.task, r.name), '%.4f' % r.mean, '%.4f' % r.drawn, abs(r.gap) <= TOL)
    ci = max((j.lo - j.drawn_lo).abs().max(), (j.hi - j.drawn_hi).abs().max())
    check('2e', 'ends of the intervals of Figure 4A, largest gap', '%.4f' % ci, 'at most %.3f' % TOL_CI, ci <= TOL_CI)

    # Tests
    u = units(d)
    acc = {k: v.acc.to_numpy() for k, v in u.groupby(['task', 'condition'])}
    fam = []
    for t in TASKS:
        ex = ROWS[t][2:]
        for c in ex:
            r = stats.ttest_ind(acc[t, c], acc[t, C])
            fam.append(dict(task=t, condition=c, difference=acc[t, c].mean() - acc[t, C].mean(), t=r.statistic, p=r.pvalue, p_bonferroni=min(1, r.pvalue * len(ex))))
    fam = pd.DataFrame(fam); fam.round(5).to_csv(os.path.join(out, 'explanations_against_confidence.csv'), index=False)
    better = fam[(fam.difference > 0) & (fam.p_bonferroni < .05)]
    check('MAIN 2b', 'explanation conditions significantly above Team (Conf)', '%d of %d (smallest corrected p %.2f)' % (len(better), len(fam), fam.p_bonferroni.min()), '0', len(better) == 0)
    rows = []
    for (t, c1, c2), (z, p) in zip(PAIRS, ztxt):
        r = stats.ttest_ind(acc[t, c1], acc[t, c2])
        hit = half_up(r.statistic, z.lstrip('-−')) == '%.*f' % (len(z.split('.')[1]), float(z.lstrip('-−'))) and half_up(r.pvalue, '0' + p) == '0' + p
        rows.append(dict(task=t, first=c1, second=c2, t=r.statistic, p=r.pvalue, printed_z=z, printed_p=p, match=hit))
        check('2d', 'test %s, %s against %s' % (t, c1, c2), '%.3f, p %.3f' % (r.statistic, r.pvalue), '%s, p %s' % (z, p), hit)
    pd.DataFrame(rows).round(5).to_csv(os.path.join(out, 'printed_tests.csv'), index=False)

    # Printed values of the text
    k = m.set_index(['task', 'condition'])
    for name, key, col, pr in [('Beer Team (Conf), mean', ('beer', C), 'mean', conf_human[0]), ('Beer Team (Conf), sd', ('beer', C), 'std', conf_human[1]),
                               ('Beer Human, mean', ('beer', H), 'mean', conf_human[2]), ('Beer Human, sd', ('beer', H), 'std', conf_human[3]),
                               ('Beer Explain-Top-1, mean', ('beer', S), 'mean', conf_top1[2]), ('Beer Explain-Top-1, sd', ('beer', S), 'std', conf_top1[3])]:
        check('2c', name, '%.4f' % k.loc[key, col], pr, half_up(k.loc[key, col], pr) == pr)
    dk = fig[fig.panel == 'A'].set_index(['task', 'condition']).drawn
    for t, pr in zip(('amzbook', 'lsat'), gains):
        g = 100 * (k.loc[(t, C), 'mean'] / k.loc[(t, H), 'mean'] - 1)
        check('2c', 'gain of Team (Conf) over Human, %s, percent' % t, '%.2f (from the drawn points %.2f)' % (g, 100 * (dk[t, C] / dk[t, H] - 1)), pr, half_up(g, pr) == pr)

    # Figure 4B
    b = d.groupby(['task', 'condition', 'ai_right']).correct.mean().reset_index()
    b['colour'] = np.where(b.ai_right, 'green', 'red')
    b = fig[fig.panel == 'B'].merge(b, on=['task', 'condition', 'colour'], validate='1:1')
    b['gap'] = b.correct - b.drawn
    b[['task', 'condition', 'ai_right', 'correct', 'drawn', 'gap']].round(5).to_csv(os.path.join(out, 'figure4b.csv'), index=False)
    check('2e', 'Figure 4B, points within %.3f, largest gap %.4f' % (TOL, b.gap.abs().max()), '%d of 34' % (b.gap.abs() <= TOL).sum(), '34', bool((b.gap.abs() <= TOL).all()))
    ai = d.drop_duplicates(['task', 'questionId']).groupby('task').ai_right.mean()
    for t, pr in (('beer', '0.84'), ('amzbook', '0.84'), ('lsat', '0.65')):
        check('AI alone', t + ', accuracy of the AI on the items (pages 5 and 6)', '%.2f' % ai[t], pr, '%.2f' % ai[t] == pr)

    # Variants
    f, dropped = own_filter(raw)
    _, vok, vn, _ = rule(means(f), fig)
    check('variant', 'our own filter on the unfiltered file (%d assignments dropped of %d; authors dropped %d)' % (dropped, raw.unit.nunique(), raw.unit.nunique() - d.unit.nunique()), '%d of 17 points' % vn, '17', vok)
    means(f).round(5).to_csv(os.path.join(out, 'variant_own_filter.csv'), index=False)
    _, vok, vn, _ = rule(means(d, 'assignmentId'), fig)
    check('variant', 'one participant per id', '%d of 17 points' % vn, '17', vok)

    # Tests that must fail rule 2a
    sw = d.copy(); sw['condition'] = sw.condition.replace({C: S, S: C})
    aip = d.copy(); aip['correct'] = aip.ai_right.astype(float)
    pool = m.copy(); pool['mean'] = pool.groupby('task')['mean'].transform('mean')
    for name, x in [('T1 no filter', means(raw)), ('T2 Team (Conf) and Explain-Top-1 swapped', means(sw)), ('T3 choice of the AI in place of the person', means(aip)), ('T4 no difference between conditions', pool)]:
        _, tok, tn, _ = rule(x, fig)
        check('must fail', name, '%d of 17 points' % tn, 'below 17', not tok)

    lines.append('scale limits read from the axes: ' + '; '.join('%s %s %.2f to %.2f' % ('AB'[i // 3], TASKS[i % 3], lo, hi) for i, lo, hi in scales))
    with open(os.path.join(out, 'checks.txt'), 'w') as h:
        h.write('kind\tcheck\tours\tpaper\tresult\n' + '\n'.join(lines) + '\n')
    print(open(os.path.join(out, 'checks.txt')).read())


main()
