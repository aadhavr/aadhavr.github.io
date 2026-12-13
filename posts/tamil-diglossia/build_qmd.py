#!/usr/bin/env python3
"""Usage: python3 build_qmd.py YOUR_DOC.docx   (Google Doc > File > Download > .docx)
Builds index.qmd from your text: unbolds sentence fragments, drops text the figures
already show, puts the figures between paragraphs, and swaps in the APA reference list."""
import sys, re, json, subprocess
src = sys.argv[1]
if src.endswith('.docx'):
    md = subprocess.run(['pandoc', src, '-t', 'gfm', '--wrap=none'], capture_output=True, text=True, check=True).stdout
else:
    md = open(src, encoding='utf-8').read()
H = json.load(open('heights.json'))
REFS = open('references.md', encoding='utf-8').read().strip()

md = md.replace('&#91;', '[').replace('\\]', ']').replace('\\[', '[').replace(' ', ' ')
lines = md.split('\n')
title = 'Home Tamil, School Tamil: Diglossia in the International Tamil Academy Curriculum'
if lines and lines[0].startswith('# '):
    title = lines[0][2:].strip().strip('*'); lines = lines[1:]
lines = [l for l in lines if not re.match(r'^\s*Dec \d+, 2026', l)]
lines = ['## ' + l.strip() if l.strip() in ('What diglossia means', 'What you can do on Monday', 'Example') else l for l in lines]
body = '\n'.join(lines)

# drop the empty header row Google Docs adds to tables
body = re.sub(r'(?m)^\|\s*\|\s*\|\s*\|\s*\n\|[-: |]+\|\n(\|.*\|)\n', lambda m: m.group(1) + '\n|:-:|:-:|:-:|\n', body)
# unbold long sentence fragments (keep short labels and terms)
body = re.sub(r'\*\*([^*\n]{36,}?)\*\*', r'\1', body)
body = re.sub(r'\*\*([^*\n]*[^*\n:])\*\*(?= )', lambda m: m.group(0) if len(m.group(1)) < 36 else m.group(1), body)
# text fixes
fixes = [
 (r'Two Stanford researchers created a dataset called\s+IruMozhi', 'Prasanna and Arora (2024) created a dataset called IruMozhi'),
 (r'\s*\(Prasanna & Arora\)\.?', ''),
 (r'\(MLA; ACS table B16001\)', '(Lusin et al., 2023; U.S. Census Bureau, n.d.)'),
 (r'Gass, et al\.', 'Gass et al.'),
 (r'\(2020, Ch\. 13\)', '(2020, Chapter 13)'),
 (r'Chapter 14 of Gass et al\. \(2020\)', 'Chapter 14 of Gass et al. (2020)'),
 (r'Schiffman also describes', 'Schiffman (n.d.) also describes'),
 (r'\s*Intervals come from a bootstrap that resamples pages \(B = 2000\)\.', ''),
]
for a, b in fixes:
    body = re.sub(a, b, body)
# drop text that a figure already shows
body = re.sub(r'(?m)^\|\s*Level\s*\|.*\n(?:\|.*\n?)+', '', body)
body = re.sub(r'(?ms)^From the ITA books, I have three hypotheses.*?\n\n', '', body)
body = re.sub(r'(?m)^\d+\.\s+.*→.*\n', '', body)
body = re.sub(r'(?m)^Answers:.*\n', '', body)
body = re.sub(r'(?m)^## (Two kinds of Tamil|Who this is for, and why research matters here)[ \t]*\n+', '', body)
body = re.sub(r'(?ms)^## What you can do on Monday[ \t]*\n.*?(?=^To see the gap)', '## Example\n\n', body)
# references
body = re.split(r'(?m)^## References', body)[0].rstrip() + '\n\n## References\n\n' + REFS + '\n'

def frame(n):
    return (f'\n<iframe src="figs/{n}.html" width="100%" height="{H[n]}" '
            f'style="border:0" loading="lazy" title="{n}"></iframe>\n')
PLACE = [
 ('What diglossia means', 'Every pair above', ['verb_pairs']),
 ('What the analysis', 'Prasanna and Arora', ['SPLIT']),
 ('What the analysis', 'Given how few', ['colleges']),
 ('What the ITA books show', 'I analyzed 18 PDFs', ['pages_share']),
 ('What the ITA books show', 'The most common spoken words', ['common_words']),
 ('What the ITA books show', 'In IruMozhi, the present-tense', ['ending_differs']),
 ('What the ITA books show', 'ZZZ_END', ['hypotheses']),
 ('Example', 'To see the gap', ['noticing']),
]
secs = re.split(r'(?m)^(?=## )', body)
out = []
for s in secs:
    head = s.split('\n', 1)[0]
    paras = s.rstrip('\n').split('\n\n')
    for sec, start, figs in PLACE:
        if not head.startswith('## ' + sec): continue
        idx = next((i for i, p in enumerate(paras) if p.strip().lstrip('*').startswith(start)), None)
        if figs == ['SPLIT']:
            if idx is None: idx = 1
            p = paras[idx]; k = p.find('About half of the characters')
            if k > 0:
                paras[idx] = p[:k].rstrip() + '\n' + frame('pairs') + '\n' + p[k:] + '\n' + frame('spread')
            else:
                paras[idx] = p + '\n' + frame('pairs') + '\n' + frame('spread')
            continue
        add = ''.join(frame(f) for f in figs)
        if idx is None: paras.append(add.strip())
        else: paras[idx] = paras[idx] + '\n' + add
    out.append('\n\n'.join(paras) + '\n\n')
fm = f'''---
title: "{title}"
author: "Aadhav Rajesh"
date: "2026-12-13"
categories: [language, Tamil, heritage learners, SLA]
---

'''
FIT = '''
```{=html}
<style>iframe{display:block;border:0;margin:0 0 1.25rem 0}</style>
<script>
function fitFrame(f){try{var d=f.contentDocument;var v=[].slice.call(d.querySelectorAll('figure')).filter(function(e){return getComputedStyle(e).display!=='none'})[0];if(v)f.style.height=(Math.ceil(v.getBoundingClientRect().bottom+f.contentWindow.scrollY)+8)+'px';}catch(e){}}
function fitAll(){document.querySelectorAll('iframe').forEach(fitFrame)}
document.querySelectorAll('iframe').forEach(function(f){f.addEventListener('load',function(){fitFrame(f);setTimeout(function(){fitFrame(f)},300)})});
addEventListener('resize',fitAll);addEventListener('load',fitAll);
</script>
```
'''
final = fm + ''.join(out).rstrip() + '\n' + FIT
final = re.sub(r'\n{3,}', '\n\n', final)
open('index.qmd', 'w', encoding='utf-8').write(final)
print('wrote index.qmd')
