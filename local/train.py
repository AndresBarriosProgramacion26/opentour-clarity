"""Train one language and task per invocation with separate authors/prompts per split."""
import json, sys, hashlib
from pathlib import Path
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import balanced_accuracy_score, confusion_matrix
from server import DATA, model_name


def train(rows,lang,para=False):
    filename=model_name(lang,para)
    seen=set()
    groups={}
    parts={'train':[], 'test':[]}
    for row in rows:
        if row['lang']!=lang:
            raise ValueError('Mixed languages')
        split=row['split']
        key=hashlib.sha256(' '.join(row['text'].lower().split()).encode()).digest()
        if key in seen or groups.setdefault(row['group'],split)!=split:
            raise ValueError('Duplicate text or shared group across splits')
        seen.add(key)
        if len(row['text'].strip())<400 or row['label'] not in (0,1):
            raise ValueError('Invalid length or class')
        parts[split].append(row)
    for part in parts.values():
        if min(sum(row['label']==k for row in part) for k in [0,1])<20:
            raise ValueError('Need 20 examples per class in each split')
    vector=TfidfVectorizer(analyzer='char',ngram_range=(3,5),min_df=2,max_features=25000)
    x=vector.fit_transform(row['text'] for row in parts['train'])
    model=LogisticRegression(class_weight='balanced',max_iter=500).fit(x,[r['label'] for r in parts['train']])
    test=parts['test']
    predicted=model.predict(vector.transform(r['text'] for r in test))
    actual=[r['label'] for r in test]
    score=balanced_accuracy_score(actual,predicted)
    print('Balanced accuracy',score,'confusion matrix',confusion_matrix(actual,predicted))
    if score<=0.5:
        raise ValueError('Held-out score at or below chance. No model written.')
    DATA.mkdir(mode=0o700,exist_ok=True)
    target=DATA/filename
    obj=dict(vocab={k:int(v) for k,v in vector.vocabulary_.items()},idf=vector.idf_.tolist(),
             coef=model.coef_[0].tolist(),bias=float(model.intercept_[0]),validation=float(score))
    target.write_text(json.dumps(obj),encoding='utf8')


if __name__=='__main__':
    train(json.loads(Path(sys.argv[2]).read_text(encoding='utf8')),sys.argv[1],'--paraphrase' in sys.argv)
