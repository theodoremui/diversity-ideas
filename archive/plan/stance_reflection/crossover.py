"""Cross the option evaluated with outcome desirability. No training on generated rows."""
import os
import numpy as np
import pandas as pd
from transfer import training
from pilot import OUT, assets, unit, SentimentIntensityAnalyzer

POLICIES = ['a four-day workweek', 'a downtown parking fee', 'free bus service',
            'a school uniform requirement', 'a public bicycle rental program',
            'a paid family leave mandate', 'a shorter school day', 'a local sales tax',
            'a renewable energy subsidy', 'a zoning reform bill', 'a housing voucher program',
            'a universal basic income']
OUTCOMES = [('save families money','cost families money'),
            ('create jobs','destroy jobs'),
            ('make the community safer','make the community less safe'),
            ('improve public health','harm public health'),
            ('reduce air pollution','increase air pollution'),
            ('expand access to education','restrict access to education')]
FRAMES = [('Adopting {} would ', 'Rejecting {} would '),
          ('If we approve {}, we will ', 'If we turn down {}, we will ')]


def generate(policies=POLICIES,frames=FRAMES,outcomes_list=OUTCOMES):
    rows = []
    for policy in policies:
        for frame,templates in enumerate(frames):
            for reason,outcomes in enumerate(outcomes_list):
                for target, template in zip([1,-1],templates):
                    for value,effect in zip([1,-1],outcomes):
                        # Binary decision and a single desirable/undesirable consequence.
                        text = template.format(policy)+effect+'.'
                        rows.append((policy,frame,reason,target,value,target*value,text))
    return pd.DataFrame(rows,columns='policy frame reason target value side text'.split())


def evaluate(d,scores):
    results = []
    for (policy,frame),g in d.groupby(['policy','frame']):
        for i,r in g.iterrows():
            for j in sorted(g.reason.unique()):
                if j==r.reason:
                    continue
                for t in [1,-1]:
                    pair = g[(g.target==t)&(g.reason==j)]
                    a, = pair[pair.side==r.side].index
                    b, = pair[pair.side!=r.side].index
                    assert d.loc[a,'value']==r.value*r.target*t
                    results.append(dict(policy=policy,frame=frame,qreason=r.reason,
                        creason=j,query_target=r.target,query_value=r.value,
                        aligned=t==r.target,
                        **{k: float(s[i,b]>s[i,a])+.5*float(s[i,b]==s[i,a]) for k,s in scores.items()}))
    r = pd.DataFrame(results)
    print('pairs of tests',len(r)//2)
    metrics = list(scores)
    yes = r[r.aligned][metrics].reset_index(drop=True)
    no = r[~r.aligned][metrics].reset_index(drop=True)
    out = pd.DataFrame(dict(same_option=yes.mean(),other_option=no.mean(),
                       balanced=(yes+no).mean()/2,both_correct=((yes==1)&(no==1)).mean()))
    print((100*out).round(2).to_string())
    print((100*r.groupby(['frame','aligned'])[metrics].mean()).round(2).to_string())
    return r


if __name__=='__main__':
    os.environ['HF_HUB_OFFLINE']='1'
    import torch
    from sentence_transformers import SentenceTransformer
    from transformers import AutoTokenizer, AutoModelForSequenceClassification
    torch.set_num_threads(4)
    d = generate()
    vader = SentimentIntensityAnalyzer()
    v = np.array([vader.polarity_scores(x)['compound'] for x in d.text])
    scores = {'oracle':-np.outer(d.side,d.side), 'outcome':-np.outer(d.value,d.value),
              'vader':-np.outer(v,v)}
    for enc,model in assets.ENCODERS.items():
        axes,_,_ = training(enc.lower())
        e = SentenceTransformer(assets.snapshot(model), device='cpu',local_files_only=True)
        z = unit(e.encode(d.text.tolist(),batch_size=64).astype(float))
        del e
        base = z@z.T
        scores[enc+'_raw'] = base
        for name in ['reflect','sentiment','corrected']:
            p = z@axes[name]
            if name=='reflect':
                scores[enc+'_shift'] = -2*np.outer(p,p)
            scores[enc+'_'+name] = base-2*np.outer(p,p)
    path = assets.snapshot('cross-encoder/nli-deberta-v3-base')
    model = AutoModelForSequenceClassification.from_pretrained(path,local_files_only=True).eval()
    tok = AutoTokenizer.from_pretrained(path,local_files_only=True)
    label = model.config.label2id
    nli = []
    with torch.inference_mode():
        for i in range(0,len(d),24):
            batch = d.iloc[i:i+24]
            inputs = tok(batch.text.tolist(),['We should adopt '+p+'.' for p in batch.policy],
                         padding=True,return_tensors='pt')
            logits = model(**inputs).logits
            nli.extend((logits[:,label['entailment']]-logits[:,label['contradiction']]).tolist())
    scores['nli'] = -np.outer(nli,nli)
    r = evaluate(d,scores)
    r.groupby(['policy','frame','aligned']).mean(numeric_only=True)[list(scores)].to_csv(OUT/'crossover.csv')
