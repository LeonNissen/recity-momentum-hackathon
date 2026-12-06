"""Writes the step lists for the five clips. Setup steps wait on real page state, not fixed times."""
import json
import pathlib

REC = pathlib.Path(__file__).resolve().parent.parent / "rec"

# Page timers run 10x slow while recording, so each 50 ms poll is about 0.5 s of real time.
WAIT_JS = """(async () => {
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const until = async (ok, what) => { for (let i = 0; i < 900; i++) { if (ok()) return; await sleep(50); } throw new Error('timed out waiting for ' + what); };
  %s
})()"""

TABS = "await until(() => document.querySelectorAll('#tabs button').length > 1, 'city tabs');"
SF = TABS + """
  [...document.querySelectorAll('#tabs button')].find((b) => b.textContent.includes('San Francisco')).click();
  await until(() => window.explorer && window.explorer.map && window.explorer.map.loaded(), 'map');
  await until(() => document.querySelector('#busy').hidden, 'data');
  await until(() => window.explorer.map.areTilesLoaded(), 'tiles');
  await sleep(300);"""
IDLE = "await until(() => document.querySelector('#busy').hidden && window.explorer.map.areTilesLoaded(), 'redraw'); await sleep(200);"


def js(body):
    return {"eval": WAIT_JS % body}


def ease(opts):
    return {"eval": f"window.explorer.map.easeTo({opts})"}


steps = {
    "demo1": [js(SF + " const r = document.querySelector('#show-raster'); if (r.checked) r.click();"), js(IDLE),
              {"focus": "#stage"}, {"start": True}, {"wait": 0.4},
              ease("{bearing: window.explorer.map.getBearing() + 70, pitch: 62, zoom: window.explorer.map.getZoom() + 0.4, duration: 6500}"),
              {"wait": 6.8}],
    "demo2": [js(SF), {"focus": "#stage"}, {"move": [900, 450]}, {"start": True}, {"wait": 0.3},
              {"click": "#layers button.layer-name[data-layer=quake_pga]"}, {"wait": 1.2},
              ease("{bearing: window.explorer.map.getBearing() + 35, pitch: 50, zoom: window.explorer.map.getZoom() - 0.8, duration: 4500}"),
              {"wait": 4.8}],
    "demo3": [js(SF), {"focus": "#stage"}, {"start": True}, {"wait": 0.3},
              {"click": "#layers button.layer-name[data-layer=liquefaction]"}, {"wait": 1.8},
              {"click": "button.mode[data-mode=zone]"}, {"wait": 1.2},
              ease("{bearing: window.explorer.map.getBearing() - 30, duration: 3500}"), {"wait": 3.6}],
    "demo4": [js(SF), {"click": "#layers button.layer-name[data-layer=landslide]"}, js(IDLE),
              {"focus": "#stage"}, {"start": True}, {"wait": 0.3},
              {"click": "#building-color"}, {"wait": 0.5},
              {"eval": "(() => { const s = document.querySelector('#building-color'); s.value = 'layer'; s.dispatchEvent(new Event('change', {bubbles: true})); s.blur(); })()"},
              {"wait": 1.5},
              ease("{bearing: window.explorer.map.getBearing() + 40, pitch: 60, duration: 4000}"), {"wait": 4.2}],
    "demo5": [js(TABS), {"focus": "#compare"}, {"start": True}, {"wait": 0.5}, {"move": "text=Hamburg"}, {"wait": 0.6},
              {"scroll": 420}, {"wait": 1.2}, {"move": [1200, 520]}, {"wait": 1.0}, {"scroll": 300}, {"wait": 1.5}],
}

for name, s in steps.items():
    (REC / f"{name}.steps.json").write_text(json.dumps(s, indent=1))
    print("wrote", name)
