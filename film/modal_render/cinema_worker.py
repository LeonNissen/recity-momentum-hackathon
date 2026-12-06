"""Bounded hardware WebGL capture of the unchanged twin at 2x resolution."""
import functools
import base64
import hashlib
import http.server
import json
import shutil
import struct
import subprocess
import sys
import tarfile
import threading
import time
from pathlib import Path

from playwright.sync_api import sync_playwright


def main(job):
    began = time.monotonic()
    root = Path('/tmp') / f'hq-site-{job["run_id"]}-{job["batch"]}'
    root.mkdir()
    with tarfile.open(job['archive']) as archive:
        archive.extractall(root, filter='data')
    output = Path(job['output'])
    output.mkdir(parents=True, exist_ok=True)
    frames = Path('/tmp') / f'hq-frames-{job["run_id"]}-{job["batch"]}'
    frames.mkdir()
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(root))
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 8000), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    errors, failures, hashes, proof = [], [], [], []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=[
            '--no-sandbox', '--enable-gpu', '--ignore-gpu-blocklist', '--disable-dev-shm-usage',
            '--use-angle=vulkan', '--enable-features=Vulkan', '--disable-vulkan-surface'])
        page = browser.new_page(viewport={'width': 1920, 'height': 1080}, device_scale_factor=2)
        cdp = page.context.new_cdp_session(page)
        page.set_default_timeout(300000)
        page.on('pageerror', lambda e: (errors.append(str(e)), print('PAGE ERROR', e, flush=True)))
        page.on('response', lambda r: failures.append([r.url, r.status]) if r.status >= 400 else None)
        page.on('console', lambda m: print('CONSOLE', m.type, m.text[:1000], flush=True) if m.type in ('error', 'warning') else None)
        # Keep browser loading/streaming on real time; only animation callbacks use movie time.
        page.add_init_script('''{
          const native=requestAnimationFrame.bind(window); window.__recordNow=0;
          window.requestAnimationFrame=callback=>native(()=>callback(window.__recordNow));
        }''')
        print('NAVIGATE', time.monotonic()-began, flush=True)
        page.goto('http://127.0.0.1:8000/future.html?path=seattle-pitch-2min&presentation=1&autoplay=0&recordDetail=all&look=cinema', wait_until='domcontentloaded')
        gpu = page.evaluate('''() => {
          const g=document.createElement('canvas').getContext('webgl2');
          return g?.getParameter(g.getExtension('WEBGL_debug_renderer_info').UNMASKED_RENDERER_WEBGL);
        }''')
        print('GPU', gpu, flush=True)
        assert 'NVIDIA' in gpu and not any(s in gpu.lower() for s in ('swiftshader', 'llvmpipe')), gpu
        for attempt in range(30):
            try:
                page.wait_for_function('window.twinFlythrough && window.seattleStream?.coarseComplete && window.seattleStream?.nearComplete', timeout=10000)
                break
            except Exception:
                status = page.evaluate('({stream:window.seattleStream,ready:document.documentElement.className,body:document.body.innerText.slice(-900)})')
                print('LOADING', time.monotonic()-began, json.dumps(status), flush=True)
                assert not errors, errors
        else:
            raise RuntimeError('Full city failed to settle within 300 seconds')
        stream = page.evaluate('window.seattleStream')
        assert stream['recordingDetail'] and stream['detailLoaded'] == stream['coarseTotal'], stream
        print('ALL DETAIL READY', time.monotonic()-began, stream, flush=True)
        def seek(t):
            page.evaluate('t=>{window.__recordNow=t*1000;return window.twinFlythrough.scrub(Math.min(t,112))}', t)
            page.wait_for_function('!window.twinFlythrough.snapshot().pending')
        seek(job['start']/30)
        # The recorder-only viewer branch advances trains by exact absolute movie time.
        selected = {0,180,360,480,870,1140,1290,1590,1800,2130,2430,2700,2850,2940,3030,3120,3210,3330,3599}
        timing = []
        for frame in range(job['start'], job['end']):
            tick = time.monotonic()
            seek(frame/30)
            sought = time.monotonic()
            page.evaluate('ms=>{window.__recordNow=ms}', frame*1000/30)
            page.evaluate('()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(done)))')
            drawn = time.monotonic()
            target = frames / f'{frame-job["start"]:05d}.png'
            if job.get('fast_capture'):
                data = cdp.send('Page.captureScreenshot',{'format':'png','fromSurface':True,
                                'captureBeyondViewport':False,'optimizeForSpeed':True,
                                'clip':{'x':0,'y':0,'width':1920,'height':1080,'scale':2}})
                target.write_bytes(base64.b64decode(data['data']))
            else:
                page.screenshot(path=str(target), timeout=60000)
            captured = time.monotonic()
            timing.append({'frame':frame,'seek':sought-tick,'raf':drawn-sought,'screenshot':captured-drawn})
            pixels = target.read_bytes()
            assert pixels[:8] == b'\x89PNG\r\n\x1a\n' and struct.unpack('>II', pixels[16:24]) == (3840,2160)
            hashes.append(hashlib.sha256(pixels).hexdigest())
            if frame in selected or frame in (job['start'],job['end']-1) or job.get('proof_only'):
                name = f'proof-{frame:05d}.png'
                shutil.copyfile(target, output/name)
                proof.append({'frame': frame, 'file': name, 'state': page.evaluate('window.twinFlythrough.snapshot()')})
            if job.get('proof_only') and frame == 150:
                for enabled, label in [(False, 'no-shadows'), ('original-bias', 'original-bias'), (True, 'soft-shadows')]:
                    diagnostic = page.evaluate('on=>window.twinCinemaDiagnostic(on)', enabled)
                    name = f'diagnostic-opening-{label}.png'
                    data = cdp.send('Page.captureScreenshot', {'format':'png','fromSurface':True,'captureBeyondViewport':False,
                        'optimizeForSpeed':True,'clip':{'x':0,'y':0,'width':1920,'height':1080,'scale':2}})
                    (output/name).write_bytes(base64.b64decode(data['data']))
                    proof.append({'frame':frame, 'file':name, 'shadow':diagnostic})
            if frame-job['start'] < 3 or (frame-job['start']+1) % 30 == 0:
                print('FRAME', frame, 'batch', job['batch'], 'elapsed', time.monotonic()-began, flush=True)
        browser.close()
    assert not errors and not failures, (errors, failures)
    if not job.get('proof_only'):
        subprocess.run(['ffmpeg','-v','error','-n','-framerate','30','-i',str(frames/'%05d.png'),
                        '-vf','scale=1920:1080:flags=lanczos','-an','-c:v','libx264','-threads','8',
                        '-preset','fast','-crf','16','-pix_fmt','yuv420p',str(output/'part.mp4')], check=True,timeout=180)
    receipt = {'start':job['start'],'end':job['end'],'frames':len(hashes),'frame_hashes':hashes,
               'gpu_renderer':gpu,'hardware':subprocess.check_output(['nvidia-smi','--query-gpu=name','--format=csv,noheader'],text=True).strip(),
               'seconds':time.monotonic()-began,'errors':errors,'failures':failures,'proof':proof,
               'stream':stream,'source_width':3840,'source_height':2160,'fps':30}
    receipt['timing'] = timing
    (output/'receipt.json').write_text(json.dumps(receipt,indent=2))


if __name__ == '__main__':
    main(json.loads(Path(sys.argv[1]).read_text()))
