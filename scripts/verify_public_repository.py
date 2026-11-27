"""Read-only unauthenticated verification of the published repository."""
import hashlib
import json
from pathlib import Path
import subprocess
import urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo

ROOT=Path(__file__).resolve().parents[1]
API='https://api.github.com/repos/BashayerAlshamsi/ecommerce-intelligence'


def get(path=''):
    request=urllib.request.Request(API+path,headers={'User-Agent':'CDS4003-public-deployment-check','Accept':'application/vnd.github+json'})
    with urllib.request.urlopen(request,timeout=30) as response:
        return json.load(response)


def run():
    report={'checked_at':datetime.now(ZoneInfo('Asia/Dubai')).isoformat(),'repository_url':'https://github.com/BashayerAlshamsi/ecommerce-intelligence','method':'Unauthenticated read-only GitHub API; no credentials used','errors':[]}
    try:
        repo=get();branch=repo['default_branch'];tree=get('/git/trees/'+branch+'?recursive=1');nodes={x['path']:x for x in tree['tree']}
        head=get('/commits/'+branch)['sha']
        forbidden=[p for p in nodes if ((p.startswith(('data/raw/','data/processed/')) and p!='data/raw/.gitkeep') or p in ['.env','.streamlit/secrets.toml'] or p.startswith('.venv/') or p.endswith('.log'))]
        files=[x for x in tree['tree'] if x['type']=='blob']
        matches={}
        for path in ['models/best_model.joblib','models/model_metadata.json','data/sample_data.csv','scripts/generate_dirty_ecommerce.py']:
            content=(ROOT/path).read_bytes();blob=hashlib.sha1(b'blob '+str(len(content)).encode()+b'\0'+content).hexdigest()
            matches[path]=path in nodes and nodes[path]['sha']==blob
        report.update({'status':'PASS' if not repo['private'] and not forbidden and all(matches.values()) else 'REVIEW_REQUIRED','public':not repo['private'],'default_branch':branch,'head_sha':head,'file_count':len(files),'largest_file_bytes':max(x.get('size',0) for x in files),'excluded_paths_found':forbidden,'published_artifacts_match_local':matches,'has_generator_dictionary_issue_list':all(p in nodes for p in ['scripts/generate_dirty_ecommerce.py','docs/data_dictionary.csv','docs/intentional_quality_issues.md'])})
        try:
            runs=get('/actions/runs?per_page=5')['workflow_runs']
            report['actions_runs']=[{k:r.get(k) for k in ['name','status','conclusion','html_url','head_sha']} for r in runs]
        except Exception as error: report['actions_check_error']=type(error).__name__+': '+str(error)
        try:
            commits=get('/commits?per_page=100')
            report['visible_commit_count_up_to_100']=len(commits)
            report['unique_github_author_logins']=sorted({c['author']['login'] for c in commits if c.get('author')})
            report['commit_emails_all_github_noreply']=all(c['commit'][key]['email'].endswith('@users.noreply.github.com') for c in commits for key in ['author','committer'])
        except Exception as error: report['history_check_error']=type(error).__name__+': '+str(error)
    except Exception as error:
        report['status']='UNVERIFIED';report['errors'].append(type(error).__name__+': '+str(error))
    output=ROOT/'outputs/online_review/repository.json';output.parent.mkdir(parents=True,exist_ok=True);output.write_text(json.dumps(report,indent=2))
    print(json.dumps(report,indent=2))
    return report

if __name__=='__main__': run()
