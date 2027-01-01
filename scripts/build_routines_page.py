"""Build hub/skincare/index.html and hub/hair/index.html from data/routines.json.

Same pattern as build_workout_page.py: read the data, inline it, render in the
browser. No runtime fetch, so both pages work offline once cached.

The two people have different routine shapes and the page handles both:

  philipp  "weekly"          one AM routine, one active per weekday
  eunice   "seasonal-weekly" four seasons, each with its own AM routine and
                             a different PM protocol for all seven days

So the skincare page resolves today's season first, then today's day, and
shows only that. Safety rules carrying an appliesTo field surface on the day
they govern.
"""

import json
import os

from icon_set import icon_set

BASE = os.path.dirname(__file__)
DATA = os.path.join(BASE, "..", "data", "routines.json")
OUT_SKIN = os.path.join(BASE, "..", "hub", "skincare", "index.html")
OUT_HAIR = os.path.join(BASE, "..", "hub", "hair", "index.html")

data = json.load(open(DATA, encoding="utf-8"))
data_json = json.dumps(data, ensure_ascii=False)


def _digest(rel):
    """Content hash for a shared asset, so a stale HTTP cache entry cannot
    outlive a change. The service worker revalidates eventually; this closes
    the window before it does."""
    import hashlib
    p = os.path.join(BASE, "..", "hub", rel)
    return hashlib.sha1(open(p, "rb").read()).hexdigest()[:8]

ASSET_V = {"css": _digest("app.css"), "js": _digest("app.js")}

SHARED_CSS = """
  body{
    background:var(--bg);color:var(--text);
    font-family:var(--f-ui);
    -webkit-font-smoothing:antialiased;
    min-height:100dvh;max-width:600px;margin:0 auto;
    padding:
      calc(env(safe-area-inset-top) + 20px)
      calc(env(safe-area-inset-right) + 18px)
      calc(var(--bar) + 26px)
      calc(env(safe-area-inset-left) + 18px);
  }

  h1{font-size:29px;font-weight:700;letter-spacing:-.02em;margin:0 0 4px;color:var(--accent)}
  .sub{font-family:var(--f-read);font-size:15.5px;color:var(--muted);margin:0 0 20px;line-height:1.6}

  /* Type floor: 14px for secondary, 16px+ for anything you act on.
     This page is read standing at a sink. */
  .card{
    background:var(--surface);border:1px solid var(--line);
    border-radius:16px;margin-bottom:14px;overflow:hidden;
  }
  .card-head{
    display:flex;align-items:baseline;gap:10px;flex-wrap:wrap;
    padding:15px 18px 12px;border-bottom:1px solid var(--line);
  }
  .card-head .k{
    font-family:var(--f-data);font-size:13px;font-weight:700;
    color:var(--accent);
  }
  .card-head .meta{font-family:var(--f-data);font-size:13px;color:var(--muted2);margin-left:auto}
  .card-head .focus{font-size:15px;color:var(--text);font-weight:600;width:100%;margin-top:2px}

  ol.steps .n{
    font-family:var(--f-data);font-variant-numeric:tabular-nums;font-size:13px;font-weight:700;color:var(--muted2);
    font-variant-numeric:tabular-nums;
  }
  ol.steps .t{font-size:16.5px;font-weight:600;line-height:1.35}
  ol.steps .p{font-size:15px;color:var(--muted);margin-top:3px;line-height:1.45}
  ol.steps .h{font-family:var(--f-read);font-size:15px;color:var(--muted2);margin-top:4px;line-height:1.55}

  .empty{padding:20px 18px;font-family:var(--f-read);font-size:15px;color:var(--muted);line-height:1.55}

  /* day strip */
  .days{display:flex;gap:5px;margin-bottom:14px}
  .day{
    flex:1;min-height:var(--tap);border-radius:11px;
    border:1px solid var(--line);background:var(--surface);
    color:var(--muted);font-family:inherit;font-size:13px;font-weight:600;
    cursor:pointer;padding:6px 2px;
  }
  .day small{display:block;font-family:var(--f-data);font-size:13px;font-weight:400;color:var(--muted2);margin-top:2px}
  .day[aria-pressed="true"]{background:var(--accent);border-color:var(--accent);color:var(--bg)}
  .day[aria-pressed="true"] small{color:inherit;font-weight:400}
  .day:focus-visible{outline:2px solid var(--accent);outline-offset:2px}

  .season{
    display:inline-flex;align-items:center;gap:8px;
    font-family:var(--f-data);font-size:13px;color:var(--muted);
    background:var(--surface-2);border:1px solid var(--line);
    border-radius:9px;padding:7px 12px;margin-bottom:14px;
  }
  .season b{color:var(--text);font-weight:600}

  /* phase strip — which stage of the protocol he is on */
  .phase-bar{margin-bottom:12px}
  .phase-toggle{
    display:inline-flex;align-items:center;gap:9px;
    min-height:var(--tap);padding:0 14px;border-radius:11px;
    border:1px solid var(--line);background:var(--surface);
    font-family:inherit;font-size:14px;color:var(--muted);cursor:pointer;
  }
  .phase-toggle .pl{
    font-family:var(--f-data);font-size:13px;color:var(--muted2);
  }
  .phase-toggle b{color:var(--text);font-weight:600}
  .phase-toggle .chev{
    width:7px;height:7px;border-right:2px solid var(--muted2);
    border-bottom:2px solid var(--muted2);transform:rotate(45deg);margin-left:2px;
  }
  .phase-toggle[aria-expanded="true"] .chev{transform:rotate(-135deg)}
  .phase-toggle:focus-visible{outline:2px solid var(--accent);outline-offset:2px}

  .phases{display:flex;gap:5px;margin-bottom:10px}
  .phase{
    flex:1;min-height:var(--tap);border-radius:11px;
    border:1px solid var(--line);background:var(--surface);
    color:var(--muted);font-family:inherit;font-size:13px;font-weight:600;
    cursor:pointer;padding:6px 4px;
  }
  .phase small{display:block;font-family:var(--f-data);font-size:13px;font-weight:400;color:var(--muted2);margin-top:2px}
  .phase[aria-pressed="true"]{background:var(--accent);border-color:var(--accent);color:var(--bg)}
  .phase[aria-pressed="true"] small{color:inherit;font-weight:400}
  .phase:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
  .phase-note{
    font-family:var(--f-read);font-size:15px;color:var(--muted);line-height:1.5;
    margin-bottom:14px;padding-left:2px;
  }

  /* the one step that changes night to night */
  ol.steps .t.active-step{color:var(--accent)}

  /* safety */
  .rule{
    border:1px solid var(--line);border-left:3px solid var(--muted2);
    background:var(--surface-2);border-radius:0 12px 12px 0;
    padding:13px 16px;margin-bottom:12px;
  }
  .rule.critical{border-left-color:var(--warn);background:var(--warn-fill)}
  .rule .rt{
    font-family:var(--f-data);font-size:13px;font-weight:700;
    color:var(--muted2);margin-bottom:6px;display:flex;align-items:center;gap:7px;
  }
  .rule.critical .rt{color:var(--warn)}
  .rule p{margin:0;font-family:var(--f-read);font-size:15px;line-height:1.6;color:var(--muted)}
  .rule.critical p{color:var(--text)}

  /* progressive disclosure */
  details{
    background:var(--surface);border:1px solid var(--line);
    border-radius:14px;margin-bottom:12px;overflow:hidden;
  }
  details summary{
    min-height:var(--tap);display:flex;align-items:center;gap:9px;
    padding:13px 18px;cursor:pointer;font-size:15px;font-weight:600;
    list-style:none;color:var(--text);
  }
  details summary::-webkit-details-marker{display:none}
  details summary::after{
    content:"";margin-left:auto;width:8px;height:8px;flex:none;
    border-right:2px solid var(--muted2);border-bottom:2px solid var(--muted2);
    transform:rotate(45deg);transition:transform .18s ease;
  }
  details[open] summary::after{transform:rotate(-135deg)}
  details summary:focus-visible{outline:2px solid var(--accent);outline-offset:-2px}

  /* The routine you are not doing right now: present, one tap away, and not
     costing a screen of scroll. Its own card keeps its styling inside. */
  details.other-routine{background:none;border:0;margin-top:14px}
  details.other-routine > summary{
    color:var(--muted);font-weight:600;
    background:var(--surface);border:1px solid var(--line);border-radius:14px;
  }
  details.other-routine > summary .n{
    font-family:var(--f-data);font-size:13px;font-weight:400;color:var(--muted2);
  }
  details.other-routine[open] > summary{
    border-bottom-left-radius:0;border-bottom-right-radius:0;
  }
  .dl{padding:2px 18px 16px}
  .dl div{padding:9px 0;border-top:1px solid var(--line)}
  .dl .dk{font-family:var(--f-data);font-size:13px;color:var(--muted2);margin-bottom:3px}
  .dl .dv{font-family:var(--f-read);font-size:15px;line-height:1.6;color:var(--muted)}
  .dl .dv strong{color:var(--text)}

  .foot{font-size:13px;color:var(--muted2);line-height:1.6;margin-top:20px}

  /* Weekly check — a "when did I last do this" row, one per infrequent
     treatment. Shared by Hair's shower schedule and Skincare's weekly
     devices, so it takes its color from --accent rather than a fixed hue. */
  .schedrow{
    display:grid;grid-template-columns:1fr auto;align-items:baseline;
    gap:2px 12px;padding:13px 18px;border-bottom:1px solid var(--line);
  }
  .schedrow.other{opacity:.45}
  .sr-name{font-size:16px;font-weight:600}
  .sr-who{font-family:var(--f-data);font-size:12.5px;font-weight:400;color:var(--muted2)}
  .sr-cadence{
    grid-column:1;font-family:var(--f-data);font-size:13px;color:var(--muted2);
  }
  .sr-state{
    grid-column:2;grid-row:1;font-family:var(--f-data);font-size:13px;
    color:var(--muted);text-align:right;
  }
  .sr-state.due,.sr-state.late,.sr-state.unknown{color:var(--accent);font-weight:600}
  .sr-btn{
    grid-column:2;grid-row:2;justify-self:end;
    min-height:var(--tap);padding:0 14px;border-radius:10px;
    font-family:inherit;font-size:13.5px;font-weight:600;cursor:pointer;
  }
  .sr-btn.dobtn{background:var(--accent);border:1px solid var(--accent);color:var(--bg)}
  .sr-btn.undone{background:none;border:1px solid var(--line);color:var(--muted)}
  .sr-btn:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
  .dl em{font-style:italic;color:var(--muted2)}

  @media (prefers-reduced-motion:reduce){
    details summary::after{transition:none}
  }
"""

SHARED_JS_HEAD = """
const R = __DATA__;

function esc(s){
  return String(s == null ? "" : s)
    .replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;")
    .replace(/"/g,"&quot;");
}

/* Turn a JSON key into a readable label. The Products list used the raw key
   as its heading, so "vitaminC" and "eyeCreamAM" rendered as VITAMINC and
   EYECREAMAM — a mashed word that read like an error code. Restore the word breaks
   the key name swallowed, capitalise the first word, keep acronyms whole. */
var ACRO = { am:"AM", pm:"PM", spf:"SPF", bha:"BHA", pha:"PHA", pdrn:"PDRN", uv:"UV" };
function humanizeLabel(k){
  return String(k)
    .replace(/([a-z])([A-Z])/g, "$1 $2")
    .replace(/([a-zA-Z])(\\d)/g, "$1 $2")
    .replace(/(\\d)([a-zA-Z])/g, "$1 $2")
    .split(" ")
    .map(function(w, i){ return ACRO[w.toLowerCase()] || (i ? w.toLowerCase() : w.charAt(0).toUpperCase() + w.slice(1)); })
    .join(" ");
}

var DAYS = ["Mon","Tue","Wed","Thu","Fri","Sat","Sun"];
var DAY_LONG = {Mon:"Monday",Tue:"Tuesday",Wed:"Wednesday",Thu:"Thursday",
                Fri:"Friday",Sat:"Saturday",Sun:"Sunday"};

function todayKey(){
  // JS weeks start on Sunday; ours start on Monday.
  return DAYS[(new Date().getDay() + 6) % 7];
}

function stepList(steps, render, icon){
  if(!steps || !steps.length) return "";
  return '<ol class="steps">' + steps.map(function(s,i){
    return '<li>' + (icon ? icon(typeof s === "string" ? s : s.step, i)
        : '<span class="n">' + (i+1) + '</span>') + '<div>' + render(s) + '</div></li>';
  }).join("") + '</ol>';
}
"""


SKIN_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>Skincare · Pairwell</title>
<meta name="theme-color" content="#0B1220">
<link rel="stylesheet" href="../app.css?v=__CSSV__">
<style>
  :root{ --accent:var(--skin); }
__CSS__
  /* tonight's and this morning's ticks — today only */
  ol.steps li{grid-template-columns:52px 1fr;align-items:center;gap:14px;padding:13px 16px}
  ol.steps li.tickable{grid-template-columns:52px 1fr var(--tap)}
  .pw-tile{position:relative}
  h1{margin-bottom:16px}
  details.how{background:none;border:0;border-radius:0;margin:0;overflow:visible}
  details.how > summary{padding:0;min-height:var(--tap);display:flex;align-items:center;gap:10px}
  ol.steps .pw-tile .n{
    position:absolute;left:-6px;top:-6px;min-width:21px;height:21px;border-radius:11px;
    display:grid;place-items:center;background:var(--surface);border:1px solid var(--line);
    color:var(--text);
  }
  .tick{
    width:var(--tap);height:var(--tap);border-radius:12px;padding:0;
    border:2px solid var(--muted2);background:var(--surface-2);cursor:pointer;
    display:flex;align-items:center;justify-content:center;color:var(--bg);
  }
  .tick svg{width:20px;height:20px;fill:none;stroke:currentColor;stroke-width:3;
    stroke-linecap:round;stroke-linejoin:round;opacity:0}
  .tick[aria-pressed="true"]{background:var(--accent);border-color:var(--accent)}
  .tick[aria-pressed="true"] svg{opacity:1}
  .tick:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
  .alldone{padding:14px 18px;border-top:1px solid var(--line);background:var(--accent);
    color:var(--bg);font-size:15px;font-weight:700;line-height:1.5}
  .alldone[hidden]{display:none}

  /* one step per screen */
  .startbtn,.run-nav button,.run-nav a{
    display:flex;align-items:center;justify-content:center;min-height:56px;
    border-radius:13px;font-family:inherit;font-size:17px;font-weight:700;
    cursor:pointer;text-decoration:none;
    border:1px solid var(--accent);background:var(--accent);color:var(--bg);
  }
  .startbtn{width:calc(100% - 32px);margin:16px 16px 4px}
  .startbtn[hidden],.run-nav [hidden]{display:none}
  .run{
    width:100%;height:100%;max-width:none;max-height:none;margin:0;border:0;
    background:var(--bg);color:var(--text);
    padding:
      calc(env(safe-area-inset-top) + 20px)
      calc(env(safe-area-inset-right) + 18px)
      calc(env(safe-area-inset-bottom) + 20px)
      calc(env(safe-area-inset-left) + 18px);
  }
  .run[open]{display:flex;flex-direction:column}
  .run > *{width:100%;max-width:560px;margin-inline:auto}
  .run-head{display:flex;align-items:center;justify-content:space-between;
    font-family:var(--f-data);font-size:15px;color:var(--muted);margin-bottom:12px}
  .run .quiet{background:none;border-color:var(--line);color:var(--muted)}
  .run-head button{min-height:var(--tap);padding:0 16px;border-radius:11px;border:1px solid var(--line);
    font-family:var(--f-ui);font-size:15px;font-weight:600;cursor:pointer}
  .run-body{flex:1;display:flex;flex-direction:column;align-items:center;justify-content:center;
    text-align:center;gap:22px;padding:20px 0;outline:none}
  .run .pw-tile{width:132px;height:132px;border-radius:34px}
  .run .pw-tile .n{display:none}
  .run .t{font-size:28px;font-weight:700;line-height:1.2}
  .run .t.active-step{color:var(--accent)}
  .run .p{font-size:18px;color:var(--muted);margin-top:8px;line-height:1.4}
  .run .h{font-family:var(--f-read);font-size:18px;color:var(--muted);margin-top:12px;line-height:1.5}
  .run .rule{text-align:left;margin:0}
  .run-ring{
    width:168px;height:168px;border-radius:50%;display:grid;place-items:center;
    background:radial-gradient(closest-side,var(--bg) 88%,transparent 89%),
      conic-gradient(var(--accent) var(--left,100%),var(--line) 0);
    font-family:var(--f-data);font-variant-numeric:tabular-nums;font-size:42px;font-weight:700;
  }
  .run-nav{display:flex;gap:10px}
  .run-nav > *{flex:1}
  .run-nav .main{flex:2}
  .run button:focus-visible,.run a:focus-visible,.startbtn:focus-visible{outline:2px solid var(--text);outline-offset:2px}
</style>
</head>
<body>

<div class="pw-bar">
  <a class="pw-back" href="../"><svg viewBox="0 0 24 24"><path d="m15 5-7 7 7 7"/></svg> Hub</a>
  <div id="switcher"></div>
</div>

<h1>Skincare</h1>

<div id="season"></div>
<div class="days" id="days"></div>
<div id="stage"></div>
<dialog class="run" id="run" aria-label="Step by step"></dialog>

<script src="../app.js?v=__JSV__"></script>
<script>
__JSHEAD__

var state = { day: todayKey() };
var phasePanelOpen = false;

function person(){ return PW.get(); }
function routine(){ return R.skincare[person()]; }

/* ---- weekly check: when was it last done -----------------------------
   Same idea as Hair's shower schedule, applied to skincare's own
   easy-to-miss weekly devices (MFU, Collagen Glow Pen) — a mark-done
   button plus a due state, so a skipped Saturday shows as overdue
   instead of quietly vanishing back into "next week". */

function doneKey(id){ return "hub.skin.done." + id + "." + PW.person().code; }

function today0(){ var d = new Date(); d.setHours(0,0,0,0); return d; }

function lastDone(id){
  try{
    var v = localStorage.getItem(doneKey(id));
    if(!v) return null;
    var d = new Date(v + "T00:00:00");
    return isNaN(d) ? null : d;
  }catch(e){ return null; }
}

function markDone(id){
  var d = today0();
  var iso = d.getFullYear() + "-" +
            String(d.getMonth()+1).padStart(2,"0") + "-" +
            String(d.getDate()).padStart(2,"0");
  try{
    /* The date before this one, so taking a tick back restores it. */
    var old = localStorage.getItem(doneKey(id));
    if(old && old !== iso) localStorage.setItem(doneKey(id) + ".prev", old);
    localStorage.setItem(doneKey(id), iso);
  }catch(e){}
}
function clearDone(id){
  try{
    var prev = localStorage.getItem(doneKey(id) + ".prev");
    if(prev) localStorage.setItem(doneKey(id), prev); else localStorage.removeItem(doneKey(id));
    localStorage.removeItem(doneKey(id) + ".prev");
  }catch(e){}
}

/* "High Focus Shot (MFU)" is the step "High Focus Shot (600–1200 shots …)". */
function isTreatment(t, step){
  return typeof step === "string" && step.indexOf(t.title.split(" (")[0]) === 0;
}

/* Returns {state, days, label} where state is one of
   unknown | done | soon | due | late. */
function dueState(t){
  var last = lastDone(t.id);
  if(!last) return { state:"unknown", days:null, label:"Never logged" };
  var days = Math.round((today0() - last) / 86400000);
  if(days === 0) return { state:"done", days:0, label:"Done today" };

  var due = t.everyDays || 7;
  var late = t.everyDaysMax || due;
  if(days >= late && late > due) return { state:"late", days:days, label:days + " days ago — overdue" };
  if(days > due && late === due) return { state:"late", days:days, label:days + " days ago — overdue" };
  if(days >= due) return { state:"due", days:days, label:"Due — " + days + " days ago" };
  var left = due - days;
  return { state:"soon", days:days, label:"In " + left + " day" + (left === 1 ? "" : "s") };
}

/* Which season covers today. Eunice's plan is seasonal; Philipp's is not. */
function seasonFor(r, date){
  if(!r.seasons) return null;
  var m = (date || new Date()).getMonth() + 1;
  for(var k in r.seasons){
    if(r.seasons[k].monthNumbers.indexOf(m) !== -1) return { key:k, data:r.seasons[k] };
  }
  return null;
}

function renderDays(){
  var wrap = document.getElementById("days");
  wrap.innerHTML = "";
  var today = todayKey();
  DAYS.forEach(function(d){
    var b = document.createElement("button");
    b.type = "button";
    b.className = "day";
    b.setAttribute("aria-pressed", String(state.day === d));
    b.setAttribute("aria-label", DAY_LONG[d] + (d === today ? " (today)" : ""));
    b.innerHTML = esc(d) + (d === today ? '<small>today</small>' : '<small>&nbsp;</small>');
    b.addEventListener("click", function(){ state.day = d; renderDays(); renderStage(); });
    wrap.appendChild(b);
  });
}

/* ---- step icons --------------------------------------------------------
   Chosen from the step's own words, first match wins, so a new step gets a
   picture without touching the data. Order matters: "Booster Pro over the
   sheet mask" is the device, "Night Cream + Rose Hip Oil" is the cream. */
var ICONS = __ICONS__;
var STEP_ICONS = [
  [/eye/i, "eye", "blue"],
  [/booster pro|high focus|glow pen/i, "device", "blue"],
  [/sheet mask/i, "mask", "blue"],
  [/micellar/i, "pad", "blue"],
  [/cleanse/i, "cleanse", "blue"],
  [/water wash/i, "water", "blue"],
  [/spf|sunscreen/i, "sun", "warm"],
  [/vitamin c/i, "vitc", "warm"],
  [/dry fully/i, "wait", "warm"],
  [/nivea|moisturi|cream/i, "cream", "green"],
  [/retinol|active of the night/i, "night", "rose"],
  [/gua sha/i, "guasha", "green"],
  [/\\boil\\b|\u00f6l/i, "oil", "warm"],
  [/./, "serum", "rose"]
];
function stepIcon(label, i){
  var x = STEP_ICONS.filter(function(r){ return r[0].test(label); })[0];
  return '<span class="pw-tile" style="--tile:var(--tile-' + x[2] + ')"><span class="n">' + (i+1) +
    '</span>' + ICONS[x[1]].replace("<svg", '<svg aria-hidden="true"') + '</span>';
}

/* ---- step ticks -------------------------------------------------------
   Which steps of today's routine are done, per person. Stamped with the day,
   so tomorrow starts empty. Keyed by the step's own text rather than its
   position: a phase change adds or drops step 03 and shifts every index. */
function ticksKey(){ return "hub.skin.steps." + PW.person().code; }
function dayStamp(){ return today0().toDateString(); }
function loadTicks(){
  try{
    var v = JSON.parse(localStorage.getItem(ticksKey()) || "null");
    if(v && v.d === dayStamp() && v.t) return v.t;
  }catch(e){}
  return {};
}
function saveTicks(t){
  try{ localStorage.setItem(ticksKey(), JSON.stringify({ d:dayStamp(), t:t })); }catch(e){}
}
/* Kept in memory too, so ticking still works when storage is blocked. */
var ticks = {};

function tickList(part, steps, render){
  Run.steps[part] = steps;
  var rows = steps.map(function(s,i){
    var label = typeof s === "string" ? s : s.step;
    var id = part + "|" + label + "|" + ((s && s.product) || "");
    var on = !!ticks[id];
    return '<li class="tickable">' + stepIcon(label, i) + '<div>' + render(s) + '</div>' +
      '<button type="button" class="tick" data-tick="' + esc(id) + '"' +
      (s && s.isOptional ? ' data-optional="1"' : '') +
      ' aria-pressed="' + on + '" aria-label="Done: ' + esc(label) + '">' +
      '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20 6 9 17l-5-5"/></svg></button></li>';
  }).join("");
  return '<button type="button" class="startbtn" data-run="' + part + '">Start</button>' +
    '<ol class="steps">' + rows + '</ol>' +
    '<div class="alldone" role="status" hidden>All steps done. Now tick it off in your calendar.</div>';
}

/* Updated in place, never by re-rendering: a re-render would snap shut the
   folded routine you are ticking inside. */
function paintAllDone(card){
  var note = card.querySelector(".alldone");
  if(!note) return;
  var open = card.querySelectorAll('.tick[aria-pressed="false"]:not([data-optional])');
  note.hidden = open.length > 0;
  var start = card.querySelector(".startbtn");
  start.hidden = !open.length;
  start.textContent = card.querySelector('.tick[aria-pressed="true"]') ? "Continue" : "Start";
}

/* ---- step by step ------------------------------------------------------
   The same list, one step per screen. "Done" presses that step's own tick in
   the list behind it, so ticks and the weekly log are written in one place.
   Only a step with waitSec gets a clock; the rest have no time pressure. */
var Run = { steps:{}, part:null, i:0, iv:null, lock:null };
var runEl = document.getElementById("run");

function runTicks(){
  return Array.prototype.slice.call(document.querySelectorAll('.tick[data-tick^="' + Run.part + '|"]'));
}
function startRun(part){
  Run.part = part;
  var first = runTicks().findIndex(function(b){ return b.getAttribute("aria-pressed") !== "true"; });
  Run.i = Math.max(0, first);
  runEl.showModal();
  renderRun();
  /* Phones dim after 30 s, which would hide the 90 s wait. Not vital. */
  if(navigator.wakeLock) navigator.wakeLock.request("screen").then(function(l){
    if(runEl.open) Run.lock = l; else l.release();
  }, function(){});
}
runEl.addEventListener("close", function(){
  clearInterval(Run.iv);
  if(Run.lock){ Run.lock.release(); Run.lock = null; }
});
function goRun(i){ Run.i = i; renderRun(); }

function renderRun(){
  clearInterval(Run.iv);
  var steps = Run.steps[Run.part], n = steps.length, s = steps[Run.i], btns = runTicks();
  var bar = '<div class="pw-progress" aria-hidden="true">' + btns.map(function(b){
    return '<i' + (b.getAttribute("aria-pressed") === "true" ? ' class="on"' : '') + '></i>';
  }).join("") + '</div>';

  if(!s){
    var left = btns.filter(function(b){
      return b.getAttribute("aria-pressed") !== "true" && !b.hasAttribute("data-optional");
    }).length;
    runEl.innerHTML = bar + '<div class="run-body" tabindex="-1"><div><div class="t">' +
      (left ? left + (left === 1 ? " step" : " steps") + " left open"
            : Run.part === "pm" ? "Done for tonight" : "Done for this morning") + '</div><div class="h">' +
      (left ? "Fine if you skipped on purpose. You can still tick it in the list." : "Now tick it off in your calendar.") +
      '</div></div></div><div class="run-nav"><button type="button" class="quiet" data-close>List</button>' +
      '<a class="main" href="../">Back to Today</a></div>';
  } else {
    /* The limits of a risky device belong on the screen where it is used. */
    var risky = (routine().weeklyTreatments || []).some(function(t){ return t.critical && isTreatment(t, s); });
    var rules = risky ? (routine().safetyRules || []).filter(function(x){
      return x.appliesTo && x.appliesTo.indexOf(todayKey().toLowerCase()) !== -1;
    }).map(ruleHTML).join("") : "";
    runEl.innerHTML = '<div class="run-head"><span>Step ' + (Run.i + 1) + ' of ' + n + '</span>' +
      '<button type="button" class="quiet" data-close>Close</button></div>' + bar +
      '<div class="run-body" tabindex="-1">' +
      (s.waitSec ? '<div class="run-ring" role="timer"></div>' : stepIcon(typeof s === "string" ? s : s.step, Run.i)) +
      '<div>' + stepHTML(s, true) + '</div>' + rules + '</div>' +
      '<div class="run-nav"><button type="button" class="quiet" data-go="' + (Run.i - 1) + '"' +
      (Run.i ? '' : ' hidden') + '>Back</button><button type="button" class="quiet" data-go="' + (Run.i + 1) + '">Skip</button>' +
      '<button type="button" class="main" data-ok>Done</button></div>';
    runEl.querySelector("[data-ok]").addEventListener("click", function(){
      if(btns[Run.i].getAttribute("aria-pressed") !== "true") btns[Run.i].click();
      goRun(Run.i + 1);
    });
    if(s.waitSec) runClock(s.waitSec);
  }
  runEl.querySelectorAll("[data-go]").forEach(function(b){
    b.addEventListener("click", function(){ goRun(Number(b.dataset.go)); });
  });
  runEl.querySelector("[data-close]").addEventListener("click", function(){ runEl.close(); });
  runEl.scrollTop = 0;
  runEl.querySelector(".run-body").focus();
}

/* Measured against the clock, so a locked phone does not stretch the wait. */
function runClock(sec){
  var ring = runEl.querySelector(".run-ring"), ends = Date.now() + sec * 1000;
  function paint(){
    var left = Math.max(0, Math.ceil((ends - Date.now()) / 1000));
    ring.style.setProperty("--left", left / sec * 100 + "%");
    ring.textContent = left ? Math.floor(left / 60) + ":" + String(left % 60).padStart(2, "0") : "Ready";
    if(!left){
      clearInterval(Run.iv);
      try{ if(navigator.vibrate) navigator.vibrate([120, 60, 120]); }catch(e){}
    }
  }
  Run.iv = setInterval(paint, 250);
  paint();
}

/* Philipp's PM is a fixed base where step 03 is a slot. Fill the slot with
   whichever active the current phase puts on this weekday. A rest night drops
   the slot entirely rather than leaving a hole. */
function currentPhase(r){
  var want = phaseOverride(r) || r.currentPhase;
  var found = r.phases.filter(function(p){ return p.id === want; })[0];
  return found || r.phases[r.phases.length - 1];
}

function phaseOverride(r){
  try { return localStorage.getItem("hub.phase." + person()); } catch(e){ return null; }
}

function buildPhasedPM(r){
  if(!r.pm || !r.phases) return null;
  var phase = currentPhase(r);
  var entry = phase.schedule.filter(function(e){ return e.day === state.day; })[0];
  var key = entry && entry.active;
  var active = key && r.actives[key];

  var out = [];
  r.pm.steps.forEach(function(s){
    if(!s.activeSlot){ out.push(s); return; }
    if(!active) return;                       // rest night: no step 03 at all
    /* Every other row reads function / product / how. This one used to put
       the product name where the function belongs, so step 03 was the only
       step in the routine you had to read differently. The data already
       carries the right title — "Active of the night" — it was being
       discarded. */
    out.push({
      step: s.step,
      product: active.name + (active.optional ? " · optional" : ""),
      how: active.how,
      isActive: true,
      isOptional: !!active.optional
    });
  });
  return out;
}

/* One line by default. The strip and its explanation only matter when you are
   deciding whether to move phase — roughly every four weeks — so they do not
   get to push the routine below the fold every day. */
function phaseHTML(r){
  var cur = currentPhase(r);
  var open = phasePanelOpen;
  var strip = open
    ? '<div class="phases" id="phases" role="group" aria-label="Protocol phase">' +
        r.phases.map(function(p){
          return '<button type="button" class="phase" data-phase="' + esc(p.id) + '"' +
            ' aria-pressed="' + (p.id === cur.id) + '">' + esc(p.label) +
            '<small>' + esc(p.subtitle) + '</small></button>';
        }).join("") + '</div>' +
        '<div class="phase-note">' + esc(cur.note) + '</div>'
    : '';
  return '<div class="phase-bar">' +
      '<button type="button" class="phase-toggle" id="phaseToggle" aria-expanded="' + open + '">' +
        '<span class="pl">Phase</span><b>' + esc(cur.label) + '</b>' +
        '<span class="chev" aria-hidden="true"></span>' +
      '</button>' +
    '</div>' + strip;
}

function ruleHTML(rule){
  return '<div class="rule' + (rule.critical ? ' critical' : '') + '">' +
    '<div class="rt">' + (rule.critical ? '&#9888; ' : '') + esc(rule.title) + '</div>' +
    '<p>' + esc(rule.short || rule.rule) + '</p></div>';
}

/* One step: name and product, the instruction behind a tap. It stays open
   where it is the step itself (waiting, no product) or where doing it wrong
   irritates (tonight's active). Eunice's steps are single strings; whatever
   follows the name becomes the small line. */
function stepHTML(s, open){
  if(typeof s === "string"){
    var m = /^(.+?)(?: \\(| — |, )(.+)$/.exec(s);
    return '<div class="t">' + esc(m ? m[1] : s) + '</div>' +
      (m ? '<div class="p">' + esc(m[2].replace(")", "")) + '</div>' : '');
  }
  var head = '<div class="t' + (s.isActive ? ' active-step' : '') + '">' + esc(s.step) + '</div>' +
    (s.product ? '<div class="p">' + esc(s.product) + '</div>' : '');
  var how = s.how ? '<div class="h">' + esc(s.how) + '</div>' : '';
  return how && s.product && !s.isActive && open !== true
    ? '<details class="how"><summary><span>' + head + '</span></summary>' + how + '</details>' : head + how;
}

function renderStage(){
  var r = routine();
  var stage = document.getElementById("stage");
  var seasonEl = document.getElementById("season");
  var isToday = state.day === todayKey();
  var when = isToday ? "Today" : DAY_LONG[state.day];
  /* Ticks only exist for today; another weekday is planning, not doing. */
  ticks = loadTicks();
  function list(part, steps, render){
    return isToday ? tickList(part, steps, render) : stepList(steps, render, stepIcon);
  }

  /* Nothing recorded for this person yet — say so, don't show the other one's. */
  if(!r || (!r.am && !r.seasons)){
    seasonEl.innerHTML = "";
    stage.innerHTML = '<div class="card"><div class="empty">' +
      'No routine recorded for ' + esc(PW.PEOPLE[person()].name) + ' yet.' +
      '</div></div>';
    return;
  }

  var season = seasonFor(r);
  var am, pmSteps = null, pmFocus = null;

  if(season){
    seasonEl.innerHTML = '<div class="season">' + esc(season.data.months) +
      ' &middot; <b>' + esc(season.key) + '</b></div>';
    am = season.data.am;
    var ev = season.data.pmWeekly.filter(function(e){ return e.day === state.day; })[0];
    if(ev){ pmSteps = ev.steps; pmFocus = ev.focus; }
  } else {
    am = r.am;
    seasonEl.innerHTML = r.phases ? phaseHTML(r) : "";
    pmSteps = buildPhasedPM(r);
  }

  /* Morning */
  var amBody = am && am.steps && am.steps.length
    ? list("am", am.steps, stepHTML)
    : '<div class="empty">No morning routine recorded.</div>';

  var amExtra = "";
  if(am && am.weeklyExtra && state.day === "Fri"){
    amExtra = '<div class="rule"><div class="rt">Friday only</div><p>' +
      esc(am.weeklyExtra) + '</p></div>';
  }

  var morning = '<div class="card"><div class="card-head">' +
    '<span class="k">Morning</span>' +
    (am && am.durationMin ? '<span class="meta">' + esc(am.durationMin) + ' min</span>' : '') +
    '</div>' + amBody + '</div>' + amExtra;

  /* Evening — both models render as numbered steps. */
  var evening;
  if(pmSteps && pmSteps.length){
    var restNight = r.phases && !pmSteps.some(function(s){ return s.isActive; });
    evening = '<div class="card"><div class="card-head">' +
      '<span class="k">' + (isToday ? 'Tonight' : esc(DAY_LONG[state.day]) + ' evening') + '</span>' +
      (r.pm && r.pm.durationMin ? '<span class="meta">' + esc(r.pm.durationMin) + ' min</span>' : '') +
      (pmFocus ? '<span class="focus">' + esc(pmFocus) + '</span>' : '') +
      (restNight ? '<span class="focus">Rest night — no active</span>' : '') +
      '</div>' +
      list("pm", pmSteps, stepHTML) + '</div>';
  } else {
    evening = '<div class="card"><div class="card-head"><span class="k">' +
      (isToday ? 'Tonight' : esc(DAY_LONG[state.day]) + ' evening') +
      '</span></div><div class="empty">No evening routine recorded.</div></div>';
  }
  /* Inline only what you need to see before touching anything: rules tied to
     this specific day, plus the critical ones. The always-on advisory rules
     live in the disclosure below, so nothing appears twice. */
  var dayRules = (r.safetyRules || []).filter(function(rule){
    // A rule scoped to particular days shows on those days only — even a
    // critical one, or the MFU boundaries would shout on all seven.
    if(rule.appliesTo) return rule.appliesTo.indexOf(state.day.toLowerCase()) !== -1;
    return rule.critical;
  }).map(ruleHTML).join("");

  /* Everything else, behind a tap */
  var details = "";
  var allRules = (r.applicationRule ? [{ title:"How to apply", rule:r.applicationRule }] : [])
    .concat(r.safetyRules || []);
  if(allRules.length){
    details += '<details><summary>All rules (' + allRules.length + ')</summary><div class="dl">' +
      allRules.map(function(x){
        return '<div><div class="dk">' + esc(x.title) + '</div><div class="dv">' + esc(x.rule) + '</div></div>';
      }).join("") + '</div></details>';
  }
  if(r.coreProducts){
    var rows = "";
    for(var k in r.coreProducts){
      rows += '<div><div class="dk">' + esc(humanizeLabel(k)) + '</div><div class="dv">' + esc(r.coreProducts[k]) + '</div></div>';
    }
    details += '<details><summary>Products</summary><div class="dl">' + rows + '</div></details>';
  }
  if(r.concerns && r.concerns.length || r.timeline || r.skinType){
    var b = "";
    if(r.skinType) b += '<div><div class="dk">Skin</div><div class="dv">' + esc(r.skinType) + '</div></div>';
    if(r.concerns && r.concerns.length)
      b += '<div><div class="dk">Focus</div><div class="dv">' + esc(r.concerns.join(" · ")) + '</div></div>';
    if(r.timeline) b += '<div><div class="dk">Timeline</div><div class="dv">' + esc(r.timeline) + '</div></div>';
    details += '<details><summary>Background</summary><div class="dl">' + b + '</div></details>';
  }
  if(r.seasons){
    var seasonRows = "";
    for(var sk in r.seasons){
      seasonRows += '<div><div class="dk">' + esc(sk) + ' &middot; ' + esc(r.seasons[sk].months) +
        '</div><div class="dv">' + esc(r.seasons[sk].goal) + '</div></div>';
    }
    details += '<details><summary>The four seasons</summary><div class="dl">' + seasonRows + '</div></details>';
  }

  /* Weekly check — the devices that are easy to skip on a bad Saturday and
     then forget about entirely, since nothing else on the page would tell
     you. Only rendered when the person actually has any (Eunice today). */
  var weekly = "";
  /* A device that is one of today's steps is logged by ticking that step. */
  var todays = pmSteps || [];
  if(season && !isToday){
    var tev = season.data.pmWeekly.filter(function(e){ return e.day === todayKey(); })[0];
    todays = tev ? tev.steps : [];
  }
  var loose = (r.weeklyTreatments || []).filter(function(t){
    return !todays.some(function(s){ return isTreatment(t, s); });
  });
  if(loose.length){
    weekly = '<div class="card"><div class="card-head">' +
      '<span class="k">Weekly check</span></div>' +
      loose.map(function(t){
        var d = dueState(t);
        return '<div class="schedrow">' +
          '<div class="sr-name">' + esc(t.title) + '</div>' +
          '<div class="sr-cadence">' + esc(t.cadence) + '</div>' +
          '<div class="sr-state ' + d.state + '">' + esc(d.label) + '</div>' +
          (d.state === "done"
            ? '<button type="button" class="sr-btn undone" data-undone="' + esc(t.id) + '">Undo</button>'
            : '<button type="button" class="sr-btn dobtn" data-done="' + esc(t.id) + '">Done</button>') +
        '</div>';
      }).join("") +
    '</div>';
  }

  /* After 18:00 the evening is what you need first — and the other routine
     folds away rather than merely moving below. Standing at the sink at 22:00
     you should not scroll 700 px of this morning to reach tonight's step one.
     Browsing another day is planning rather than doing, so both stay open. */
  function folded(label, count, html){
    return '<details class="other-routine"><summary>' + esc(label) +
      (count ? '<span class="n">' + count + ' steps</span>' : '') +
      '</summary>' + html + '</details>';
  }

  var amCount = (am && am.steps) ? am.steps.length : 0;
  var pmCount = pmSteps ? pmSteps.length : 0;
  var eveningFirst = new Date().getHours() >= 18 && isToday;

  var body;
  if(!isToday){
    body = morning + evening;
  }else if(eveningFirst){
    body = evening + folded("Morning", amCount, morning);
  }else{
    body = morning + folded("Tonight", pmCount, evening);
  }
  stage.innerHTML = body + weekly + dayRules + details;

  stage.querySelectorAll("[data-tick]").forEach(function(b){
    b.addEventListener("click", function(){
      var on = b.getAttribute("aria-pressed") !== "true";
      b.setAttribute("aria-pressed", String(on));
      if(on) ticks[b.dataset.tick] = true; else delete ticks[b.dataset.tick];
      saveTicks(ticks);
      (routine().weeklyTreatments || []).forEach(function(t){
        if(isTreatment(t, b.dataset.tick.split("|")[1])){ if(on) markDone(t.id); else clearDone(t.id); }
      });
      paintAllDone(b.closest(".card"));
    });
  });
  stage.querySelectorAll(".card").forEach(paintAllDone);
  stage.querySelectorAll("[data-run]").forEach(function(b){
    b.addEventListener("click", function(){ startRun(b.dataset.run); });
  });

  document.querySelectorAll("[data-done]").forEach(function(b){
    b.addEventListener("click", function(){ markDone(b.dataset.done); renderStage(); });
  });
  document.querySelectorAll("[data-undone]").forEach(function(b){
    b.addEventListener("click", function(){ clearDone(b.dataset.undone); renderStage(); });
  });

  /* Phase strip lives above the stage, so wire it after each render. */
  var toggle = document.getElementById("phaseToggle");
  if(toggle){
    toggle.addEventListener("click", function(){
      phasePanelOpen = !phasePanelOpen;
      renderStage();
    });
  }
  var ph = document.getElementById("phases");
  if(ph){
    ph.querySelectorAll("[data-phase]").forEach(function(b){
      b.addEventListener("click", function(){
        try { localStorage.setItem("hub.phase." + person(), b.getAttribute("data-phase")); }catch(e){}
        phasePanelOpen = false;
        renderStage();
      });
    });
  }
}

PW.mountRail();
PW.mountSwitcher(document.getElementById("switcher"));
PW.mountTabs("skincare", "../");
window.addEventListener("pw:person", renderStage);

renderDays();
renderStage();

/* From the Home card: #am or #pm. Dropped from the address at once, so a
   reload or the back gesture lands on the list. */
var wanted = document.querySelector('[data-run="' + location.hash.slice(1).replace(/[^a-z]/g, "") + '"]');
if(location.hash) history.replaceState(null, "", location.pathname);
if(wanted && !wanted.hidden) startRun(wanted.dataset.run);
</script>

</body>
</html>
"""


HAIR_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>Hair · Pairwell</title>
<meta name="theme-color" content="#0B1220">
<link rel="stylesheet" href="../app.css?v=__CSSV__">
<style>
  :root{ --accent:var(--hair); }
__CSS__
  .both{
    display:inline-flex;align-items:center;gap:7px;
    font-size:13px;color:var(--muted);
    background:var(--surface-2);border:1px solid var(--line);
    border-radius:9px;padding:7px 12px;margin-bottom:14px;
  }
  .both b{color:var(--text);font-weight:600}
  .card.other{opacity:.5}

  .card.today{border-color:var(--hair)}
  .card.today ol.steps .t.treat-step{color:var(--hair)}
  .todaydone{display:flex;flex-wrap:wrap;gap:8px;padding:12px 18px 14px;border-top:1px solid var(--line)}
  .todaydone .dobtn{margin-left:0;flex:1 1 auto}
  /* "What kind of wash is it?" — the choice is made by the person at the sink,
     not inferred from a log they may never have filled in. */
  .washbox{padding:14px 18px 6px;border-bottom:1px solid var(--line)}
  .washlabel{font-family:var(--f-data);font-size:13px;
    color:var(--muted2);margin-bottom:8px}
  .washbox .phases{margin-bottom:8px}
  .washbox .phase{font-size:15px;padding:8px 4px}
  .washbox .phase small{line-height:1.35}
  .washhint{font-family:var(--f-read);font-size:15px;line-height:1.55;
    color:var(--muted);margin:2px 0 10px}
  .steptag{display:inline-block;margin-left:8px;padding:2px 8px;border-radius:8px;
    border:1px solid var(--hair);color:var(--hair);vertical-align:2px;
    font-family:var(--f-data);font-size:13px;font-weight:600;letter-spacing:.04em}
  .todaybody{padding:14px 18px;display:flex;flex-direction:column;gap:8px}
  .tline{font-size:15.5px;line-height:1.45;color:var(--muted)}
  .tline b{color:var(--text);font-weight:600}
  .tline.due b{color:var(--hair)}
  .tline.ok{color:var(--muted2)}

  .duebar{
    display:flex;align-items:center;gap:12px;flex-wrap:wrap;
    padding:11px 18px;border-bottom:1px solid var(--line);background:var(--surface-2);
  }
  .duepill{
    font-family:var(--f-data);font-size:13px;font-weight:600;
    letter-spacing:.04em;color:var(--muted);
  }
  /* Accent as ink on the page ground — the pairing that holds in both themes. */
  .duepill.due,.duepill.late{color:var(--hair)}
  .duepill.late{font-weight:700}
  .duepill.done{color:var(--ok,var(--muted))}
  .dobtn,.undone{
    margin-left:auto;min-height:var(--tap);padding:0 16px;border-radius:11px;
    font-family:inherit;font-size:14px;font-weight:600;cursor:pointer;
  }
  .dobtn{background:var(--hair);border:1px solid var(--hair);color:var(--bg)}
  .undone{background:none;border:1px solid var(--line);color:var(--muted)}
  .dobtn:focus-visible,.undone:focus-visible{outline:2px solid var(--hair);outline-offset:2px}
  .inline-caution{
    padding:11px 18px 14px;font-family:var(--f-read);font-size:15px;line-height:1.55;
    color:var(--muted2);border-top:1px solid var(--line);
  }
</style>
</head>
<body>

<div class="pw-bar">
  <a class="pw-back" href="../"><svg viewBox="0 0 24 24"><path d="m15 5-7 7 7 7"/></svg> Hub</a>
  <div id="switcher"></div>
</div>

<h1>Hair</h1>
<p class="sub" id="sub"></p>

<div class="both">One protocol &middot; <b>both of you</b></div>
<div id="stage"></div>

<script src="../app.js?v=__JSV__"></script>
<script>
__JSHEAD__

function person(){ return PW.get(); }

/* ---- when was it last done -------------------------------------------
   Not a log: exactly one date per treatment per person. That is the whole
   difference between a page that states "weekly" and a page that can tell
   you whether today is the day. Per person, because they shower separately
   even where the protocol is shared. */

function doneKey(id){ return "hub.hair.done." + id + "." + PW.person().code; }

function today0(){ var d = new Date(); d.setHours(0,0,0,0); return d; }

function lastDone(id){
  try{
    var v = localStorage.getItem(doneKey(id));
    if(!v) return null;
    var d = new Date(v + "T00:00:00");
    return isNaN(d) ? null : d;
  }catch(e){ return null; }
}

function markDone(id){
  var d = today0();
  var iso = d.getFullYear() + "-" +
            String(d.getMonth()+1).padStart(2,"0") + "-" +
            String(d.getDate()).padStart(2,"0");
  try{ localStorage.setItem(doneKey(id), iso); }catch(e){}
}
function clearDone(id){ try{ localStorage.removeItem(doneKey(id)); }catch(e){} }

/* Returns {state, days, label} where state is one of
   unknown | done | soon | due | late. */
function dueState(t){
  var last = lastDone(t.id);
  if(!last) return { state:"unknown", days:null, label:"Never logged" };
  var days = Math.round((today0() - last) / 86400000);
  if(days === 0) return { state:"done", days:0, label:"Done today" };

  var due = t.everyDays || 7;
  var late = t.everyDaysMax || due;
  if(days >= late && late > due) return { state:"late", days:days, label:days + " days ago — overdue" };
  if(days > due && late === due) return { state:"late", days:days, label:days + " days ago — overdue" };
  if(days >= due) return { state:"due", days:days, label:"Due — " + days + " days ago" };
  var left = due - days;
  return { state:"soon", days:days, label:"In " + left + " day" + (left === 1 ? "" : "s") };
}

/* Today's wash as ONE sequence, for the wash you say you are doing.

   This used to be inferred from "what is due", and with nothing logged yet
   everything is due: the card opened on chelating plus the mask, and the
   citric rinse was quietly dropped as "covered" — so the person who came
   to find out where citric goes could not find it anywhere. The person at
   the sink knows what kind of wash it is; the log only suggests a default.

   Chelating REPLACES the shampoo and also does the citric rinse's job, so
   choosing it leaves citric out. The mask is Eunice's and goes before the
   citric rinse. Order comes from afterStep / replacesStep / rank. */
var wash = { type: null, mask: null };
var curType = "normal", curMask = false;

function treatById(id){
  return R.hair.scheduled.filter(function(t){ return t.id === id; })[0];
}
/* Only a logged date can make something "due" for the default; never-logged
   is not evidence that today is the day. */
function loggedDue(t){
  var s = dueState(t).state;
  return s === "due" || s === "late";
}
function defaultType(){
  if(loggedDue(treatById("chelating"))) return "chelating";
  if(loggedDue(treatById("citric-rinse"))) return "citric";
  return "normal";
}
function defaultMask(who){
  return who === "eunice" && loggedDue(treatById("deep-mask"));
}

function buildSequence(who, type, mask){
  var h = R.hair;
  var chosen = [];
  if(type === "chelating") chosen.push("chelating");
  if(type === "citric") chosen.push("citric-rinse");
  if(mask && who === "eunice") chosen.push("deep-mask");
  var due = chosen.map(treatById)
    .sort(function(a, b){ return (a.rank || 0) - (b.rank || 0); });

  var out = [];
  h.everyShower.steps.forEach(function(s, i){
    var n = i + 1;
    var replacing = due.filter(function(t){ return t.replacesStep === n; })[0];
    if(replacing){
      out.push({ step: replacing.title, how: replacing.recipe + " " + replacing.order,
                 treat: replacing });
    }else{
      out.push({ step: s.step, how: s.how, extra: s.perPerson && s.perPerson[who] });
    }
    due.filter(function(t){ return t.afterStep === n; }).forEach(function(t){
      out.push({ step: t.title, how: t.recipe + (t.inSequence ? " " + t.inSequence : ""), treat: t });
    });
  });
  return { steps: out, due: due };
}

function stateWord(t){
  var s = dueState(t);
  if(s.state === "done") return "done today";
  if(s.state === "due" || s.state === "late") return "due";
  if(s.state === "soon") return s.label.toLowerCase();
  return "not logged";
}

function washHint(type, mask){
  var t = {
    normal:   "The four basic steps, nothing extra.",
    citric:   "The citric rinse goes after you have rinsed the shampoo out, and before you towel off.",
    chelating:"The chelating shampoo takes the place of your regular shampoo, and only every 2–3 weeks. It does not replace the weekly citric rinse — that keeps its own clock, it just never shares a wash with this one."
  }[type];
  var ch = dueState(treatById("chelating"));
  if(type === "chelating" && ch.state === "soon"){
    t += " Last done " + ch.days + " days ago — too soon. Weekly dries the scalp and brings flakes back.";
  }
  if(mask){
    t += type === "chelating"
      ? " Then the mask, then leave-in."
      : " The mask goes before the citric rinse, never after." ;
  }
  return t;
}

/* "wash plus X and Y" read badly, and it was wrong about chelating, which
   replaces the shampoo rather than joining it. */
function listWords(a){
  if(a.length <= 1) return a[0] || "";
  return a.slice(0, -1).join(", ") + " and " + a[a.length - 1];
}
function showerSummary(seq){
  if(!seq.due.length) return "A normal wash — nothing extra";
  var swap = seq.due.filter(function(t){ return t.replacesStep; });
  var add  = seq.due.filter(function(t){ return !t.replacesStep; });
  var addWords = add.length
    ? "plus " + listWords(add.map(function(t){ return t.title.toLowerCase(); }))
    : "";
  if(swap.length){
    var swapWords = listWords(swap.map(function(t){ return t.title.toLowerCase(); }));
    var head = swapWords.charAt(0).toUpperCase() + swapWords.slice(1) +
               " instead of the usual shampoo";
    return addWords ? head + ", " + addWords : head;
  }
  return "A normal wash" + (addWords ? " " + addWords : "");
}

function renderStage(){
  var h = R.hair;
  var who = person();
  var stage = document.getElementById("stage");
  /* The reasoning is real but it is not what you came for; it now opens under
     "Why this protocol" instead of above the first step. */
  document.getElementById("sub").textContent =
    "Sulfate-free, conditioned, and rinsed clear of hard water.";

  /* Scheduled treatments. Ones that belong to the other person are shown
     greyed rather than hidden, so nobody wonders where they went. */
  /* One compact schedule instead of three full cards.

     Those cards each carried their own prose "order" sentence, and the citric
     one read "Shampoo → rinse → pour the citric solution → leave-in as normal"
     — with no mask in it anywhere. Follow that card and the mask has nowhere
     to go but after the citric rinse, which is exactly the wrong way round and
     exactly what happened. Three statements of order on one page, only one of
     them complete.

     Order now lives in ONE place: the sequence above. This says when, not how. */
  var sched =
    '<div class="card"><div class="card-head">' +
      '<span class="k">Schedule</span>' +
      '<span class="meta">' + esc(PW.PEOPLE[who].name) + '</span></div>' +
    h.scheduled.map(function(t){
      var mine = t.who === "both" || t.who === who;
      var d = mine ? dueState(t) : null;
      return '<div class="schedrow' + (mine ? '' : ' other') + '">' +
        '<div class="sr-name">' + esc(t.title) +
          (t.who === "both" ? '' : ' <span class="sr-who">' +
            esc(PW.PEOPLE[t.who].name) + ' only</span>') + '</div>' +
        '<div class="sr-cadence">' + esc(t.cadence) + '</div>' +
        (mine
          ? '<div class="sr-state ' + d.state + '">' + esc(d.label) + '</div>' +
            (d.state === "done"
              ? '<button type="button" class="sr-btn undone" data-undone="' + esc(t.id) + '">Undo</button>'
              : '<button type="button" class="sr-btn dobtn" data-done="' + esc(t.id) + '">Done</button>')
          : '<div class="sr-state"></div><div></div>') +
      '</div>';
    }).join("") +
    /* The detail each treatment needs on its own — what to mix, what too much
       looks like — without restating the order the sequence already owns. */
    '<details><summary>What each one is, and when to ease off</summary><div class="dl">' +
      h.scheduled.map(function(t){
        return '<div><div class="dk">' + esc(t.title) + '</div><div class="dv">' +
          esc(t.recipe) +
          (t.caution ? ' <em>' + esc(t.caution) + '</em>' : '') +
          '</div></div>';
      }).join("") +
    '</div></details></div>';

  /* Lead with the answer to the question the page exists to answer: what do
     I do at the sink today, in what order. The wash type is a choice with a
     suggested default, so the citric rinse is always one tap away. */
  curType = wash.type || defaultType();
  curMask = wash.mask === null ? defaultMask(who) : wash.mask;
  var seq = buildSequence(who, curType, curMask);

  var kinds = [
    { id: "normal",    label: "Normal",      t: null },
    { id: "citric",    label: "Citric rinse", t: treatById("citric-rinse") },
    { id: "chelating", label: "Chelating",    t: treatById("chelating") }
  ];
  var picker = '<div class="washlabel">What kind of wash today?</div>' +
    '<div class="phases" role="group" aria-label="Kind of wash">' +
    kinds.map(function(k){
      return '<button type="button" class="phase" data-wash="' + k.id + '"' +
        ' aria-pressed="' + (curType === k.id) + '">' + esc(k.label) +
        '<small>' + (k.t ? esc(k.t.cadence.toLowerCase()) + '<br>' + esc(stateWord(k.t))
                         : 'every wash') + '</small></button>';
    }).join("") + '</div>';

  var maskT = treatById("deep-mask");
  var maskBtn = who === "eunice"
    ? '<div class="phases"><button type="button" class="phase" data-mask="1"' +
      ' aria-pressed="' + curMask + '">' + (curMask ? 'Deep mask: on' : 'Add deep mask') +
      '<small>' + esc(maskT.cadence.toLowerCase()) + ' &middot; ' +
      esc(stateWord(maskT)) + '</small></button></div>'
    : '';

  var todayCard =
    '<div class="card today"><div class="card-head">' +
      '<span class="k">Today, in order</span>' +
      '<span class="meta">' + esc(PW.PEOPLE[who].name) + '</span>' +
      '<span class="focus">' + esc(showerSummary(seq)) + '</span>' +
    '</div>' +
    '<div class="washbox">' + picker + maskBtn +
      '<p class="washhint">' + esc(washHint(curType, curMask)) + '</p></div>' +
    stepList(seq.steps, function(x){
      return '<div class="t' + (x.treat ? ' treat-step' : '') + '">' + esc(x.step) +
               (x.treat ? '<span class="steptag">' + esc(x.treat.cadence) + '</span>' : '') +
             '</div>' +
             (x.how ? '<div class="h">' + esc(x.how) + '</div>' : '') +
             (x.extra ? '<div class="p"><strong>' + esc(PW.PEOPLE[who].name) +
                        '</strong> &middot; ' + esc(x.extra) + '</div>' : '');
    }) +
    (seq.due.length
      ? '<div class="todaydone">' + seq.due.map(function(t){
          return '<button type="button" class="dobtn" data-done="' + esc(t.id) + '">' +
                 esc(t.title) + ' done</button>';
        }).join("") + '</div>'
      : '') +
    '</div>';

  var note = h.individualNotes[who];
  var personal = note
    ? '<div class="rule"><div class="rt">Note for ' + esc(PW.PEOPLE[who].name) + '</div><p>' +
      esc(note) + '</p></div>' : "";

  /* Detail behind a tap */
  /* Every buy row is the same card — an eyebrow, then the bold product name
     with its shop and price, then the note. Ranked options and lone products
     differ only in what the eyebrow says, so the whole list reads as one list
     instead of flipping grammar halfway down: the leave-in and towel used to
     put the product NAME in the tiny eyebrow slot and the price in the body,
     the exact inverse of the shampoo cards above them. */
  var PROD_CAT = { shampoo:"Shampoo", leaveIn:"Leave-in", towel:"Towel",
    citricAcid:"Citric acid", chelator:"Chelating shampoo", mask:"Deep mask",
    testStrips:"Test strips" };

  function buyCard(eyebrow, name, where, price, note, inci){
    /* Separator is the raw middle-dot, not the &middot; entity: this string
       goes through esc(), which would turn the entity's & into &amp; and
       print "&middot;" verbatim. The data already uses the raw · anyway. */
    var meta = [where, price].filter(Boolean).join(" · ");
    return '<div><div class="dk">' + esc(eyebrow) + '</div>' +
      '<div class="dv"><strong>' + esc(name) + '</strong>' +
      (meta ? ' · ' + esc(meta) : '') +
      (note ? '<br>' + esc(note) : '') +
      (inci ? '<br>' + esc(inci) : '') + '</div></div>';
  }

  function productBlock(k){
    var p = h.products[k];
    if(!p) return "";
    var cat = PROD_CAT[k] || k;
    if(p.options){
      /* The category and its shared note, then one card per option. */
      return (p._note
          ? '<div><div class="dk">' + esc(cat) + '</div><div class="dv">' + esc(p._note) + '</div></div>'
          : '') +
        p.options.map(function(o){
          return buyCard(o.rank, o.name, o.where, o.price, o.note, o.inci);
        }).join("");
    }
    return buyCard(cat, p.name, p.where, p.price, p.note, p.inci);
  }

  var productList = ["shampoo","leaveIn","towel","citricAcid","chelator","mask","testStrips"]
    .map(productBlock).join("");

  var packages = h.rollout.packages.map(function(p){
    return '<div><div class="dk">' + esc(p.id) + ' &middot; ' + esc(p.title) + ' &middot; ' + esc(p.cost) + '</div>' +
      '<div class="dv"><strong>' + esc(p.when) + '</strong><br>' +
      p.items.map(function(i){ return '&bull; ' + esc(i); }).join('<br>') +
      '<br><em>' + esc(p.note) + '</em></div></div>';
  }).join("");

  var tracking = h.tracking.map(function(t){
    return '<div><div class="dk">' + esc(t.what) + '</div><div class="dv">' + esc(t.how) + '</div></div>';
  }).join("");

  var details =
    '<details><summary>Products &amp; where to buy</summary><div class="dl">' +
      productList + '</div></details>' +
    '<details><summary>Rollout plan</summary><div class="dl">' +
      '<div><div class="dk">Golden rule</div><div class="dv">' + esc(h.rollout.goldenRule) + '</div></div>' +
      packages + '</div></details>' +
    '<details><summary>What to track</summary><div class="dl">' + tracking + '</div></details>' +
    '<details><summary>Why this protocol</summary><div class="dl">' +
      /* Moved down from the top of the page, where forty-four words on
         sulfates stood between arriving and the first instruction. */
      '<div><div class="dk">The problem</div><div class="dv">' + esc(h.context.why) + '</div></div>' +
      '<div><div class="dk">Water</div><div class="dv">' + esc(h.context.waterHardness) + '</div></div>' +
      '<div><div class="dk">Verify</div><div class="dv">' + esc(h.context.verify) + '</div></div>' +
    '</div></details>';

  stage.innerHTML = todayCard + sched + personal + details;
  wireDoneButtons();
}

function wireDoneButtons(){
  document.querySelectorAll("[data-wash]").forEach(function(b){
    b.addEventListener("click", function(){ wash.type = b.dataset.wash; renderStage(); });
  });
  document.querySelectorAll("[data-mask]").forEach(function(b){
    b.addEventListener("click", function(){ wash.mask = !curMask; renderStage(); });
  });
  document.querySelectorAll("[data-done]").forEach(function(b){
    b.addEventListener("click", function(){
      wash.type = curType; wash.mask = curMask;
      markDone(b.dataset.done); renderStage();
    });
  });
  document.querySelectorAll("[data-undone]").forEach(function(b){
    b.addEventListener("click", function(){ clearDone(b.dataset.undone); renderStage(); });
  });
}

PW.mountRail();
PW.mountSwitcher(document.getElementById("switcher"));
/* This page shipped without a tab bar, so the only way off it was the back
   link at the top — which scrolls away. */
PW.mountTabs("hair", "../");
window.addEventListener("pw:person", function(){ wash = { type: null, mask: null }; renderStage(); });

renderStage();
</script>

</body>
</html>
"""


def build(template, out_path):
    html = template.replace("__CSS__", SHARED_CSS)
    html = html.replace("__ICONS__", json.dumps(icon_set("skin")))
    html = html.replace("__JSHEAD__", SHARED_JS_HEAD)
    html = html.replace("__DATA__", data_json)\
        .replace("__CSSV__", ASSET_V["css"]).replace("__JSV__", ASSET_V["js"])
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html)
    print("written %-32s %6d bytes" % (os.path.basename(os.path.dirname(out_path)) + "/index.html", len(html)))


build(SKIN_HTML, OUT_SKIN)
build(HAIR_HTML, OUT_HAIR)
