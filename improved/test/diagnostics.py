"""Diagnostics made AFTER the first run, to explain the misses. No result of the main run depends on them.
python3 -I test/diagnostics.py <out folder> <inputs folder>"""
import io, sys, zipfile, os
import numpy as np, pandas as pd
o, inp = sys.argv[1:3]
a = pd.read_csv(os.path.join(o, 'figure4a.csv')); b = pd.read_csv(os.path.join(o, 'figure4b.csv'))
print('D1 Figure 4A: gap ours minus drawn; half a pixel of the axis is', .26 / 400)
a['glo'], a['ghi'] = a.lo - a.drawn_lo, a.hi - a.drawn_hi
print(a[['task', 'condition', 'size', 'gap', 'glo', 'ghi']].round(4).to_string())
print('D2 Figure 4B: gaps; half a pixel is', .6 / 400)
print(b[['task', 'condition', 'ai_right', 'gap']].round(4).to_string())
with zipfile.ZipFile(os.path.join(inp, 'repo.zip')) as z:
    rd = lambda n: pd.read_csv(io.BytesIO(z.read([x for x in z.namelist() if x.endswith(n)][0])), index_col=0, dtype={'choice': str, 'y': str, 'pred': str, 'pred2': str})
    f, p = rd('decision-result-filter.csv'), rd('decision-result-prefilter.csv')
g = p.groupby('assignmentId').agg(task=('task', 'first'), condition=('condition', 'first'), rows=('time', 'size'), med=('time', 'median'), n=('choice', 'nunique'))
g['kept'] = g.index.isin(f.assignmentId)
g['rule'] = (g.med < np.where(g.task == 'lsat', 3, 2)) | ((g.task != 'lsat') & (g.n == 1))
print('D3 dropped by the authors and not by the stated rule'); print(g[~g.kept & ~g.rule].reset_index(drop=True).round(2).to_string())
print('kept by the authors although the rule drops them:', int((g.kept & g.rule).sum()))
f['ok'] = f.choice == f.y
l = f[(f.task == 'lsat') & (f.condition == 'Conf.+Single')]
r = l[l.pred == l.y].ok.mean(), l[l.pred != l.y].ok.mean()
print('D4 LSAT Explain-Top-1, workers', l.assignmentId.nunique(), 'accuracy AI right, wrong', np.round(r, 4))
w = l.groupby('assignmentId').ok.mean(); d = a.drawn[14] + .26 / 400
tr = [(w.drop(i).mean()) for i in w.index]
print('mean without one worker, range', round(min(tr), 4), round(max(tr), 4), 'drawn (shifted by half a pixel)', d)
from scipy import stats
p['ok'] = p.choice == p.y
x = g.index[~g.kept & ~g.rule & (g.task == 'lsat')]
q = pd.concat([f, p[p.assignmentId.isin(x)]]); q = q[q.task == 'lsat']
acc = {c: v.groupby('assignmentId').ok.mean().to_numpy() for c, v in q.groupby('condition')}
s = q[q.condition == 'Conf.+Single']
print('D5 LSAT Explain-Top-1 with that participant kept: n', len(acc['Conf.+Single']), 'mean %.5f' % acc['Conf.+Single'].mean(),
      'gap to the drawn point %.5f' % (acc['Conf.+Single'].mean() - a.drawn[14]),
      'gaps of Figure 4B, AI wrong and right: %.5f %.5f' % (s[s.pred != s.y].ok.mean() - b.drawn[26], s[s.pred == s.y].ok.mean() - b.drawn[31]))
for c1, c2 in (('Conf.+Single', 'Conf.+Double'), ('Conf.+Single', 'Conf.')):
    r = stats.ttest_ind(acc[c1], acc[c2]); print('   test', c1, c2, 't %.3f p %.3f' % (r.statistic, r.pvalue))
