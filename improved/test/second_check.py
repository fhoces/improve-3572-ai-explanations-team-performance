"""Second check, written by a different agent AFTER the result, with its own reading of the figure and its own means.
No result of the main run depends on it.   python3 -I test/second_check.py <inputs folder>

The marks of a Vega drawing sit half a pixel to the left of its axis line. The line that marks the AI's own accuracy (0.84, 0.84 and 0.65, all
printed in the text) gives the shift without any use of the participants' data."""
import io, os, re, sys, zipfile
import fitz, numpy as np, pandas as pd
from scipy import stats

inp = sys.argv[1]
T = ['beer', 'amzbook', 'lsat']
C = ['Human', 'Conf.', 'Conf.+Single', 'Conf.+Double', 'Conf.+Adaptive', 'Conf.+Adaptive (Expert)']
LIMITS = {'A': {'beer': (.74, 1.), 'amzbook': (.74, 1.), 'lsat': (.5, .76)}, 'B': {'beer': (.4, 1.), 'amzbook': (.4, 1.), 'lsat': (.3, .9)}}
bad = []


def say(name, ok, text):
    print(('ok    ' if ok else 'MISS  ') + name + ': ' + text)
    if not ok: bad.append(name)


z = zipfile.ZipFile(os.path.join(inp, 'repo.zip'))
def load(n):
    d = pd.read_csv(io.BytesIO(z.read([x for x in z.namelist() if x.endswith('/' + n)][0])), dtype=str, keep_default_na=False)
    if 'choice' in d:
        d['ok'] = (d.choice == d.y).astype(float); d['ai'] = d.pred == d.y; d['sec'] = pd.to_numeric(d.time)
        d['who'] = d.assignmentId + '/' + d.groupby(['assignmentId', 'questionId']).cumcount().astype(str)
    return d
f, p, s = load('decision-result-filter.csv'), load('decision-result-prefilter.csv'), load('survey-result-filter.csv')
pdf = fitz.open(os.path.join(inp, 'paper.pdf')); page = pdf[7]
near = lambda c, rgb: c is not None and max(abs(a - b) for a, b in zip(c, rgb)) < .003
dr = page.get_drawings()
frames = [x['rect'] for x in dr if near(x['color'], (.867,) * 3) and x['items'][0][0] == 're']
frames = {(k, t): r for k, side in (('A', [r for r in frames if r.x0 < 300]), ('B', [r for r in frames if r.x0 > 300])) for t, r in zip(T, sorted(side, key=lambda r: r.y0))}


def marks(k, t, rgb):
    r = frames[k, t]; lo, hi = LIMITS[k][t]
    inside = lambda q: r.x0 - 2 < q.x0 < r.x1 + 2 and r.y0 - 1 < (q.y0 + q.y1) / 2 < r.y1 + 1
    val = lambda x: lo + ((x - r.x0) / r.width + .5 / 200) * (hi - lo)
    line = {round(val(x['rect'].x0), 5) for x in dr if near(x['color'], (.502,) * 3) and x['rect'].width < .01 and x['rect'].height > 40 and inside(x['rect'])}
    dots = sorted([x['rect'] for x in dr if near(x['fill'], rgb) and x['type'] == 'f' and x['rect'].width < 8 and inside(x['rect'])], key=lambda q: q.y0)
    bars = sorted([x['rect'] for x in dr if near(x['color'], rgb) and x['type'] == 's' and x['rect'].height < .01 and x['rect'].width > 1 and inside(x['rect'])], key=lambda q: q.y0)
    return line, [val((q.x0 + q.x1) / 2) for q in dots], [(val(q.x0), val(q.x1)) for q in bars]


def compare(d, who):
    """Gaps to Figure 4A (every person counts the same) and to Figure 4B (split by whether the AI is right)."""
    a, b, ci = {}, {}, {}
    acc = d.groupby(['task', 'condition', who]).ok.mean()
    for t in T:
        cs = C if t != 'lsat' else C[:5]
        _, dots, bars = marks('A', t, (.192, .510, .741))
        for c, x, (l, h) in zip(cs, dots, bars):
            m, e = acc[t, c].mean(), 1.96 * acc[t, c].std() / len(acc[t, c]) ** .5
            a[t, c] = m - x; ci[t, c] = max(abs(m - e - l), abs(m + e - h))
        for right, rgb in ((True, (.173, .627, .173)), (False, (.839, .153, .157))):
            for c, x in zip(cs, marks('B', t, rgb)[1]):
                q = d[(d.task == t) & (d.condition == c) & (d.ai == right)]
                b[t, c, right] = q.groupby(who).ok.mean().mean() - x
    return pd.Series(a), pd.Series(b), pd.Series(ci)


for t, v in zip(T, (.84, .84, .65)):
    line = marks('A', t, (0, 0, 0))[0]
    say('axis, ' + t, len(line) == 1 and abs(min(line) - v) < 5e-5, 'the drawn accuracy of the AI reads %s, printed %.2f' % (sorted(line), v))

a, b, ci = compare(f, 'who')
say('Figure 4A, main run', (a.abs() < 1e-4).sum() == 16, '%d of 17 points within 0.0001, largest gap %.5f at %s' % ((a.abs() < 1e-4).sum(), a.abs().max(), a.abs().idxmax()))
say('Figure 4B, main run', (b.abs() < 1e-4).sum() == 32, '%d of 34 points within 0.0001, the others: %s' % ((b.abs() < 1e-4).sum(), {k: round(v, 4) for k, v in b[b.abs() >= 1e-4].items()}))
print('      intervals of Figure 4A, largest gap %.4f' % ci.max())
a1, _, _ = compare(f, 'assignmentId')
print('      one participant per id: %d of 17 within 0.0001; the others: %s' % ((a1.abs() < 1e-4).sum(), {k: round(v, 5) for k, v in a1[a1.abs() >= 1e-4].items()}))
by = f.groupby(['task', 'condition', 'assignmentId']).ok.mean().loc['beer'].groupby('condition').agg(['mean', 'std', 'size'])
print(by.round(4).to_string())

# People whom the printed rule keeps and the filtered file lacks
g = p.groupby('assignmentId').agg(task=('task', 'first'), condition=('condition', 'first'), median=('sec', 'median'), labels=('choice', 'nunique'), accuracy=('ok', 'mean'))
g = g[~g.index.isin(f.assignmentId)]
g = g[(g['median'] >= np.where(g.task == 'lsat', 3, 2)) & (g.labels > 1)]
print('kept by the printed rule, absent from the filtered file:\n' + g.reset_index(drop=True).round(4).to_string())
back = pd.concat([f, p[p.assignmentId.isin(g.index[g.task == 'lsat'])]])
a2, b2, _ = compare(back, 'who')
say('Figure 4 with the LSAT participant', max(a2.abs().max(), b2.abs().max()) < 1e-4, '%d of 17 and %d of 34 points within 0.0001, largest gap %.5f' % ((a2.abs() < 1e-4).sum(), (b2.abs() < 1e-4).sum(), max(a2.abs().max(), b2.abs().max())))

# Numbers of people printed on page 7
t7 = ' '.join(pdf[6].get_text().split())
m = re.search(r'recruited (\d+) \(Beer\) and (\d+) \(Amzbook\)', t7); l = re.search(r'(\d+) crowd workers participated', t7)
printed = dict(beer=int(m[1]), amzbook=int(m[2]), lsat=int(l[1]))
units, ids = f.groupby('task').who.nunique(), f.groupby('task').assignmentId.nunique()
for t in T:
    print('      %s: printed %d; sets of answers in the filtered file %d; ids %d; with the LSAT participant %d' % (t, printed[t], units[t], ids[t], back[back.task == t].who.nunique()))
say('people printed on page 7', all(back[back.task == t].who.nunique() == printed[t] for t in T), 'equal to the sets of answers, with the LSAT participant')
size = f.groupby(['task', 'condition']).who.nunique(); print('      sizes of the groups: ' + '; '.join('%s %d to %d' % (t, size[t].min(), size[t].max()) for t in T))

# The four ids with two sets
two = f[f.who.str.endswith('/1')].assignmentId.unique()
for i in two:
    q = f[f.assignmentId == i].sort_values(['who', 'questionId']); u, v = [w for _, w in q.groupby('who')]
    n = s[(s.assignmentId == i) & (s.question == 'expl_is_useful')].shape[0]
    print('      id with two sets, %s: accuracy %.2f and %.2f, same answer on %d of 50, equal times %d, survey sent in %d times' % (q.condition.iloc[0], u.ok.mean(), v.ok.mean(), (u.choice.values == v.choice.values).sum(), (u.time.values == v.time.values).sum(), n))

# The finding
for name, d in (('main', f), ('with the LSAT participant', back), ('one participant per id', f.assign(who=f.assignmentId))):
    acc = d.groupby(['task', 'condition', 'who']).ok.mean(); up, down = [], []
    for t in T:
        for c in (C[2:] if t != 'lsat' else C[2:5]):
            x, y = acc[t, c], acc[t, 'Conf.']
            q = min(stats.ttest_ind(x, y).pvalue, stats.ttest_ind(x, y, equal_var=False).pvalue, stats.mannwhitneyu(x, y).pvalue)
            (up if x.mean() > y.mean() else down).append(q)
    say('finding, ' + name, min(up) > .05, '%d of 11 conditions above confidence alone, smallest p of three tests, uncorrected, %.3f; below: %.3f' % (len(up), min(up), min(down)))
sys.exit('MISSED: ' + '; '.join(bad) if bad else 0)
