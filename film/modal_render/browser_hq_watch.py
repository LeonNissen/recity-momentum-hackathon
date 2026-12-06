"""Stop only this job's app if visible workspace billing reaches the reserve."""
import argparse
import json
import subprocess
import time
from pathlib import Path


def watch(folder, minutes):
    deadline=time.monotonic()+minutes*60
    while time.monotonic()<deadline:
        summary=json.loads(subprocess.check_output(['modal','billing','summary','--json'],text=True))
        print(json.dumps(summary),flush=True)
        request=folder/'request.json'
        own=json.loads(request.read_text())['app_id'] if request.exists() else None
        if float(summary['metered_cost'])>=235 or float(summary['billed_cost'])>0:
            if own:
                subprocess.run(['modal','app','stop',own,'--yes'],check=True)
            raise RuntimeError('Stopped own app at workspace credit reserve / nonzero billed cost')
        if own and (folder/'receipt.json').exists():
            apps=json.loads(subprocess.check_output(['modal','app','list','--json'],text=True))
            if any(a['app_id']==own and a['state']=='stopped' and str(a['tasks'])=='0' for a in apps):
                return
        time.sleep(20)
    request=folder/'request.json'
    if request.exists():
        subprocess.run(['modal','app','stop',json.loads(request.read_text())['app_id'],'--yes'],check=True)
    raise RuntimeError('Job wall-clock deadline reached; own app stopped')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--job-dir',required=True,type=Path)
    parser.add_argument('--minutes',type=int,default=40)
    args=parser.parse_args()
    if not 1<=args.minutes<=120:
        raise ValueError('Watcher must end within 1–120 minutes')
    watch(args.job_dir,args.minutes)
