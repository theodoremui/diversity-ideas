"""Draws plan/claude/images/*.svg. Figure 1 reads plan/claude/results/q_names_by_arm.txt, so it cannot drift from the check."""
import re
I='#191919';G='#666666';B='#257de0';L='#e4e4e4';F='font-family="Helvetica,Arial,sans-serif"'
t=lambda x,y,s,z=13,c=I,a='start',w='400':f'<text x="{x:.1f}" y="{y:.1f}" font-size="{z}" fill="{c}" text-anchor="{a}" font-weight="{w}">{s}</text>'
R={}
for l in open('plan/claude/results/q_names_by_arm.txt'):
    n,rest=l.split(': ',1); g=lambda k:tuple(float(x) for x in re.search(re.escape(k)+r' ([+-][\d.]+) \[([+-][\d.]+),([+-][\d.]+)\]',rest).groups()); R[n]=(g('C-A'),g('all local names C/A-1'))
rows=[('Held-out columns (150)',None),('Qwen3 4B','held-out 4b'),('Qwen3 8B','held-out 8b'),('Gemma 3 4B','held-out gemma'),('All three models','ALL MODELS held-out'),('Cornell, untouched (50)',None),('Qwen3 4B','cornell (untouched) 4b'),('Gemma 3 4B','cornell (untouched) gemma'),('Both models','ALL MODELS cornell (untouched)')]
W,H=860,430; s=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" {F} role="img" aria-label="With five retrieved passages, drafts keep fewer of the writer\'s own local names while total local names rise or hold">','<rect width="100%" height="100%" fill="#ffffff"/>',t(24,32,'With five retrieved passages, drafts keep fewer of the writer\'s own names',17,w='700'),t(24,53,'Change from drafting with the notes alone. Dots are estimates; lines are 95% intervals.',13,G)]
P=[(210,300,-.30,.05,'Writer\'s own names kept (points)',lambda v:f'{v*100:+.0f}',[-.3,-.2,-.1,0]),(560,270,-.1,.6,'All listed local names (percent)',lambda v:f'{v*100:+.0f}%',[0,.2,.4,.6])]
y0=100; X=[(lambda v,a=x,w=w,lo=lo,hi=hi:a+(v-lo)/(hi-lo)*w) for x,w,lo,hi,*_ in P]
for (x,w,lo,hi,h,f,tk),q in zip(P,X):
    s.append(t(x,82,h,13,w='700'))
    for v in tk: s+= [f'<line x1="{q(v):.1f}" y1="{y0-6}" x2="{q(v):.1f}" y2="{y0+296}" stroke="{G if v==0 else L}" stroke-width="1"/>',t(q(v),y0+314,f(v) if v else '0',12,G,'middle')]
y=y0+12
for n,k in rows:
    if k is None: s.append(t(24,y+4,n,13,w='700')); y+=30; continue
    s.append(t(38,y+4,n,13)); big=k.startswith('ALL')
    for j,q in enumerate(X):
        e,l,h=R[k][j]; s+=[f'<line x1="{q(l):.1f}" y1="{y}" x2="{q(h):.1f}" y2="{y}" stroke="{B}" stroke-width="2"/>',f'<circle cx="{q(e):.1f}" cy="{y}" r="{6 if big else 4.5}" fill="{B}" stroke="#fff" stroke-width="2"/>']
        if big: s.append(t(q(e),y-11,P[j][5](e),12,I,'middle','700'))
    y+=34 if not big else 40
open('plan/claude/images/own-names-lost.svg','w').write('\n'.join(s+['</svg>']))
W,H=860,470; bx=lambda x,y,w,h,a,b=(),st=G,f='#ffffff':[f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="{f}" stroke="{st}"/>',t(x+w/2,y+22,a,13,a='middle',w='700')]+[t(x+w/2,y+40+17*i,q,12,G,'middle') for i,q in enumerate(b)]
def arrow(x1,y1,x2,y2): return f'<path d="M{x1} {y1}V{(y1+y2)/2}H{x2}V{y2-2}" fill="none" stroke="{G}" marker-end="url(#a)"/>'
s=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" {F} role="img" aria-label="Three drafting arms on new columns and the decision each outcome leads to">',f'<defs><marker id="a" markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto"><path d="M0 0L6 3L0 6" fill="none" stroke="{G}"/></marker></defs>','<rect width="100%" height="100%" fill="#ffffff"/>',t(24,32,'An unrelated-text arm shows what pushes the writer\'s names out',17,w='700'),t(24,53,'300 new columns, three models, new drafts in every arm. Only the added text changes.',13,G)]
for i,(a,b,new) in enumerate([('A. Notes only',('no added text',),0),('C. Notes + 5 related passages',('found by headline search,','as in the saved drafts'),0),('D. Notes + 5 unrelated passages',('other subjects, matched to C on','length and number of local names'),1)]): s+=bx(24+275*i,76,262,82,a,b,B if new else G,'#eef5fd' if new else '#ffffff')
s+=bx(230,206,400,62,'Share of the writer\'s own local names kept',('first C minus A, then C minus D',)); s+=[arrow(155+275*i,158,430,206) for i in range(3)]
for i,(a,b) in enumerate([('C below A, and C below D',('Related passages compete with','the notes. Main claim holds.')),('C below A, D also below A',('and C close to D: a longer prompt','does it. Report a length effect.')),('C not below A',('The saved result did not repeat.','Drop the claim.'))]): s+=bx(24+275*i,322,262,84,a,b); s.append(arrow(430,268,155+275*i,322))
s+=[t(24,436,'"Below" means the 95% interval is wholly under zero. "Close" means the interval for C minus D lies within 4 points',13,G),t(24,454,'of zero. Any other pattern is reported as undecided.',13,G)]; open('plan/claude/images/deciding-experiment.svg','w').write('\n'.join(s+['</svg>']))
