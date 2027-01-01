"""Build hub/index.html — the Today screen.

Replaces the four-tile launcher. Every input already existed and none of it was
being used: weeklyRhythm knows what today's training is, the seasonal plans and
pmWeeklyPlan know tonight's routine, am.steps knows the morning, profiles.json
knows the targets, and the session durations recovered from the workout source
supply the "~50 min".

Resolution order matters: person, then weekday, then — for Eunice — season, then
— for Philipp — protocol phase. The page shows one day for one person and
nothing else.
"""

import hashlib
import json
import os

BASE = os.path.dirname(__file__)
OUT = os.path.join(BASE, "..", "hub", "index.html")

def load(name):
    return json.load(open(os.path.join(BASE, "..", "data", name), encoding="utf-8"))

def strip_body(profiles):
    """Body composition is for the scripts, not for the pages.

    The site is public. No page needs a bodyweight to render, so none of them
    gets one — this keeps profiles.json usable by check_targets.py without
    putting anyone's weight and body fat on a URL anybody can open.
    """
    import copy
    out = copy.deepcopy(profiles)
    for person in out.get("people", {}).values():
        person.pop("body", None)
    out.pop("_bodyNote", None)
    return out

def strip_buildonly(kitchen):
    """topUps is for adapt_recipe.py, not for the browser.

    Same reasoning as shipping only foodNames: the page renders none of it,
    so it has no business being inlined into every phone that opens Kitchen.
    """
    import copy
    out = copy.deepcopy(kitchen)
    out.pop("topUps", None)
    return out


def meal_titles():
    """id -> title, and nothing else.

    The hub needs to name the dishes already picked in Kitchen, which lives in
    localStorage as ids. Inlining all of recipes.json to resolve three strings
    would put every ingredient and method on the Today screen; this ships the
    two hundred bytes the card actually renders.
    """
    return {r["id"]: r["title"] for r in load("recipes.json")["recipes"]}


data = {
    "profiles": strip_body(load("profiles.json")),
    "training": load("training.json"),
    "routines": load("routines.json"),
    "kitchen": strip_buildonly(load("kitchen.json")),
    "mealTitles": meal_titles(),
}
data_json = json.dumps(data, ensure_ascii=False)


def _digest(rel):
    p = os.path.join(BASE, "..", "hub", rel)
    import hashlib as _h
    return _h.sha1(open(p, "rb").read()).hexdigest()[:8]

ASSET_V = {"css": _digest("app.css"), "js": _digest("app.js")}

HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>Pairwell</title>
<meta name="theme-color" content="#0B1220">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<meta name="apple-mobile-web-app-title" content="Pairwell">
<link rel="manifest" href="manifest.json">
<link rel="apple-touch-icon" href="icons/icon-192.png">
<link rel="stylesheet" href="app.css?v=__CSSV__">
<style>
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

  header{margin-bottom:18px}
  h1{font-size:30px;line-height:1.15;font-weight:700;letter-spacing:-.025em;margin:0}
  #count{margin:5px 0 16px;font-size:15px;color:var(--muted)}

  /* One filled card: the next thing. Everything else stays quiet below it. */
  .now{
    display:block;text-decoration:none;
    background:var(--accent);color:var(--bg);
    border-radius:26px;padding:22px;transition:transform .18s ease;
  }
  a.now:active{transform:scale(.99)}
  .now:focus-visible,.row:focus-visible{outline:2px solid var(--text);outline-offset:3px}
  .now .k{font-size:14px;font-weight:700}
  .now h2{font-size:28px;line-height:1.15;letter-spacing:-.02em;margin:8px 0 6px}
  .now p{margin:0;font-size:16px;line-height:1.45}
  .now .btn{
    display:block;margin-top:20px;padding:16px;border-radius:16px;
    background:var(--bg);color:var(--text);
    font-size:17px;font-weight:700;text-align:center;
  }

  h3{font-size:14px;font-weight:600;color:var(--muted);margin:26px 0 2px}
  .row{
    display:flex;align-items:center;gap:14px;min-height:60px;padding:9px 0;
    border-bottom:1px solid var(--line);text-decoration:none;color:var(--text);
  }
  .row .dot{
    flex:none;width:26px;height:26px;border-radius:50%;
    border:2px solid var(--accent);color:var(--bg);
    display:grid;place-items:center;
  }
  .row .dot svg{width:15px;height:15px;fill:none;stroke:currentColor;stroke-width:3.5;
    stroke-linecap:round;stroke-linejoin:round}
  .row.done .dot{background:var(--accent)}
  .row.rest .dot{border-style:dashed}
  .row b{display:block;font-size:16.5px;font-weight:600;line-height:1.3}
  .row small{display:block;font-size:14px;line-height:1.4;color:var(--muted);margin-top:2px}
  .row.done b,.row.rest b{color:var(--muted)}
  .row .meta{margin-left:auto;flex:none;font-size:14px;color:var(--muted)}

  .food{margin-top:18px}
  .food>summary{
    min-height:var(--tap);display:flex;align-items:center;cursor:pointer;
    list-style:none;font-size:15px;color:var(--muted);
  }
  .food>summary::-webkit-details-marker{display:none}
  .food>summary::after{content:"\\25BE";margin-left:8px}
  .food[open]>summary::after{content:"\\25B4"}
  .food>summary:focus-visible{outline:2px solid var(--food);outline-offset:2px}

  .warn{
    display:flex;gap:9px;align-items:flex-start;
    margin:14px 0 0;padding:11px 13px;
    border-radius:0 10px 10px 0;border-left:3px solid var(--warn);
    background:var(--warn-fill);
  }
  .warn .wt{
    font-family:var(--f-data);font-size:12.5px;font-weight:600;
    color:var(--warn);
  }
  .warn p{margin:4px 0 0;font-family:var(--f-read);font-size:14.5px;line-height:1.5;color:var(--text)}

  /* A declared phase, not a warning: same shape as .warn, the module accent
     instead of the alarm colour, because nothing here is wrong. */
  .phase{
    margin:14px 0 0;padding:11px 13px;
    border-radius:0 10px 10px 0;border-left:3px solid var(--food);
    background:var(--surface-2);
  }
  .phase .pt{
    font-family:var(--f-data);font-size:12.5px;font-weight:600;
    color:var(--food);
  }
  .phase p{margin:4px 0 0;font-family:var(--f-read);font-size:14.5px;
    line-height:1.5;color:var(--text)}
  .phase .pm{margin-top:6px;font-family:var(--f-data);font-size:13px;color:var(--muted2)}
  .targets{display:flex;gap:16px;flex-wrap:wrap;margin-top:8px}
  .targets div{font-family:var(--f-data);font-size:13px;color:var(--muted2);
    font-variant-numeric:tabular-nums}
  .targets b{display:block;font-size:17px;color:var(--text);font-weight:700;margin-top:2px}

  .phase details.why{margin-top:8px}
  .phase details.why summary{
    font-family:var(--f-data);font-size:13px;color:var(--muted2);
    cursor:pointer;list-style:none;min-height:var(--tap);
    display:flex;align-items:center;
  }
  .phase details.why summary::-webkit-details-marker{display:none}
  .phase details.why summary::after{content:" ▾";margin-left:4px}
  .phase details.why[open] summary::after{content:" ▴"}
  .phase details.why summary:focus-visible{outline:2px solid var(--food);outline-offset:2px}

  footer{
    margin-top:26px;font-family:var(--f-data);font-size:13px;color:var(--muted2);
    display:flex;justify-content:space-between;align-items:center;
  }
  #status.offline{color:var(--food)}

  @media (prefers-reduced-motion:reduce){
    .now{transition:none} a.now:active{transform:none}
  }
</style>
</head>
<body>

<div class="pw-bar">
  <span></span>
  <div id="switcher"></div>
</div>

<header>
  <h1 id="date">Pairwell</h1>
  <p id="count"></p>
  <div class="pw-progress" id="progress" aria-hidden="true"></div>
</header>

<main id="today"></main>

<footer>
  <span id="status">Available offline</span>
  <span id="themeslot"></span>
</footer>

<script src="app.js?v=__JSV__"></script>
<script>
const D = __DATA__;

function esc(s){
  return String(s == null ? "" : s)
    .replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;")
    .replace(/"/g,"&quot;");
}

var DAYS = ["Mon","Tue","Wed","Thu","Fri","Sat","Sun"];
function todayKey(){ return DAYS[(new Date().getDay() + 6) % 7]; }

function person(){ return PW.get(); }

/* ---- resolvers: each answers one question about today ---- */

function trainingToday(who, day){
  var rhythm = (D.training.weeklyRhythm[who] || []).filter(function(r){ return r.day === day; })[0];
  if(!rhythm) return null;
  if(rhythm.type !== "training") return { rest:true, what: rhythm.what };

  /* Preferred location first, then anywhere else. Sunday's shared session is
     defined at home and travel only — a gym-preferring person would find
     nothing there, and must never be handed a different day's session
     instead. That fallback used to show Tuesday's Push every Sunday. */
  var pref = "gym";
  try{
    var st = JSON.parse(localStorage.getItem("hub.workout." + who) || "null");
    if(st && st.loc && D.training.sessions[st.loc]) pref = st.loc;
  }catch(e){}

  var LONG = {Mon:"Monday",Tue:"Tuesday",Wed:"Wednesday",Thu:"Thursday",
              Fri:"Friday",Sat:"Saturday",Sun:"Sunday"};
  var want = LONG[day].toLowerCase();

  function findAt(loc){
    var atLoc = D.training.sessions[loc] || {};
    var pool = [];
    Object.keys(atLoc[who] || {}).forEach(function(k){ pool.push({ key:who + ":" + k, s:atLoc[who][k] }); });
    Object.keys(atLoc.shared || {}).forEach(function(k){ pool.push({ key:"shared:" + k, s:atLoc.shared[k] }); });
    return pool.filter(function(x){
      return (x.s.day||"").toLowerCase().indexOf(want) !== -1;
    })[0] || null;
  }

  var order = [pref].concat(Object.keys(D.training.sessions).filter(function(l){
    return l !== pref;
  }));
  for(var i = 0; i < order.length; i++){
    var hit = findAt(order[i]);
    if(hit) return { rest:false, session:hit.s, key:hit.key, loc:order[i],
                     elsewhere:(order[i] !== pref), what:rhythm.what };
  }

  /* A training day with no session recorded for it. Say so plainly. */
  return { rest:false, session:null, what:rhythm.what };
}

/* Hair, but only when it has something to say. Same one-date-per-treatment
   store the Hair page writes — the Hub reads it, never writes it. */
function hairDue(who){
  var sched = (D.routines.hair && D.routines.hair.scheduled) || [];
  var code = PW.PEOPLE[who].code;
  var t0 = new Date(); t0.setHours(0,0,0,0);

  return sched.filter(function(t){
    return t.who === "both" || t.who === who;
  }).map(function(t){
    var raw = null;
    try{ raw = localStorage.getItem("hub.hair.done." + t.id + "." + code); }catch(e){}
    if(!raw) return { t:t, state:"unknown", days:null };
    var d = new Date(raw + "T00:00:00");
    if(isNaN(d)) return { t:t, state:"unknown", days:null };
    var days = Math.round((t0 - d) / 86400000);
    var due = t.everyDays || 7;
    var late = t.everyDaysMax || due;
    if(days === 0) return { t:t, state:"done", days:0 };
    if(days >= late && late > due) return { t:t, state:"late", days:days };
    if(days > due && late === due) return { t:t, state:"late", days:days };
    if(days >= due) return { t:t, state:"due", days:days };
    return { t:t, state:"soon", days:days };
  }).filter(function(x){
    return x.state !== "soon";
  });
}

function seasonFor(r){
  if(!r.seasons) return null;
  var m = new Date().getMonth()+1;
  for(var k in r.seasons){
    if(r.seasons[k].monthNumbers.indexOf(m) !== -1) return r.seasons[k];
  }
  return null;
}

function skincareToday(who, day){
  var r = D.routines.skincare[who];
  if(!r) return null;
  var season = seasonFor(r);
  var out = { am:null, pmLabel:null, pmMin:null, amIds:[], pmIds:[], rules:[] };

  /* Must match the ids tickList() writes on the Skincare page. Optional steps
     do not hold a routine open there, so they do not here either. */
  function ids(part, steps){
    return steps.map(function(s){
      return part + "|" + (typeof s === "string" ? s : s.step) + "|" + ((s && s.product) || "");
    });
  }

  if(season){
    out.am = season.am;
    var ev = season.pmWeekly.filter(function(e){ return e.day === day; })[0];
    if(ev){ out.pmIds = ids("pm", ev.steps); out.pmLabel = ev.focus; }
  } else if(r.phases){
    out.am = r.am;
    var want = null;
    try{ want = localStorage.getItem("hub.phase." + who); }catch(e){}
    var phase = r.phases.filter(function(p){ return p.id === (want || r.currentPhase); })[0]
             || r.phases[r.phases.length-1];
    var entry = phase.schedule.filter(function(e){ return e.day === day; })[0];
    var act = entry && entry.active && r.actives[entry.active];
    out.pmLabel = act ? act.name : "Rest night";
    out.pmMin = r.pm.durationMin;
    out.pmIds = ids("pm", r.pm.steps.filter(function(s){
      return !s.activeSlot || (act && !act.optional);
    }).map(function(s){
      return s.activeSlot ? { step:s.step, product:act.name } : s;
    }));
  }
  if(out.am) out.amIds = ids("am", out.am.steps);

  out.rules = (r.safetyRules || []).filter(function(x){
    return x.appliesTo && x.appliesTo.indexOf(day.toLowerCase()) !== -1 && x.critical;
  });
  return out;
}

/* Ticks the other pages wrote today. Read here, never written. The workout page
   stamps its day as 2027-1-9, the skincare page with toDateString(). */
function stored(key){
  var n = new Date();
  var stamps = [n.toDateString(), n.getFullYear() + "-" + (n.getMonth()+1) + "-" + n.getDate()];
  try{
    var v = JSON.parse(localStorage.getItem(key) || "null");
    return v && stamps.indexOf(v.d) !== -1 ? v : null;
  }catch(e){ return null; }
}

function trainingDone(who, train){
  var run = stored("hub.workout.run." + who);
  if(!run || !run.setsDone || run.sess !== train.key) return false;
  return train.session.exercises.every(function(e, i){
    var n = Math.max(1, parseInt(e.sets, 10) || 1), a = run.setsDone[i] || [];
    for(var k = 0; k < n; k++) if(!a[k]) return false;
    return true;
  });
}

function skinTask(ids, ticks, title, min, label){
  var n = ids.filter(function(id){ return ticks[id]; }).length;
  /* #am / #pm opens that routine's step-by-step mode straight away. */
  return { href:"skincare/" + (ids.length ? "#" + ids[0].slice(0,2) : ""), accent:"var(--skin)", title:title, sub:label || "",
    meta:min ? min + "\\u00a0min" : ids.length + " steps",
    info:(n ? n + " of " : "") + ids.length + " steps" + (min ? " · " + min + "\\u00a0min" : ""),
    btn:n ? "Continue" : "Start", done:n === ids.length };
}

var CHECK = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20 6 9 17l-5-5"/></svg>';

function rowHTML(t){
  return '<a class="row' + (t.done ? " done" : "") + (t.rest ? " rest" : "") +
    '" href="' + t.href + '" style="--accent:' + t.accent + '">' +
    '<span class="dot">' + (t.done ? CHECK : "") + '</span>' +
    '<span><b>' + esc(t.title) + '</b>' +
    (t.sub ? '<small>' + esc(t.sub) + '</small>' : '') + '</span>' +
    '<span class="meta">' + esc(t.done ? "done" : t.meta) + '</span></a>';
}

function nowHTML(t){
  if(!t) return '<div class="now" style="--accent:var(--skin)"><div class="k">Now</div>' +
    '<h2>All done for today</h2><p>Nothing left on the list.</p></div>';
  return '<a class="now" href="' + t.href + '" style="--accent:' + t.accent + '">' +
    '<div class="k">Now</div><h2>' + esc(t.title) + '</h2>' +
    '<p>' + esc([t.sub, t.info || t.meta].filter(Boolean).join(" · ")) + '</p>' +
    '<span class="btn">' + esc(t.btn || "Start") + '</span></a>';
}

function foodHTML(prof){
  var t = prof.dailyTargets, ph = prof._phase;
  return '<details class="food"><summary>Food targets · ' + esc(t.calories) + ' kcal</summary>' +
    '<div class="targets">' +
      '<div>Protein<b>' + esc(t.proteinG) + ' g</b></div>' +
      '<div>Fibre<b>' + esc(t.fiberG) + ' g</b></div>' +
      '<div>Fat<b>' + esc(t.fatG) + ' g</b></div>' +
    '</div>' +
    /* Why the number changed: without it, the scale going up reads as failure. */
    (ph ? '<div class="phase"><div class="pt">' + esc(ph.name) + '</div>' +
      '<div class="pm">' + (ph.was == null ? '' : 'was ' + esc(ph.was) + ' kcal · ') +
      (new Date(ph.reviewOn) < new Date() ? 'review due' : 'review ' + esc(ph.reviewOn)) + '</div>' +
      (ph.expect ? '<details class="why"><summary>What to expect</summary><p>' +
        esc(ph.expect) + '</p></details>' : '') + '</div>' : '') +
    '</details>';
}

function render(){
  var who = person(), day = todayKey(), now = new Date(), hour = now.getHours();
  var skin = skincareToday(who, day);
  var ticks = (stored("hub.skin.steps." + PW.person().code) || {}).t || {};

  var morning = null, tonight = null, hair = null, training = null, food;
  if(skin && skin.amIds.length)
    morning = skinTask(skin.amIds, ticks, "Morning skincare", skin.am.durationMin);
  if(skin && skin.pmIds.length)
    tonight = skinTask(skin.pmIds, ticks, "Evening skincare", skin.pmMin, skin.pmLabel);

  /* Silent unless something is due, or was done today. */
  var hd = hairDue(who), due = hd.filter(function(x){ return x.state !== "done"; });
  if(hd.length){
    var x = due[0] || hd[0];
    hair = { href:"hair/", accent:"var(--hair)", title:x.t.title, done:!due.length,
      meta:x.state === "late" ? "overdue" : "due",
      sub:x.state === "unknown" ? "Not logged yet · " + x.t.cadence.toLowerCase()
        : x.state === "done" ? "" : "Last done " + x.days + " days ago",
      btn:"Open" };
    if(due.length > 1) hair.sub += " · plus " + due[1].t.title.toLowerCase();
  }

  var week = PW.week(D.training.sessions, who);
  var tr = week.list.length ? null : trainingToday(who, day);
  if(week.list.length){
    /* No fixed day, so an untrained day is not an unfinished one: the next
       workout is offered but only counts once it is done. */
    var w = week.today || week.next, count = week.nDone + " of " + week.list.length + " this week";
    training = { href:"workout/", accent:"var(--train)", flex:true, done:!!week.today };
    if(!w){
      training.rest = true; training.title = "Workouts done for this week"; training.meta = "";
    } else {
      training.title = w.data.title;
      training.sub = count;
      training.meta = "any day";
      if(w.data.circuit) training.btn = "Open";
      training.info = PW.size(w.data);
      if(!week.today && week.yesterday){
        training.rest = true; training.title = "Workout: better tomorrow";
        training.sub = count + " · trained yesterday"; training.meta = "";
      }
    }
  } else if(tr){
    training = { href:"workout/", accent:"var(--train)" };
    if(tr.rest || !tr.session){
      training.rest = true;
      training.title = tr.what || (tr.rest ? "Rest day" : "Training day");
      training.meta = "";
      /* Better to admit the gap than to show the wrong workout. */
      if(!tr.rest) training.sub = "No session recorded for today.";
    } else {
      var s = tr.session;
      var n = PW.size(s);
      training.title = s.title;
      training.sub = tr.loc.charAt(0).toUpperCase() + tr.loc.slice(1) +
        (/together|with /i.test(s.day || "") ? " · together" : "");
      training.meta = s.durationMin ? s.durationMin + "\\u00a0min" : n;
      training.info = n +
        (s.durationMin ? " · " + s.durationMin + "\\u00a0min" : "");
      training.done = trainingDone(who, tr);
    }
  }

  var plan = null;
  try{ plan = JSON.parse(localStorage.getItem("hub.kitchen.plan") || "null"); }catch(e){}
  var lunch = plan && D.mealTitles[plan.lunch], dinner = plan && D.mealTitles[plan.dinner];
  food = { href:"kitchen/", accent:"var(--food)", done:!!(lunch && dinner), btn:"Choose",
    title:lunch && dinner ? "Lunch and dinner planned"
      : lunch ? "Pick a dinner" : dinner ? "Pick a lunch" : "Pick lunch and dinner",
    sub:[lunch, dinner].filter(Boolean).join(" · "), meta:"Kitchen" };

  /* A missed morning routine is not worth chasing at night, so it drops out. */
  var tasks = (hour >= 18
    ? [tonight, hair, training, food, morning && morning.done ? morning : null]
    : hour >= 12 ? [hair, training, food, morning, tonight]
    : [morning, hair, training, food, tonight]).filter(Boolean);

  var next = tasks.filter(function(t){
    return !t.rest && !t.done && !(t.flex && hour >= 18);
  })[0];
  var real = tasks.filter(function(t){ return !t.rest && (!t.flex || t.done); });
  var nDone = real.filter(function(t){ return t.done; }).length;

  document.getElementById("date").textContent =
    now.toLocaleDateString("en-GB", { weekday:"long" }) +
    (hour >= 18 ? " evening" : hour >= 12 ? " afternoon" : " morning");
  document.getElementById("count").textContent =
    now.toLocaleDateString("en-GB", { day:"numeric", month:"long" }) +
    " · " + nDone + " of " + real.length + " done";
  document.getElementById("progress").innerHTML = real.map(function(t, i){
    return '<i' + (i < nDone ? ' class="on"' : '') + '></i>';
  }).join("");

  /* Tonight's safety rule sits against the routine it governs. */
  var warn = skin && skin.rules.length && tonight && !tonight.done
    ? '<div class="warn"><div><div class="wt">&#9888; ' + esc(skin.rules[0].title) + '</div><p>' +
      esc(skin.rules[0].rule) + '</p></div></div>' : "";

  var rest = tasks.filter(function(t){ return t !== next; });
  rest.sort(function(a, b){ return !!a.done - !!b.done; });
  document.getElementById("today").innerHTML =
    nowHTML(next) + (next === tonight ? warn : "") +
    (rest.length ? '<h3>' + (rest.some(function(t){ return !t.done; }) ? "After that" : "Done") + '</h3>' : '') +
    rest.map(rowHTML).join("") +
    (next !== tonight ? warn : "") + foodHTML(D.profiles.people[who]);
}

(function(){
  var el = document.getElementById("status");
  function paint(){
    el.textContent = navigator.onLine ? "Available offline" : "Offline — showing saved version";
    el.classList.toggle("offline", !navigator.onLine);
  }
  window.addEventListener("online", paint);
  window.addEventListener("offline", paint);
  paint();
})();

PW.mountRail();
PW.mountThemeToggle(document.getElementById("themeslot"), "in");
PW.mountSwitcher(document.getElementById("switcher"));
PW.mountTabs("hub", "");
window.addEventListener("pw:person", render);
/* Coming back from a module, its new ticks should already show. */
window.addEventListener("pageshow", function(e){ if(e.persisted) render(); });
document.addEventListener("visibilitychange", function(){ if(!document.hidden) render(); });
render();
PW.registerServiceWorker("sw.js");
</script>

</body>
</html>
"""

html = HTML.replace("__DATA__", data_json).replace("__CSSV__", ASSET_V["css"]).replace("__JSV__", ASSET_V["js"])
with open(OUT, "w", encoding="utf-8") as f:
    f.write(html)
print("written index.html  (%d bytes)" % len(html))
