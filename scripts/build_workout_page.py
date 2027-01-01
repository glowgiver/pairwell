import json, os

BASE = os.path.dirname(__file__)
DATA_PATH = os.path.join(BASE, "..", "data", "training.json")
LIB_PATH = os.path.join(BASE, "..", "data", "exercises.json")
OUT_PATH = os.path.join(BASE, "..", "hub", "workout", "index.html")

data = json.load(open(DATA_PATH, encoding="utf-8"))


def strip_private(node):
    """Drop every key starting with "_" before the data is inlined.

    Same rule build_style_page.py already applies: a leading underscore keeps a
    key in the repo and out of the page. training.json carries _source,
    _supersedes, _measured and _gaps, plus the reasoning behind each session —
    notes worth keeping beside the data and worth nothing inside a page that
    never displays them, where they only add weight to every load.

    Checked before adding, because the filter is not safe to copy blindly:
    build_hub_page.py reads `prof._phase`, so the same strip there would blank
    a field the Today screen depends on. This builder reads no underscored key.
    """
    if isinstance(node, dict):
        return {k: strip_private(v) for k, v in node.items() if not k.startswith("_")}
    if isinstance(node, list):
        return [strip_private(v) for v in node]
    return node


data_json = json.dumps(strip_private(data), ensure_ascii=False)

# Demo links live in the exercise library. Sessions still carry their own
# exercise objects, so match on name (and on the aliases the library records
# for movements that were filed under two names).
lib = json.load(open(LIB_PATH, encoding="utf-8"))
videos = {}
for entry in lib["exercises"].values():
    v = entry.get("video")
    if not v:
        continue
    for name in [entry["name"]] + entry.get("aliases", []):
        videos[name] = v["url"]

session_names = {
    e["name"]
    for loc in data["sessions"].values()
    for person in loc.values()
    for s in person.values()
    for e in s["exercises"]
}
unmatched = sorted(session_names - set(videos))
if unmatched:
    print("WARNING: no demo video for:", ", ".join(unmatched))

videos_json = json.dumps(videos, ensure_ascii=False)

def _digest(rel):
    """Content hash for a shared asset, so a stale HTTP cache entry cannot
    outlive a change. The service worker revalidates eventually; this closes
    the window before it does."""
    import hashlib
    p = os.path.join(BASE, "..", "hub", rel)
    return hashlib.sha1(open(p, "rb").read()).hexdigest()[:8]

ASSET_V = {"css": _digest("app.css"), "js": _digest("app.js")}

html = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>Workout · Pairwell</title>
<meta name="theme-color" content="#0B1220">
<link rel="stylesheet" href="../app.css?v=__CSSV__">
<style>
  /* Palette lives in ../app.css — only the accent choice is page-local. */
  :root{ --accent:var(--train); }

  body{
    background:var(--bg);
    color:var(--text);
    font-family:var(--f-ui);
    -webkit-font-smoothing:antialiased;
    min-height:100dvh;
    padding:
      calc(env(safe-area-inset-top) + 22px)
      calc(env(safe-area-inset-right) + 16px)
      calc(var(--bar) + 26px)
      calc(env(safe-area-inset-left) + 16px);
    max-width:640px;
    margin:0 auto;
  }

  h1{font-size:27px;font-weight:700;letter-spacing:-.02em;margin:0 0 4px;color:var(--train)}
  .sub{font-family:var(--f-read);font-size:15px;color:var(--muted);margin:0 0 20px;line-height:1.55}

  /* location pills */
  .pills{display:flex;gap:8px;margin-bottom:16px}
  .pills[hidden]{display:none}
  .pill{
    flex:1;min-height:var(--tap);padding:9px 6px;border-radius:12px;
    border:1px solid var(--line);background:var(--surface);
    text-align:center;cursor:pointer;font-family:inherit;
    color:var(--muted);transition:background .15s;
  }
  .pill b{display:block;font-size:15px;font-weight:700;color:var(--text)}
  .pill span{display:block;font-family:var(--f-data);font-size:13px;color:var(--muted2);margin-top:2px}
  .pill[aria-pressed="true"]{background:var(--train);border-color:var(--train)}
  .pill[aria-pressed="true"] b, .pill[aria-pressed="true"] span{color:var(--bg)}
  /* Weight only. This used to say color:inherit, which inherited --muted from
     the button and put grey on the filled accent at 1.14:1 — the sub-label was
     invisible on whichever location was selected. Vary the weight, never the
     ink, on a filled accent. */
  .pill[aria-pressed="true"] span{font-weight:400}
  .pill:focus-visible{outline:2px solid var(--train);outline-offset:2px}

  .stage{
    border:1px solid var(--line);border-radius:14px;
    background:var(--surface);overflow:hidden;
  }

  .profile{padding:16px 18px;border-bottom:1px solid var(--line);position:relative}
  .profile::before{content:"";position:absolute;left:0;top:0;bottom:0;width:4px;background:var(--accent)}
  .pname{font-size:19px;font-weight:700;display:flex;align-items:center;gap:8px;flex-wrap:wrap}
  .pbadge{
    font-family:var(--f-data);font-size:13px;font-weight:600;
    padding:2px 8px;border-radius:20px;background:var(--accent);color:var(--bg);
  }
  .pgoal{font-size:13.5px;color:var(--muted);margin-top:3px;font-style:italic}
  .pmeta{display:flex;gap:16px;flex-wrap:wrap;margin-top:10px}
  .pmeta div{font-family:var(--f-data);font-size:13px;color:var(--muted2)}
  .pmeta strong{display:block;font-size:13px;color:var(--text);text-transform:none;letter-spacing:0;margin-top:2px;font-weight:700}

  .notice{padding:12px 18px;font-family:var(--f-read);font-size:15px;line-height:1.6;color:var(--muted);border-bottom:1px solid var(--line);background:var(--surface-2)}
  .notice strong{color:var(--text)}

  .week{padding:16px 18px;border-bottom:1px solid var(--line)}
  .wk-head{display:flex;justify-content:space-between;align-items:baseline;font-size:17px;margin-bottom:10px}
  .wk-head span{font-size:14px;color:var(--muted)}
  .wk-row{display:flex;align-items:center;gap:10px;margin-top:10px}
  .wk-pick{
    flex:1;min-width:0;min-height:56px;padding:8px 14px;text-align:left;cursor:pointer;
    font-family:inherit;color:var(--text);background:var(--surface-2);
    border:2px solid transparent;border-radius:14px;
  }
  .wk-pick b{display:block;font-size:16px;font-weight:600}
  .wk-pick span{display:block;font-size:14px;color:var(--muted);margin-top:2px}
  .wk-pick[aria-pressed="true"]{border-color:var(--accent)}
  .wk-row.done .wk-pick b{color:var(--muted)}
  .wk-tick{
    flex:none;width:var(--tap);height:var(--tap);border-radius:50%;padding:0;cursor:pointer;
    border:2px solid var(--muted2);background:none;color:var(--bg);
    display:grid;place-items:center;
  }
  .wk-tick svg{width:20px;height:20px;fill:none;stroke:currentColor;stroke-width:3;
    stroke-linecap:round;stroke-linejoin:round;opacity:0}
  .wk-tick[aria-pressed="true"]{background:var(--accent);border-color:var(--accent)}
  .wk-tick[aria-pressed="true"] svg{opacity:1}
  .wk-pick:focus-visible,.wk-tick:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
  .stations{list-style:none;margin:0;padding:4px 18px 14px}
  .stations li{display:flex;align-items:baseline;gap:12px;padding:11px 0;border-bottom:1px solid var(--line)}
  .stations li:last-child{border-bottom:0}
  .stations span{min-width:18px;font-size:14px;color:var(--muted);font-variant-numeric:tabular-nums}
  .stations b{font-size:16.5px;font-weight:600}
  .stations i{margin-left:auto;font-style:normal;font-size:14px;color:var(--muted)}
  .wk-more{margin-top:10px}
  .wk-more summary{min-height:var(--tap);display:flex;align-items:center;font-size:15px;color:var(--muted);cursor:pointer}
  .wk-more summary::after{content:"";width:8px;height:8px;margin-left:10px;border:solid currentColor;
    border-width:0 2px 2px 0;transform:translateY(-2px) rotate(45deg)}
  .wk-more[open] summary::after{transform:translateY(2px) rotate(-135deg)}
  .wk-more summary:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
  .wk-hint{margin:14px 0 0;font-size:15px;line-height:1.5;color:var(--muted)}
  .sess-tabs{display:flex;border-bottom:1px solid var(--line)}
  .sess-tab{
    flex:1;min-height:var(--tap);padding:9px 6px;text-align:center;cursor:pointer;
    font-size:14px;font-weight:700;color:var(--muted);
    background:none;border:0;border-bottom:2px solid transparent;
    font-family:inherit;
  }
  .sess-tab span{display:block;font-family:var(--f-data);font-size:13px;font-weight:400;color:var(--muted2);margin-top:2px}
  .sess-tab[aria-selected="true"]{color:var(--text);border-bottom-color:var(--accent)}
  .sess-tab.together[aria-selected="true"]{border-bottom-color:var(--eunice)}
  /* A day trained with the other person is underlined in *their* colour, so it
     reads the same from both sides. --partner is set inline per tab. */
  .sess-tab.duo[aria-selected="true"]{border-bottom-color:var(--partner)}
  .sess-tab:focus-visible{outline:2px solid var(--accent);outline-offset:-2px}
  /* Accent-as-ink on the page ground, not ink-on-accent — that is the pairing
     that survives both themes, because the themes invert together. */
  .sess-tab.is-today span{color:var(--accent);font-weight:600}

  .guidelink{
    display:block;width:100%;min-height:var(--tap);
    padding:14px 18px;border:0;border-top:1px solid var(--line);
    background:var(--surface-2);color:var(--muted);
    font-family:inherit;font-size:14.5px;text-align:left;cursor:pointer;
  }
  .guidelink:hover{color:var(--text)}
  .guidelink:focus-visible{outline:2px solid var(--accent);outline-offset:-2px}

  .startbtn{
    margin-top:12px;width:100%;min-height:var(--tap);
    border:1px solid var(--accent);border-radius:12px;background:var(--accent);
    color:var(--bg);font-family:inherit;font-size:16px;font-weight:700;cursor:pointer;
  }
  .startbtn:focus-visible{outline:2px solid var(--accent);outline-offset:2px}

  /* ---- in-session ---------------------------------------------------- */
  .run-head{
    display:flex;align-items:center;gap:12px;
    padding:14px 18px;border-bottom:1px solid var(--line);
  }
  .run-count{
    font-family:var(--f-data);font-size:22px;font-weight:700;color:var(--text);
    font-variant-numeric:tabular-nums;
  }
  .run-count span{font-size:14px;font-weight:400;color:var(--muted2)}
  .run-sess{font-size:14px;color:var(--muted);flex:1;min-width:0}
  .run-exit{
    min-height:var(--tap);padding:0 16px;border-radius:11px;
    border:1px solid var(--line);background:none;color:var(--muted);
    font-family:inherit;font-size:14px;font-weight:600;cursor:pointer;
  }

  .run-dots{display:flex;gap:5px;padding:12px 18px 4px}
  .run-dot{
    flex:1;height:20px;padding:0;border:0;background:none;cursor:pointer;
    position:relative;
  }
  .run-dot::after{
    content:"";position:absolute;left:0;right:0;top:8px;height:4px;border-radius:2px;
    background:var(--line);
  }
  .run-dot.done::after{background:var(--muted2)}
  .run-dot.on::after{background:var(--accent)}
  .run-dot:focus-visible{outline:2px solid var(--accent);outline-offset:-2px}

  /* ---- set tracker + rest timer -------------------------------------- */
  .run-do{padding:2px 18px 6px;display:flex;flex-direction:column;gap:12px}

  .run-track{
    background:var(--surface-2);border:1px solid var(--line);
    border-radius:14px;padding:12px 14px;
  }
  .track-head{
    display:flex;align-items:baseline;justify-content:space-between;
    margin-bottom:10px;
  }
  .track-lbl{
    font-family:var(--f-data);font-size:12px;
    color:var(--muted2);
  }
  .track-count{font-family:var(--f-data);font-size:14px;color:var(--muted)}
  .track-count b{color:var(--text);font-size:18px}
  .track-pills{display:flex;gap:8px;flex-wrap:wrap}
  .set-pill{
    flex:1;min-width:56px;min-height:var(--tap);
    display:flex;align-items:center;justify-content:center;gap:6px;
    border:1px solid var(--line);border-radius:12px;background:var(--surface);
    color:var(--muted);font-family:var(--f-data);font-size:16px;font-weight:700;
    cursor:pointer;transition:background .12s ease,color .12s ease;
  }
  .set-pill .set-n{font-variant-numeric:tabular-nums}
  .set-pill svg{
    width:16px;height:16px;stroke:currentColor;fill:none;
    stroke-width:3;stroke-linecap:round;stroke-linejoin:round;
    opacity:0;transform:scale(.6);transition:opacity .12s ease,transform .12s ease;
  }
  .set-pill.on{background:var(--accent);color:var(--bg);border-color:var(--accent)}
  .set-pill.on svg{opacity:1;transform:none}
  .set-pill:focus-visible{outline:2px solid var(--accent);outline-offset:2px}

  .run-rest{
    display:flex;align-items:center;gap:12px;width:100%;
    min-height:var(--tap);padding:10px 16px;
    border:1px solid var(--line);border-radius:13px;
    background:var(--surface);color:var(--muted);
    font-family:inherit;cursor:pointer;
  }
  .run-rest svg{
    width:22px;height:22px;flex:none;stroke:currentColor;fill:none;
    stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round;
  }
  .run-rest #restLbl{font-size:15px;font-weight:600}
  .run-rest b{
    font-family:var(--f-data);font-variant-numeric:tabular-nums;
    font-size:26px;font-weight:700;color:var(--text);margin-left:auto;
  }
  .run-rest.live{border-color:var(--accent);color:var(--text)}
  .run-rest.live b{color:var(--accent)}
  .run-rest.done{border-color:var(--accent);background:var(--accent);color:var(--bg)}
  .run-rest.done b{color:var(--bg)}
  .run-rest:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
  @media (prefers-reduced-motion:reduce){
    .set-pill,.set-pill svg{transition:none}
  }

  /* The single card fills the screen; its own borders would only box it in. */
  .run-body .ex{border-bottom:0;padding:16px 18px 20px}
  .run-body .ex-name{font-size:23px;line-height:1.2}
  .run-body .ex-cue{font-size:16px;line-height:1.55}

  .run-nav{display:flex;gap:10px;padding:0 18px 18px}
  .run-nav button{
    flex:1;min-height:56px;border-radius:13px;font-family:inherit;
    font-size:17px;font-weight:700;cursor:pointer;
  }
  .run-prev{border:1px solid var(--line);background:var(--surface);color:var(--muted)}
  .run-prev:disabled{opacity:.4;cursor:default}
  .run-next,.run-fin{border:1px solid var(--accent);background:var(--accent);color:var(--bg)}
  .run-nav button:focus-visible{outline:2px solid var(--accent);outline-offset:2px}

  .today-note{
    padding:11px 18px;font-size:13.5px;line-height:1.55;
    color:var(--muted);background:var(--surface-2);border-bottom:1px solid var(--line);
  }
  .today-note b{color:var(--text);font-weight:600}

  .alldone{padding:14px 18px;background:var(--accent);color:var(--bg);
    font-size:15px;font-weight:700;line-height:1.5}
  .run-body + .run-do + .alldone{margin:6px 18px 12px;border-radius:12px}

  .sess-head{padding:16px 18px 12px;border-bottom:1px solid var(--line)}
  .sess-title{font-size:22px;font-weight:700;letter-spacing:-.01em}
  .sess-focus{font-size:13.5px;color:var(--muted);font-style:italic;margin-top:3px}
  .sess-dur{display:block;font-family:var(--f-data);font-variant-numeric:tabular-nums;font-size:13px;font-weight:400;color:var(--muted2);margin-top:3px}

  .opt-banner{
    margin:14px 18px 0;padding:11px 14px;border-radius:10px;
    border:1px dashed var(--line);background:var(--surface-2);
    font-family:var(--f-read);font-size:15px;color:var(--muted);line-height:1.6;
  }
  .opt-banner strong{color:var(--text)}

  .tier-head{display:flex;align-items:center;gap:8px;padding:14px 18px 6px}
  .tier-dot{width:9px;height:9px;border-radius:50%}
  .tier-dot.primary{background:var(--accent)}
  .tier-dot.maint{background:var(--muted2)}
  .tier-name{font-size:15px;font-weight:700}
  .tier-desc{font-family:var(--f-data);font-size:13px;color:var(--muted2);margin-left:auto}

  .ex{border-bottom:1px solid var(--line);padding:12px 18px}
  .ex:last-child{border-bottom:none}
  .ex.maint{background:rgba(255,255,255,.015)}
  .ex-head{display:flex;align-items:flex-start;justify-content:space-between;gap:12px}
  .ex-name{font-size:17px;font-weight:700;letter-spacing:-.01em;margin-bottom:3px}
  .ex-ref{font-family:var(--f-data);font-size:13px;color:var(--muted2);margin-bottom:6px}

  /* Demo link. A plain link, not an embed: an iframe would load YouTube for
     every exercise on the page, including the ones nobody opens. */
  .demo{
    flex:none;display:inline-flex;align-items:center;gap:7px;
    min-height:var(--tap);padding:0 14px;border-radius:11px;
    border:1px solid var(--line);background:var(--surface-2);
    color:var(--accent);text-decoration:none;
    font-size:14px;font-weight:600;
  }
  .demo svg{width:15px;height:15px;fill:currentColor}
  .demo:active{background:var(--accent);color:var(--bg)}
  .demo:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
  .tag-row{display:flex;gap:5px;flex-wrap:wrap;align-items:center;margin-bottom:6px}
  .tag{font-family:var(--f-data);font-variant-numeric:tabular-nums;font-size:13px;padding:4px 10px;border-radius:6px;border:1px solid var(--line);color:var(--muted)}
  .tag.sr{background:var(--accent);color:var(--bg);border-color:var(--accent);
    font-weight:700;font-size:15px;padding:4px 11px;letter-spacing:.01em}
  .tag.load{background:var(--surface-2);color:var(--text);border-color:var(--line)}
  /* On a shared day every exercise is the same station unless it says here
     that it is not. Marking only the exceptions keeps five badges off the
     screen; the session banner states the rule. */
  .ex-solo{
    display:flex;align-items:flex-start;gap:8px;
    margin:9px 0 2px;padding:7px 11px;border-radius:9px;line-height:1.5;
    background:var(--surface-2);border:1px solid var(--line);
    font-family:var(--f-data);font-size:13px;color:var(--muted);
  }
  .ex-solo svg{width:15px;height:15px;flex:none;margin-top:2px;stroke:currentColor;fill:none;
    stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}
  .ex-solo b{color:var(--text);font-weight:700}

  .ex-cue{font-family:var(--f-read);font-size:15px;color:var(--muted);line-height:1.6}
  .ex-cue strong{color:var(--text)}

  /* On a shared station the other person's setting belongs on the card —
     whoever has their phone out sets both pins. */
  .ex-mate{
    display:flex;align-items:baseline;gap:8px;margin-top:8px;
    font-family:var(--f-data);font-size:13px;color:var(--muted);
  }
  .ex-mate .who{
    font-size:13px;
    color:var(--bg);background:var(--mate);padding:2px 8px;border-radius:6px;
    font-weight:600;flex:none;
  }
  .ex-mate b{color:var(--text);font-variant-numeric:tabular-nums}

  /* In list order the tier has no heading to sit under, so it rides along
     as the first tag on the card. */
  .tag.tier{display:inline-flex;align-items:center;gap:6px}
  .tag.tier::before{content:"";width:8px;height:8px;border-radius:50%;background:var(--accent)}
  .tag.tier.maint{color:var(--muted2)}
  .tag.tier.maint::before{background:var(--muted2)}

  .duo{display:flex;gap:0;margin-top:8px;border:1px solid var(--line);border-radius:8px;overflow:hidden}
  .duo-half{flex:1;padding:10px 12px;font-size:14px;line-height:1.45}
  .duo-half.p{background:rgba(90,141,238,.08);border-right:1px solid var(--line)}
  .duo-half.e{background:rgba(201,166,242,.08)}
  .duo-half .who{font-family:var(--f-data);font-size:12.5px;color:var(--muted2);display:block;margin-bottom:3px}
  .duo-half strong{color:var(--text)}

  /* guide */
  .guide{padding:4px 0}
  .ref-card{margin:14px 18px;border:1px solid var(--line);border-radius:12px;overflow:hidden;background:var(--bg)}
  .ref-head{padding:13px 15px;border-bottom:1px solid var(--line);background:var(--surface-2)}
  .ref-title{font-size:18px;font-weight:700}
  .ref-intro{font-family:var(--f-read);font-size:15px;color:var(--muted);line-height:1.55;margin-top:5px}
  .ref-intro strong{color:var(--text)}
  .ref-body{padding:4px 15px}
  .ref-item{display:grid;grid-template-columns:64px 1fr;gap:10px;padding:9px 0;border-bottom:1px solid var(--line)}
  .ref-item:last-child{border-bottom:none}
  .ref-item-k{font-family:var(--f-data);font-size:13px;font-weight:700;color:var(--accent)}
  .ref-item-v{font-family:var(--f-read);font-size:15px;color:var(--muted);line-height:1.55}
  .ref-item-v strong{color:var(--text)}
  .hr-zone{display:flex;gap:6px;margin:10px 0}
  .hrz{flex:1;text-align:center;padding:9px 6px;border-radius:8px;border:1px solid var(--line)}
  .hrz.z2{background:rgba(90,141,238,.1);border-color:var(--accent)}
  .hrz-n{font-family:var(--f-data);font-variant-numeric:tabular-nums;font-size:18px;font-weight:700}
  .hrz-l{font-family:var(--f-data);font-size:12.5px;color:var(--muted2);margin-top:2px}

  @media (prefers-reduced-motion:reduce){ * { transition:none !important } }
</style>
</head>
<body>

<div class="pw-bar">
  <a class="pw-back" href="../"><svg viewBox="0 0 24 24"><path d="m15 5-7 7 7 7"/></svg> Hub</a>
  <div id="switcher"></div>
</div>

<h1>Workout</h1>
<p class="sub">One machine at a time.</p>

<div class="pills" id="pills"></div>
<div class="stage" id="stage"></div>

<script src="../app.js?v=__JSV__"></script>
<script>
const T = __DATA__;
const VIDEOS = __VIDEOS__;

function esc(s){
  return String(s == null ? "" : s)
    .replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;")
    .replace(/"/g,"&quot;");
}

/* A phone locks constantly during a workout. Without this, reopening drops you
   back on gym/push while the browser restores the old scroll offset — so you
   land deep inside a session you are not doing, and it looks like it
   remembered. Keyed per person: they train different splits. */
function stashKey(){ return "hub.workout." + PW.get(); }

var DAYS = ["Mon","Tue","Wed","Thu","Fri","Sat","Sun"];
function todayKey(){ return DAYS[(new Date().getDay() + 6) % 7]; }

/* One stamp per calendar day. The stash exists to survive a phone locking
   mid-workout, not to survive until next week — a session held from Tuesday
   is the wrong answer on Friday. The location preference does carry over. */
function dayStamp(){
  var d = new Date();
  return d.getFullYear() + "-" + (d.getMonth()+1) + "-" + d.getDate();
}

function loadState(){
  try{
    var raw = localStorage.getItem(stashKey());
    if(raw){
      var v = JSON.parse(raw);
      if(v && LOC_LABEL[v.loc]){
        var fresh = v.d === dayStamp();
        return { loc: v.loc, sess: fresh ? (v.sess || null) : null,
                 locPinned: v.locPickedOn === dayStamp() };
      }
    }
  }catch(e){}
  return { loc: "gym", sess: null, locPinned: false };
}

function saveState(){
  try{
    localStorage.setItem(stashKey(), JSON.stringify({
      loc: state.loc, sess: state.sess, d: dayStamp(),
      locPickedOn: state.locPinned ? dayStamp() : null
    }));
  }catch(e){}
}

/* Which of this person's sessions belongs to today, by its own day label.
   Returns null on a day no session claims — a rest day, or a gap. */
function todaysKey(list){
  var w = PW.week(T.sessions, person());
  if(w.list.length){
    var want0 = w.next || w.list[0];
    return list.some(function(s){ return s.key === want0.key; }) ? want0.key : null;
  }
  var LONG = {Mon:"Monday",Tue:"Tuesday",Wed:"Wednesday",Thu:"Thursday",
              Fri:"Friday",Sat:"Saturday",Sun:"Sunday"};
  var want = LONG[todayKey()].toLowerCase();
  var hit = list.filter(function(s){
    return String(s.data.day || "").toLowerCase().indexOf(want) !== -1;
  })[0];
  return hit ? hit.key : null;
}

/* Sunday's shared session exists at home and travel but not at the gym, so a
   gym-preferring person opening this page on a Sunday would be told there is
   nothing today — while the Hub, which searches every location, correctly
   sends them to it. Follow the session to wherever it is defined, unless a
   location was already chosen by hand today. */
function locsFor(who){
  return Object.keys(T.sessions).filter(function(l){ return sessionsFor(l, who).length; });
}
function resolveTodayLocation(){
  /* A remembered place this person no longer trains at. */
  var mine = locsFor(person());
  if(state.loc !== "guide" && mine.length && mine.indexOf(state.loc) === -1){
    state.loc = mine[0]; state.sess = null; state.locPinned = false;
  }
  if(state.sess || state.locPinned) return;
  var who = person();
  if(todaysKey(sessionsFor(state.loc, who))) return;
  var locs = Object.keys(T.sessions);
  for(var i = 0; i < locs.length; i++){
    if(locs[i] === state.loc) continue;
    if(todaysKey(sessionsFor(locs[i], who))){ state.loc = locs[i]; return; }
  }
}

function person(){ return PW.get(); }

/* Second line is the kit, not the place. Home and travel both read Rayofi
   because they are the same single unit — the bands it replaced are gone. */
var LOC_LABEL = {
  gym: ["Gym","Machines"],
  home: ["Home","Rayofi"],
  travel: ["Travel","Rayofi"],
  guide: ["Guide","Week"]
};

var state = loadState();

/* ---- in-session mode ---------------------------------------------------
   One exercise fills the screen, so you never lose your place between sets
   when the phone locks. Two things are now tracked and stamped with the day:
   which sets you have ticked off (persisted, because that is the thing you
   forget), and the rest countdown a ticked set starts (in memory only — a
   countdown that survived a locked phone could only ever be wrong).
   Tomorrow starts at the top rather than halfway through yesterday. */
function runKey(){ return "hub.workout.run." + PW.get(); }
function loadRun(){
  try{
    var v = JSON.parse(localStorage.getItem(runKey()) || "null");
    if(v && v.d === dayStamp())
      return { on: !!v.on, i: v.i || 0, sess: v.sess || null, setsDone: v.setsDone || {} };
  }catch(e){}
  return { on:false, i:0, sess:null, setsDone:{} };
}
function saveRun(){
  try{
    localStorage.setItem(runKey(), JSON.stringify(
      { on:RUN.on, i:RUN.i, sess:RUN.sess, setsDone:RUN.setsDone, d:dayStamp() }));
  }catch(e){}
}
var RUN = loadRun();

/* Starting the same session again resumes its ticks; a different one is a
   clean slate. */
function startRun(sessKey){
  var keep = (RUN.sess === sessKey) ? RUN.setsDone : null;
  RUN = { on:true, i:0, sess:sessKey, setsDone: keep || {} };
  saveRun(); renderStage();
}
function exitRun(){ RUN.on = false; stopRest(); saveRun(); renderStage(); window.scrollTo(0,0); }
function goRun(i, n){
  RUN.i = Math.min(Math.max(i, 0), n - 1);
  stopRest();
  saveRun();
  renderStage();
}

/* Which sets of exercise i are ticked, as a fixed-length array of booleans. */
function setsArr(i, n){
  var a = (RUN.setsDone && RUN.setsDone[i]) || [];
  var out = [];
  for(var k = 0; k < n; k++) out.push(!!a[k]);
  return out;
}
function toggleSet(i, k, nSets, restSec){
  if(!RUN.setsDone) RUN.setsDone = {};
  var a = setsArr(i, nSets);
  var sess = currentSession(), was = sess && sessionComplete(sess);
  a[k] = !a[k];
  RUN.setsDone[i] = a;
  saveRun();
  /* Finishing the last set ticks the week; taking it back unticks it. */
  if(sess && sess.weekly && sessionComplete(sess) !== was) {
    var mine = PW.week(T.sessions, person()).list.filter(function(x){ return x.key === state.sess; });
    var hit = mine.filter(function(x){ return x.today; })[0] ||
      (was ? null : mine.filter(function(x){ return !x.done; })[0]);
    if(hit) PW.markWeek(person(), hit.id, !was);
  }
  /* Completing a set with work still to come starts the rest that follows it. */
  var allDone = a.filter(Boolean).length >= nSets;
  if(a[k] && !allDone && restSec) armRest(restSec);
  renderStage();
}

function currentSession(){
  var hit = sessionsFor(state.loc, person()).filter(function(s){ return s.key === state.sess; })[0];
  return hit ? hit.data : null;
}

/* Every set of every exercise ticked, for the session the ticks belong to. */
function sessionComplete(sess){
  var ex = sess.exercises || [];
  if(!ex.length || RUN.sess !== state.sess) return false;
  return ex.every(function(e, i){
    var n = Math.max(1, parseInt(e.sets, 10) || 1);
    return setsArr(i, n).every(Boolean);
  });
}
function allDoneHTML(sess){
  return sessionComplete(sess)
    ? '<div class="alldone" role="status">' +
      (sess.weekly ? "Session complete. Ticked off for this week." : "Session complete. Now tick it off in your calendar.") + '</div>'
    : '';
}

/* ---- rest timer --------------------------------------------------------
   Ephemeral. The ticking interval is created in wireRunner, bound to the
   node on screen, so it lives exactly as long as the runner is mounted. */
var Rest = { endsAt: 0, iv: null };
function parseRestSec(s){
  var m = String(s || "").match(/(\\d+)\\s*s/i);
  return m ? Number(m[1]) : 0;
}
function restLeft(){
  return Rest.endsAt ? Math.max(0, Math.round((Rest.endsAt - Date.now()) / 1000)) : 0;
}
function stopRest(){
  if(Rest.iv){ clearInterval(Rest.iv); Rest.iv = null; }
  Rest.endsAt = 0;
}
function armRest(sec){
  if(Rest.iv){ clearInterval(Rest.iv); Rest.iv = null; }
  Rest.endsAt = Date.now() + sec * 1000;
}
function mountRestTick(){
  if(Rest.iv){ clearInterval(Rest.iv); Rest.iv = null; }
  if(!Rest.endsAt) return;
  function paint(){
    var num = document.getElementById("restNum");
    var btn = document.getElementById("restBtn");
    var lbl = document.getElementById("restLbl");
    var left = restLeft();
    if(num) num.textContent = left > 0 ? left : "";
    if(left <= 0){
      clearInterval(Rest.iv); Rest.iv = null; Rest.endsAt = 0;
      if(btn){ btn.classList.remove("live"); btn.classList.add("done"); }
      if(lbl) lbl.textContent = "Rest done — go";
      try{ if(navigator.vibrate) navigator.vibrate([120, 60, 120]); }catch(e){}
    }
  }
  Rest.iv = setInterval(paint, 250);
  paint();
}

function el(tag, cls, html){
  var e = document.createElement(tag || "div");
  if(cls) e.className = cls;
  if(html !== undefined) e.innerHTML = html;
  return e;
}

/* Sessions available to the current person at the current location: the ones
   they train together, then their own. "Together" is a session, not a third
   person — it belongs in both their weeks.

   Shared comes first because at home the only per-person session left is
   Optional Extras, which is explicitly unscheduled — leading with it put the
   least important card in front of Friday's actual session. */
function sessionsFor(loc, who){
  var atLoc = T.sessions[loc] || {};
  var out = [];
  var shared = atLoc.shared || {};
  Object.keys(shared).forEach(function(k){
    out.push({ key: "shared:" + k, data: shared[k], together: true });
  });
  var own = atLoc[who] || {};
  Object.keys(own).forEach(function(k){
    out.push({ key: who + ":" + k, data: own[k], together: false });
  });
  return out;
}

function setLoc(loc){
  state.loc = loc; state.sess = null;
  /* Chosen by hand — hold it for the rest of today, so the auto-resolution
     below cannot drag them back to the gym on their way to the airport. */
  state.locPinned = true;
  saveState(); renderPills(); renderStage();
}
function setSess(s){ state.sess = s; saveState(); renderStage(); }

function renderPills(){
  var wrap = document.getElementById("pills");
  wrap.innerHTML = "";
  /* Three locations, and only locations. "Guide" sat in this row as a fourth
     pill, which put a reference section inside an equipment control — two
     different meanings wearing the same clothes. It has its own button below
     the session now. */
  var locs = locsFor(person());
  /* A weekly list already names every session, wherever it is trained. */
  wrap.hidden = locs.length < 2 || PW.week(T.sessions, person()).list.length > 0;
  locs.forEach(function(loc){
    var lbl = LOC_LABEL[loc];
    var p = el("button", "pill",
      "<b>" + esc(lbl[0]) + "</b><span>" + esc(lbl[1]) + "</span>");
    p.type = "button";
    p.setAttribute("aria-pressed", String(state.loc === loc));
    p.addEventListener("click", function(){ setLoc(loc); });
    wrap.appendChild(p);
  });
}

/* Reference, not equipment: the week, cardio zones, step goal, progression. */
function guideLinkHTML(){
  return state.loc === "guide"
    ? '<button type="button" class="guidelink back" id="guideBtn">' +
        '&larr; Back to today\u2019s session</button>'
    : '<button type="button" class="guidelink" id="guideBtn">' +
        'Your week, cardio &amp; progression &rarr;</button>';
}

/* The partner's version of the same movement, by name. Only exact matches
   count, which is exactly right: those are the cards where the two of you
   stand at one station and swap the pin. Where the names differ (his fly and
   face pull against her superset of both) there is nothing to line up. */
function partnerExercises(sess){
  var map = {};
  if(!sess.partner) return map;
  var key = String(state.sess).split(":")[1];
  var theirs = ((T.sessions[state.loc] || {})[sess.partner.toLowerCase()] || {})[key];
  if(!theirs) return map;
  theirs.exercises.forEach(function(e){ map[e.name] = e; });
  return map;
}

function tagHTML(extras){
  var out = "";
  for(var k in extras){
    out += '<span class="tag' + (k==="load" ? " load" : "") + '">' + esc(extras[k]) + '</span>';
  }
  return out;
}

var FOCUS_LABEL = { a: "upper body", g: "legs / glutes", p: "inner thigh", c: "core" };

function exHTML(e, mate, mateName){
  var duoBlock = "";
  if(e.shared){
    duoBlock = '<div class="duo">' +
      '<div class="duo-half p"><span class="who">Philipp</span><strong>' + esc(e.philippLoad) + '</strong></div>' +
      '<div class="duo-half e"><span class="who">Eunice</span><strong>' + esc(e.euniceLoad) + '</strong></div>' +
      '</div>';
  }
  var demo = VIDEOS[e.name]
    ? '<a class="demo" href="' + esc(VIDEOS[e.name]) + '" target="_blank" rel="noopener noreferrer"' +
      ' aria-label="Watch a demo of ' + esc(e.name) + '">' +
      '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5v14l11-7z"/></svg>Demo</a>'
    : '';

  /* Shown only in list order, where there is no tier heading above the card. */
  var tierTag = mateName
    ? '<span class="tag tier' + (e.tier === "maint" ? " maint" : "") + '">' +
      (e.tier === "maint" ? "maintenance" : "primary") + '</span>'
    : '';

  /* The line says "you are both at this station", so it does not wait for a
     load. Two of you own the hip thrust and neither has a weight written down;
     hiding the line there made the one genuinely shared station look solo. */
  var mateLoad = mate
    ? '<div class="ex-mate" style="--mate:var(--' + esc(String(mateName).toLowerCase()) + ')">' +
      '<span class="who">' + esc(mateName) + '</span>' +
      (mate.extras && mate.extras.load ? '<b>' + esc(mate.extras.load) + '</b>' : '') +
      '<span>' + esc(mate.sets) + ' × ' + esc(mate.reps) + '</span></div>'
    : '';

  return '<div class="ex' + (e.tier === "maint" ? " maint" : "") + '">' +
    '<div class="ex-head"><div><div class="ex-name">' + esc(e.name) + '</div>' +
    (e.ref ? '<div class="ex-ref">' + esc(e.ref) + '</div>' : '') + '</div>' +
    demo + '</div>' +
    '<div class="tag-row">' +
      tierTag +
      '<span class="tag sr">' + esc(e.sets) + ' × ' + esc(e.reps) + '</span>' +
      '<span class="tag">' + esc(FOCUS_LABEL[e.focus]) + '</span>' +
      tagHTML(e.extras) +
    '</div>' +
    (e.solo
      ? '<div class="ex-solo">' +
        '<svg viewBox="0 0 24 24" aria-hidden="true">' +
        '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/>' +
        '<circle cx="9" cy="7" r="4"/><path d="M19 8v6M22 11h-6"/></svg>' +
        '<span><b>On your own.</b> ' + esc(e.solo) + '.</span></div>'
      : '') +
    mateLoad +
    (e.cue ? '<div class="ex-cue">' + esc(e.cue) + '</div>' : '') +
    duoBlock +
    '</div>';
}

var beforeGuide = null;
function wireGuideBtn(){
  var b = document.getElementById("guideBtn");
  if(b) b.addEventListener("click", function(){
    if(state.loc === "guide"){
      /* Back to wherever they actually were, not to a hardcoded gym — on a
         Sunday that would undo the jump to Home. */
      setLoc(beforeGuide || "gym");
    }else{
      beforeGuide = state.loc;
      setLoc("guide");
    }
  });
}

function runnerHTML(sess){
  var ex = sess.exercises || [];
  if(!ex.length) return "";
  var i = Math.min(Math.max(RUN.i, 0), ex.length - 1);
  var e = ex[i];
  var partnerSess = sess.partner ? partnerExercises(sess) : {};

  var dots = ex.map(function(x, n){
    /* An exercise whose sets are all ticked reads as done in the strip too,
       even if you have not walked past it with Next. */
    var xs = parseInt(x.sets, 10) || 0;
    var allTicked = xs > 0 && setsArr(n, xs).filter(Boolean).length >= xs;
    return '<button type="button" class="run-dot' + (n === i ? " on" : "") +
      ((n < i || allTicked) ? " done" : "") + '" data-go="' + n + '" ' +
      'aria-label="Exercise ' + (n+1) + ': ' + esc(x.name) + '"' +
      (n === i ? ' aria-current="true"' : '') + '></button>';
  }).join("");

  var nSets = Math.max(1, parseInt(e.sets, 10) || 1);
  var done = setsArr(i, nSets);
  var nDone = done.filter(Boolean).length;
  var setPills = done.map(function(on, k){
    return '<button type="button" class="set-pill' + (on ? " on" : "") + '" ' +
      'data-set="' + k + '" aria-pressed="' + on + '" ' +
      'aria-label="Set ' + (k+1) + (on ? ", done — tap to undo" : "") + '">' +
      '<span class="set-n">' + (k+1) + '</span>' +
      '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20 6 9 17l-5-5"/></svg>' +
    '</button>';
  }).join("");
  var trackHTML = '<div class="run-track" data-n="' + nSets + '">' +
    '<div class="track-head"><span class="track-lbl">Sets done</span>' +
      '<span class="track-count"><b>' + nDone + '</b> / ' + nSets + '</span></div>' +
    '<div class="track-pills">' + setPills + '</div>' +
  '</div>';

  var restSec = parseRestSec(e.extras && e.extras.rest);
  var live = restSec && Rest.endsAt && restLeft() > 0;
  var restHTML = restSec
    ? '<button type="button" class="run-rest' + (live ? " live" : "") + '" ' +
        'id="restBtn" data-sec="' + restSec + '" aria-label="Rest timer">' +
        '<svg viewBox="0 0 24 24" aria-hidden="true">' +
          '<circle cx="12" cy="13" r="8"/><path d="M12 9v4l2 2M9 2h6"/></svg>' +
        '<span id="restLbl">' + (live ? "Resting" : "Rest " + restSec + "s") + '</span>' +
        '<b id="restNum">' + (live ? restLeft() : "") + '</b>' +
      '</button>'
    : '';

  return '<div class="runner">' +
    '<div class="run-head">' +
      '<div class="run-count">' + (i + 1) + ' <span>of ' + ex.length + '</span></div>' +
      '<div class="run-sess">' + esc(sess.title) + '</div>' +
      '<button type="button" class="run-exit" id="runExit">Done</button>' +
    '</div>' +
    '<div class="run-dots">' + dots + '</div>' +
    '<div class="run-body">' + exHTML(e, partnerSess[e.name], sess.partner) + '</div>' +
    '<div class="run-do">' + trackHTML + restHTML + '</div>' +
    allDoneHTML(sess) +
    '<div class="run-nav">' +
      '<button type="button" class="run-prev" data-go="' + (i - 1) + '"' +
        (i === 0 ? " disabled" : "") + '>&larr; Back</button>' +
      (i === ex.length - 1
        ? '<button type="button" class="run-fin" id="runExit2">Finish</button>'
        : '<button type="button" class="run-next" data-go="' + (i + 1) + '">Next &rarr;</button>') +
    '</div>' +
  '</div>';
}

function wireRunner(n){
  var exit = document.getElementById("runExit");
  if(exit) exit.addEventListener("click", exitRun);
  var exit2 = document.getElementById("runExit2");
  if(exit2) exit2.addEventListener("click", exitRun);
  document.querySelectorAll("[data-go]").forEach(function(b){
    if(b.disabled) return;
    b.addEventListener("click", function(){ goRun(Number(b.dataset.go), n); });
  });

  var track = document.querySelector(".run-track");
  var nSets = track ? Number(track.dataset.n) : 0;
  var rb = document.getElementById("restBtn");
  var restSec = rb ? Number(rb.dataset.sec) : 0;

  document.querySelectorAll(".set-pill").forEach(function(b){
    b.addEventListener("click", function(){
      toggleSet(RUN.i, Number(b.dataset.set), nSets, restSec);
    });
  });
  if(rb) rb.addEventListener("click", function(){
    if(Rest.endsAt && restLeft() > 0){ stopRest(); renderStage(); }
    else { armRest(restSec); renderStage(); }
  });
  mountRestTick();
}

function renderStage(){
  var stage = document.getElementById("stage");
  var who = person();

  if(state.loc === "guide"){
    stage.innerHTML = profileHTML() + guideHTML() + guideLinkHTML();
    wireGuideBtn();
    return;
  }

  var list = sessionsFor(state.loc, who);

  if(!list.length){
    stage.innerHTML = profileHTML() + noticeHTML() +
      '<div style="padding:36px 18px;text-align:center;color:var(--muted);font-size:13px">' +
      'No plan for this combination yet.</div>';
    return;
  }

  /* Open on today's session, not on whichever happens to be first. Arriving
     from the Hub, which already resolved the day, this is what keeps the
     answer from being thrown away at the door. */
  var keys = list.map(function(s){ return s.key; });
  var tkey = todaysKey(list);
  if(!state.sess || keys.indexOf(state.sess) === -1) state.sess = tkey || keys[0];
  var current = list.filter(function(s){ return s.key === state.sess; })[0];
  var sess = current.data;

  var tabs = list.map(function(s){
    var partner = s.data.partner;
    var isToday = s.key === tkey;
    return '<button type="button" role="tab" class="sess-tab' + (s.together ? " together" : "") +
      (partner ? " duo" : "") + (isToday ? " is-today" : "") + '"' +
      (partner ? ' style="--partner:var(--' + esc(partner.toLowerCase()) + ')"' : '') +
      ' aria-selected="' + (state.sess === s.key) + '" data-sess="' + esc(s.key) + '">' +
      esc(s.data.title) + '<span>' + (isToday ? "Today &middot; " : "") +
      esc(s.data.day) + '</span></button>';
  }).join("");

  /* Say what today actually is when no session claims it, instead of letting
     an arbitrary open tab imply you are due to train. */
  var rhythm = (T.weeklyRhythm[who] || []).filter(function(r){
    return r.day === todayKey();
  })[0];
  var restBanner = "";
  var week = PW.week(T.sessions, who);
  if(!week.list.length && !tkey && state.loc !== "guide"){
    restBanner = '<div class="today-note">' +
      (rhythm && rhythm.type !== "training"
        ? 'Today is <b>' + esc(rhythm.what || "a rest day") + '</b> — nothing to train.'
        : 'No session is recorded for today.') +
      ' Showing ' + esc(sess.title) + '.</div>';
  }

  var primary = sess.exercises.filter(function(e){ return e.tier === "primary"; });
  var maint = sess.exercises.filter(function(e){ return e.tier === "maint"; });

  /* A session trained with the other person is rendered in list order, not
     grouped by tier. On your own the two tiers are the useful split — what to
     push, what to hold. Standing next to someone, the order you walk the gym
     in beats the label, and grouping by tier tore the two people's lists apart
     at different points. The tier still shows, as a dot on each card. */
  var body;
  if(sess.partner){
    var partnerSess = partnerExercises(sess);
    body = sess.exercises.map(function(e){
      return exHTML(e, partnerSess[e.name], sess.partner);
    }).join("");
  } else if(sess.circuit){
    /* The machines count and guide, so there is nothing to tick per station:
       the list is a reminder of the order, the week's tick is the log. */
    body = sess.exercises.length < 2 ? '' : '<ol class="stations">' + sess.exercises.map(function(e, i){
      return '<li><span>' + (i + 1) + '</span><b>' + esc(e.name) + '</b>' +
        (e.ref ? '<i>' + esc(e.ref) + '</i>' : '') + '</li>';
    }).join("") + '</ol>';
  } else {
    body =
      '<div class="tier-head"><span class="tier-dot primary"></span><span class="tier-name">Primary</span>' +
      '<span class="tier-desc">Progressive · RIR 2</span></div>' +
      primary.map(function(e){ return exHTML(e); }).join("") +
      (maint.length ? '<div class="tier-head"><span class="tier-dot maint"></span><span class="tier-name">Maintenance</span>' +
      '<span class="tier-desc">2 sets · RIR 3 · never progress</span></div>' +
      maint.map(function(e){ return exHTML(e); }).join("") : "");
  }

  /* The exercises come first. The profile header is planning information —
     body-fat targets are not what you need on the third set. */
  /* In session: the runner replaces the page. Everything else here is
     planning information, and none of it belongs on screen on the third set. */
  if(RUN.on && RUN.sess === state.sess){
    stage.innerHTML = runnerHTML(sess);
    wireRunner(sess.exercises.length);
    return;
  }

  stage.innerHTML =
    (week.list.length ? weekHTML(week)
      : '<div class="sess-tabs" role="tablist">' + tabs + '</div>') +
    restBanner +
    '<div class="sess-head"><div class="sess-title">' + esc(sess.title) +
    (sess.durationMin ? '<span class="sess-dur">' + (sess.exercises.length > 1 ? esc(PW.size(sess)) + ' &middot; ' : '') +
      '~' + esc(sess.durationMin) + ' min</span>' : '') + '</div>' +
    '<div class="sess-focus">' + esc(sess.focus) + '</div>' +
    (sess.circuit
      ? (week.list.some(function(x){ return x.key === state.sess && x.done; }) ? ''
        : '<button type="button" class="startbtn" data-wkdone="' + esc(state.sess) +
          '" aria-pressed="false">Done</button>')
      : '<button type="button" class="startbtn" id="startBtn">Start session &rarr;</button>') +
    '</div>' +
    allDoneHTML(sess) +
    (sess.note ? '<div class="opt-banner">' + esc(sess.note) + '</div>' : '') +
    body +
    noticeHTML() +
    profileHTML() +
    guideLinkHTML();
  wireGuideBtn();

  var sb = document.getElementById("startBtn");
  if(sb) sb.addEventListener("click", function(){ startRun(state.sess); window.scrollTo(0,0); });

  stage.querySelectorAll("[data-wk]").forEach(function(b){
    b.addEventListener("click", function(){
      state.loc = b.dataset.loc; setSess(b.dataset.wk);
    });
  });
  stage.querySelectorAll("[data-wkdone]").forEach(function(b){
    b.addEventListener("click", function(){
      PW.markWeek(person(), b.dataset.wkdone, b.getAttribute("aria-pressed") !== "true");
      renderStage();
      var again = document.querySelector('.wk-tick[data-wkdone="' + b.dataset.wkdone + '"]');
      if(again) again.focus({ preventScroll:true });
    });
  });
  stage.querySelectorAll("[data-sess]").forEach(function(t){
    t.addEventListener("click", function(){ setSess(t.getAttribute("data-sess")); });
  });
}

/* Stand-ins, extras, travel: there when wanted, never owed. */
function othersHTML(){
  var rows = "", open = false;
  locsFor(person()).forEach(function(loc){
    sessionsFor(loc, person()).forEach(function(s){
      if(s.data.weekly) return;
      if(state.sess === s.key) open = true;
      rows += '<div class="wk-row"><button type="button" class="wk-pick" data-wk="' + esc(s.key) +
        '" data-loc="' + esc(loc) + '" aria-pressed="' + (state.sess === s.key) + '"><b>' +
        esc(s.data.title) + '</b><span>' + esc(s.data.day) + '</span></button></div>';
    });
  });
  return rows && '<details class="wk-more"' + (open ? ' open' : '') +
    '><summary>Other sessions</summary>' + rows + '</details>';
}

/* The week as a list to tick off, in place of tabs with days on them. */
function weekHTML(w){
  return '<div class="week"><div class="wk-head"><b>This week</b><span>' + w.nDone + ' of ' +
    w.list.length + ' done</span></div>' +
    '<div class="pw-progress" aria-hidden="true">' + w.list.map(function(x, i){
      return '<i' + (i < w.nDone ? ' class="on"' : '') + '></i>';
    }).join("") + '</div>' +
    w.list.map(function(x){
      var s = x.data;
      return '<div class="wk-row' + (x.done ? " done" : "") + '">' +
        '<button type="button" class="wk-pick" data-wk="' + esc(x.key) + '" data-loc="' + esc(x.loc) +
          '" aria-pressed="' + (state.sess === x.key) + '"><b>' + esc(s.title) + '</b><span>' +
          (x.done ? "Done" : PW.size(s) +
            (w.next && w.next.id === x.id ? " · next" : "")) + '</span></button>' +
        '<button type="button" class="wk-tick" data-wkdone="' + esc(x.id) + '" aria-pressed="' + x.done +
          '" aria-label="Done this week: ' + esc(s.title) + '">' +
          '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20 6 9 17l-5-5"/></svg></button></div>';
    }).join("") +
    (w.next && w.yesterday && !w.today
      ? '<p class="wk-hint">You trained yesterday. A day in between is better, but it is your call.</p>' : '') +
    (!w.next ? '<p class="wk-hint">All done. The list starts again on Monday.</p>' : '') +
    othersHTML() + '</div>';
}

function profileHTML(){
  var who = person();
  var prof = T.profiles[who];
  var meta = "";
  for(var k in prof.meta){
    meta += '<div>' + esc(k) + '<strong>' + esc(prof.meta[k]) + '</strong></div>';
  }
  return '<div class="profile" style="--accent:' + (who === "eunice" ? "var(--eunice)" : "var(--philipp)") + '">' +
    '<div class="pname">' + esc(PW.PEOPLE[who].name) + '<span class="pbadge">' + esc(prof.badge) + '</span></div>' +
    '<div class="pgoal">' + esc(prof.goal) + '</div>' +
    '<div class="pmeta">' + meta + '</div>' +
    '</div>';
}

function noticeHTML(){
  var note = T.locationNotes[state.loc];
  return note ? '<div class="notice">' + esc(note) + '</div>' : "";
}

function guideHTML(){
  var wk = T.weeklyRhythm[person()] || [];
  var wkRows = wk.map(function(d){
    return '<div class="ref-item"><div class="ref-item-k">' + esc(d.day) + '</div>' +
      '<div class="ref-item-v">' + esc(d.what) + '</div></div>';
  }).join("");
  var weekCard = '<div class="ref-card"><div class="ref-head"><div class="ref-title">Your week</div></div>' +
    '<div class="ref-body">' + wkRows + '</div></div>';

  var c = T.cardioProtocol;
  var z = c.zone2;
  var cardioCard = '<div class="ref-card"><div class="ref-head"><div class="ref-title">Zone 2 cardio</div>' +
    '<div class="ref-intro">' + c.context + '</div></div><div class="ref-body">' +
    '<div class="hr-zone">' +
    '<div class="hrz"><div class="hrz-n">&lt;106</div><div class="hrz-l">Zone 1</div></div>' +
    '<div class="hrz z2"><div class="hrz-n">' + z.heartRateRange.split(" ")[0] + '</div><div class="hrz-l">Zone 2 ✓</div></div>' +
    '<div class="hrz"><div class="hrz-n">&gt;124</div><div class="hrz-l">too high</div></div>' +
    '</div>' +
    '<div class="ref-item"><div class="ref-item-k">Setup</div><div class="ref-item-v">' + z.padSettings + ' · ' + z.note + '</div></div>' +
    '<div class="ref-item"><div class="ref-item-k">Duration</div><div class="ref-item-v">' + z.duration + ', ' + z.schedule + '</div></div>' +
    '<div class="ref-item"><div class="ref-item-k">Evening</div><div class="ref-item-v">' + z.eveningRule + '</div></div>' +
    '</div></div>';

  var s = T.cardioProtocol.stepTarget;
  var stepsCard = '<div class="ref-card"><div class="ref-head"><div class="ref-title">Steps · the real lever</div></div>' +
    '<div class="ref-body">' +
    '<div class="ref-item"><div class="ref-item-k">Current</div><div class="ref-item-v">' + s.current + '</div></div>' +
    '<div class="ref-item"><div class="ref-item-k">Goal</div><div class="ref-item-v"><strong>' + s.goal + '/day</strong></div></div>' +
    '<div class="ref-item"><div class="ref-item-k">Parking</div><div class="ref-item-v">' + s.parkingHack + '</div></div>' +
    '<div class="ref-item"><div class="ref-item-k">Why</div><div class="ref-item-v">' + s.why + '</div></div>' +
    '</div></div>';

  var p = T.progression[person()];
  var progCard = p ? '<div class="ref-card"><div class="ref-head"><div class="ref-title">Progression</div>' +
    '<div class="ref-intro">' + p.method + '</div></div><div class="ref-body">' +
    '<div class="ref-item"><div class="ref-item-k">Primary</div><div class="ref-item-v">' + p.primaryRule + '</div></div>' +
    (p.maintenanceRule ? '<div class="ref-item"><div class="ref-item-k">Maint.</div><div class="ref-item-v">' + p.maintenanceRule + '</div></div>' : '') +
    (p.mindMuscle ? '<div class="ref-item"><div class="ref-item-k">Focus</div><div class="ref-item-v">' + p.mindMuscle + '</div></div>' : '') +
    '<div class="ref-item"><div class="ref-item-k">Deload</div><div class="ref-item-v">' + p.deload + '</div></div>' +
    '</div></div>' : '';

  return '<div class="guide">' + weekCard + stepsCard + cardioCard + progCard + '</div>';
}

PW.mountRail();
PW.mountSwitcher(document.getElementById("switcher"));
PW.mountTabs("workout", "../");

// Switching person keeps the location but resets the session, since the
// two people don't train the same split.
window.addEventListener("pw:person", function(){
  var restored = loadState();
  state.loc = restored.loc; state.sess = restored.sess;
  state.locPinned = restored.locPinned;
  resolveTodayLocation();
  renderPills(); renderStage();
});

resolveTodayLocation();
renderPills();
renderStage();
saveState();
</script>

</body>
</html>
"""

html = html.replace("__DATA__", data_json)\
        .replace("__CSSV__", ASSET_V["css"]).replace("__JSV__", ASSET_V["js"])
html = html.replace("__VIDEOS__", videos_json)

with open(OUT_PATH, "w", encoding="utf-8") as f:
    f.write(html)

print("written, length:", len(html))
