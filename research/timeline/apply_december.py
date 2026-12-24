"""Rebuild the 2026-12-24 score point from the frozen Nov 28 grades and a reviewed delta."""
from copy import deepcopy
from datetime import date
from itertools import chain, combinations
from pathlib import Path
from urllib.parse import unquote, urlsplit
from collections import defaultdict
import argparse, hashlib, json, re
from build_timeline import normalize_history, raw_scores

ROOT = Path(__file__).resolve().parent
RADAR = ROOT.parent / 'all-characters'
INPUT = ROOT / 'updates/2026-12-24.json'
FIELDS = {'growth':'growth_index_raw','emotion':'emotion_index_raw',
          'growth_relative':'growth_index','emotion_relative':'emotion_index',
          'combined':'raw_pair_mean','combined_before_rescale':'combined_index_raw',
          'combined_relative':'combined_index','growth_relative_rank':'growth_rank',
          'emotion_relative_rank':'emotion_rank','combined_relative_rank':'combined_rank'}
EPS = 1e-10

def read(path):
    return json.loads(path.read_text(encoding='utf-8'))

def verify_sources(delta, corpus):
    for path, digest in delta['inventory'].items():
        if corpus:
            assert hashlib.sha256((corpus/path).read_bytes()).hexdigest() == digest, path
    for key, ref in delta['refs'].items():
        url = urlsplit(ref['url'])
        prefix = '/ci-ke/ProjectSekai-story/blob/' + delta['revision'] + '/'
        assert url.netloc == 'github.com' and url.path.startswith(prefix)
        path = unquote(url.path[len(prefix):])
        assert delta['inventory'][path] == ref['sha256']
        assert date.fromisoformat(delta['base_date']) < date.fromisoformat(ref['date']) <= date.fromisoformat(delta['date'])
        lo, hi = map(int, re.fullmatch('L([0-9]+)-L([0-9]+)',url.fragment).groups())
        assert 0 < lo <= hi
        if corpus:
            assert hi <= len((corpus/path).read_text().splitlines()), key

def tie_reviews(six, old, update):
    for a,b in combinations(six,2):
        pair = [a['pair_id'],b['pair_id']]
        for m in ('growth','emotion','combined_relative'):
            x,y = [r['checkpoints'][-1] for r in (a,b)]
            if abs(x[m]-y[m]) > EPS:
                continue
            match = next((t for t in old if t['metric']==m and set(t['pairs'])==set(pair)),None)
            if match:
                assert abs(match['value']-x[m])<EPS
                t=deepcopy(match)
                extra=[p for p in pair if p in update['decisions']]
                if extra:
                    notes=[update['decisions'][p] for p in extra]
                    for p,n in zip(extra,notes):
                        lists=n['refs'][:5] if m=='growth' else n['refs'][5:]
                        t['refs_by_pair'][p]=list(dict.fromkeys(t['refs_by_pair'][p]+list(chain.from_iterable(lists))))
                    t['rationale']='12 月复核仍并列。'+' '.join(n['review'] for n in notes)+' 11 月对读记录如下。'+t['rationale']
                else:
                    t['rationale']='沿用 11 月 28 日的对读结果。'+t['rationale']
            else:
                assert pair==['OC13_Miku','OC13_Len'] and m=='emotion'
                t={'pairs':pair,'metric':m,'value':x[m],
                   'rationale':'司曾向未来说出追不上旭的苦恼，为她主持远足，在杂技练习中跟着移动落地垫。对连，他亲口接受了演技对手的定位，又在大树为连和铃布置会场、留言并主持庆祝。未来的信任和投入各高 0.25，连的关系定位高 0.5。两人四项合计均为 13.25，保留情感并列。',
                   'refs_by_pair':{p:list(chain.from_iterable(c['refs_by_dimension'][5:])) for p,c in zip(pair,[x,y])}}
            yield t

def generate(corpus=None):
    u=read(INPUT)
    verify_sources(u,corpus)
    d=read(ROOT/'timeline-data.json')
    a=read(RADAR/'dashboard-data.json')
    assert d['as_of'] in (u['base_date'],u['date']) and d['checkpoints'][6]['through']==u['base_date']
    assert d.get('baseline_revision', d['source_revision'])==u['base_revision']
    assert len(d['checkpoints']) in [7,8]
    d['baseline_revision']=u['base_revision']
    d['source_revision']=u['revision']
    d['as_of']=u['date']
    d['checkpoints']=d['checkpoints'][:7]+[{'label':'12月24日','through':u['date']}]
    d['checkpoints'][6]['label']='11月28日'
    d['music'][-1]['label']='11月28日'
    d['refs']={k:v for k,v in d['refs'].items() if not k.startswith('D')}
    d['refs'].update(u['refs'])
    rows={r['pair_id']:r for r in d['records']}
    ar={r['pair_id']:r for r in a['records']}
    assert set(rows)==set(ar) and len(rows)==120 and set(u['decisions'])<=set(rows)
    groups=defaultdict(list)
    for key,r in rows.items():
        groups[r['oc']].append(r)
        old=r['checkpoints'][6]
        c=deepcopy(old)
        r['checkpoints']=r['checkpoints'][:7]+[c]
        change=u['decisions'].get(key)
        c['status']='沿用上期'
        c['review_notes']=[deepcopy(old['review_notes'][-1])]
        if change:
            g=c['grades']
            for i,x in change['changes'].items():
                idx=int(i)
                assert change['refs'][idx] and x!=g[idx] and x*4==int(x*4) and 0<=x<=4
                g[idx]=x
            for j,refs in enumerate(change['refs']):
                c['refs_by_dimension'][j]=list(dict.fromkeys(refs+c['refs_by_dimension'][j]))
            ids=list(dict.fromkeys(chain.from_iterable(change['refs'])))
            c['eligible_refs']=list(dict.fromkeys(ids+c['eligible_refs']))
            c['review_notes'].append({'through':u['date'],'text':change['review'],'refs':ids})
            c['status']='分档更新' if change['changes'] else '补充证据'
        c['growth'],c['emotion']=raw_scores(c['grades'])
        assert len(c['grades'])==len(c['refs_by_dimension'])==9
        assert all(not g or ids for g,ids in zip(c['grades'],c['refs_by_dimension']))
        assert set(c['eligible_refs'])==set(chain.from_iterable(c['refs_by_dimension']))
        assert all(d['refs'][x]['date']<=u['date'] for x in c['eligible_refs'])
    normalize_history(d['records'],7)
    reviews=[]
    for six in groups.values():
        reviews.extend(tie_reviews(six,d['ties'][6],u))
        high=max(r['checkpoints'][7]['combined_before_rescale'] for r in six)
        for m in ('growth_relative','emotion_relative','combined_relative'):
            assert abs(max(r['checkpoints'][7][m] for r in six)-100)<EPS
        for r in six:
            key=r['pair_id']
            full=ar[key]['full']
            prev,c=r['checkpoints'][-2:]
            if c['status']=='沿用上期' and (abs(c['combined_relative']-prev['combined_relative'])>EPS or c['combined_relative_rank']!=prev['combined_relative_rank']):
                c['status']='组内联动'
            ref={radar:c[timeline] for timeline,radar in FIELDS.items()}
            ref.update(growth_vector=c['grades'][:5],emotion_vector=c['grades'][5:],combined_denominator=high)
            full.update(refined=ref,status=c['status'],refs_by_dimension=c['refs_by_dimension'])
            full['rationale']=c['review_notes'][-1]['text'] if key in u['decisions'] else '沿用 11 月 28 日判读。'+prev['review_notes'][-1]['text']
            full['previous']={k:prev[k] for k in ('growth','emotion','combined_relative','combined_relative_rank','grades')}
            full['new_refs']=c['review_notes'][-1]['refs'] if key in u['decisions'] else []
            full['changed_dimensions']=[i for i,(x,y) in enumerate(zip(c['grades'],prev['grades'])) if x!=y]
    d['ties']=d['ties'][:7]+[reviews]
    e=a['exhaustive']
    e.update(as_of=u['date'],source_commit=u['revision'],baseline_commit=u['base_revision'],ties=reviews)
    e['refs']={k:v for k,v in e['refs'].items() if not k.startswith('D')}
    e['refs'].update(u['refs'])
    stats={'base_date':u['base_date'],'new_files':57,'modified_files':35,
           'reviewed_pairs':len(u['decisions']),'scored_pairs':sum(bool(k['changes']) for k in u['decisions'].values()),
           'new_ranges':len(u['refs'])}
    d['increment']=e['increment']=stats
    assert {x for r in ar.values() for x in r['full']['new_refs']}==set(u['refs'])
    assert all(k in e['refs'] for t in reviews for k in chain.from_iterable(t['refs_by_pair'].values()))
    for out,name,data,template,token in [
        (RADAR,'dashboard',a,ROOT/'updates/radar.template.html','__RADAR_DATA__'),
        (ROOT,'index',d,ROOT/'index.template.html','__TIMELINE_DATA__')]:
        text=json.dumps(data,ensure_ascii=False,separators=(',',':'))
        page=template.read_text()
        assert page.count(token)==1
        (out/('dashboard-data.json' if name=='dashboard' else 'timeline-data.json')).write_text(text+'\n')
        (out/(name+'.html')).write_text(page.replace(token,text.replace('<','\\u003c')))
    print(stats, 'ties',len(reviews),'rows',sum(len(r['checkpoints']) for r in rows.values()))

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--corpus',type=Path,help='Optional directory containing story_jp at the fixed revision')
    generate(parser.parse_args().corpus)
