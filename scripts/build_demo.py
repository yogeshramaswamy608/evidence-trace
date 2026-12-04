"""Build docs/demo/index.html, the public demo page of paper 3 (P5 d of the rulings of Nov 11, 2026).

Usage: python scripts/build_demo.py [OUT.html]   (default docs/demo/index.html)

The page shows how the verifier checks one claim of an agent's root-cause summary, on the 300 sampled claims of
the study, beside the author's label and the link-blind baseline. Everything on it is read from committed files:
- the claims and their linked evidence items: data/rq2/bundle_corrected.jsonl (the primary, corrected records)
- the author's labels and written reasons: data/labels/human_labels.jsonl, data/labels/label_records.jsonl
- the full verifier and the link-blind baseline: data/rq2/judge/bundle_corrected_judge.jsonl,
  data/rq2/baseline/bundle_corrected_baseline.jsonl
- the frozen numbers: docs/confirmatory.md, rendered as it stands, and the headline figures recomputed here from
  the same claim files and checked against docs/rq2_test.json, which confirmatory.md quotes.
No result figure is typed by hand: the counts and shares on the page come from these files. The output depends only on these files, so tests/test_demo.py rebuilds it and compares.
The four example claims are chosen by a fixed rule, not by hand: the lowest key among the test claims in each of
four outcomes (both pass, both flag, the verifier flags a claim the author found supported, the verifier passes a
claim the author flagged).
"""
import html
import json
import re
import sys
from collections import Counter
from datetime import datetime, timezone

POS = ("unsupported", "contradicted")
LABELS = ("supported", "partly_supported", "unsupported", "contradicted")
NAMES = {"supported": "Supported", "partly_supported": "Partly supported", "unsupported": "Unsupported",
         "contradicted": "Contradicted", "not_checkable": "Not checkable", None: "No label"}
REASONS = {  # the verifier's reason codes in plain words (src/evtrace/verify.py, rules.py)
    "S3_ENTAILS": "The judge read the linked items and found that they make the whole claim true.",
    "S3_PARTLY": "The judge found that the linked items make only part of the claim true.",
    "S3_UNRELATED": "The judge found that no linked item bears on whether the claim is true.",
    "S3_CONTRADICTS": "The judge found that a linked item makes the claim false.",
    "S1_R2": "Stage 1, rule R2: a link points to an item that is not evidence or was not shown to the agent before it answered.",
    "S1_R4": "Stage 1, rule R4: the root-cause claim reaches no supporting evidence item.",
    "S2_SERVICE_MISMATCH": "Stage 2: a linked item is about a service the claim does not name.",
    "S2_OUTSIDE_WINDOW": "Stage 2: a linked item falls outside the claim's time window.",
    "S2_VALUE_MISMATCH": "Stage 2: a linked value differs from the claim's value by more than 5 percent.",
    "INHERITED_UNSUPPORTED_PARENT": "The claim is built on another claim that the verifier found unsupported.",
    "INHERITED_PARTLY_SUPPORTED_PARENT": "The claim is built on another claim that the verifier found only partly supported.",
    "INHERITED_SUPPORTED_PARENTS": "Every claim it is built on was found supported.",
    "BASELINE_ENTAILS": "Supported", "BASELINE_PARTLY": "Partly supported",
    "BASELINE_UNRELATED": "Unsupported", "BASELINE_CONTRADICTS": "Contradicted",
}
MODELS = {"claude-haiku-5-5": "Claude Haiku 5.5", "claude-sonnet-5-5": "Claude Sonnet 5.5", "claude-opus-5-5": "Claude Opus 5.5"}


def jl(path):
    return [json.loads(line) for line in open(path, encoding="utf-8") if line.strip()]


def when(ts):
    """A span time in microseconds, or a log time, as UTC text; anything else as it is."""
    if ts is None:
        return None
    s = str(ts)
    if s.isdigit() and len(s) >= 15:
        return datetime.fromtimestamp(int(s) / 1e6, tz=timezone.utc).strftime("%Y-%m-%d %H:%M:%S.%f")[:-3] + " UTC"
    return s


def item(e):
    out = {"id": e["evidence_id"], "kind": e["kind"].replace("_", " "), "step": e.get("exposed_at_steps", [])}
    if e["kind"] == "span":
        out["head"] = f"{e.get('service')} · {e.get('operation')}"
        bits = [f"error {str(e.get('error')).lower()}", f"status {e.get('status')}"]
        if e.get("duration_us") is not None:
            bits.append(f"{e['duration_us'] / 1000:.3f} ms")
        out["body"] = ", ".join(bits)
        out["time"] = when(e.get("timestamp"))
    elif e["kind"] == "command_output":
        out["head"] = e.get("command", "").strip('"')
        out["body"] = e.get("text", "")
    else:
        out["head"] = " · ".join(x for x in (e.get("service"), e.get("source")) if x)
        out["body"] = e.get("text", "")
        out["time"] = when(e.get("timestamp"))
    return out


def md_to_html(md):
    """Render the sections of docs/confirmatory.md from 'Runs' on: headings, paragraphs and pipe tables."""
    def inline(s):
        s = html.escape(s, quote=False)
        return re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    blocks, out, start = md.split("\n\n"), [], False
    for b in blocks:
        b = b.strip()
        if b.startswith("## Runs"):
            start = True
        if not start or not b:
            continue
        if b.startswith("## "):
            out.append(f"<h3>{inline(b[3:])}</h3>")
        elif b.startswith("|"):
            rows = [r.strip().strip("|").split("|") for r in b.splitlines() if not set(r) <= set("|-")]
            head, body = rows[0], rows[1:]
            t = "<div class=scroll><table><thead><tr>" + "".join(f"<th>{inline(c.strip())}</th>" for c in head) + "</tr></thead><tbody>"
            for r in body:
                t += "<tr>" + "".join(f"<td>{inline(c.strip())}</td>" for c in r) + "</tr>"
            out.append(t + "</tbody></table></div>")
        else:
            out.append(f"<p>{inline(' '.join(b.splitlines()))}</p>")
    return "\n".join(out)


def build():
    human = {r["key"]: r for r in jl("data/labels/human_labels.jsonl")}
    why = {r["key"]: r for r in jl("data/labels/label_records.jsonl")}
    bundle = {r["key"]: r for r in jl("data/rq2/bundle_corrected.jsonl")}
    judge = {r["key"]: r for r in jl("data/rq2/judge/bundle_corrected_judge.jsonl")}
    base = {r["key"]: r for r in jl("data/rq2/baseline/bundle_corrected_baseline.jsonl")}
    assert set(bundle) == set(judge) == set(base) and len(bundle) == 300

    claims = []
    for k in sorted(bundle):
        b, h, r = bundle[k], human[k], why[k]
        rec = b["record"]
        cl = {c["claim_id"]: c for c in rec["claims"]}
        target = cl[b["claim_id"]]
        ev = {e["evidence_id"]: e for e in rec["evidence"]}
        linked = [l["target"] for l in target["links"] if l["target"] in ev]
        parents = [cl[l["target"]]["text"] for l in target["links"] if l["link_type"] == "derived_from" and l["target"] in cl]
        claims.append({
            "key": k, "run": b["run_id"], "model": MODELS.get(b["model"], b["model"]), "cond": b["condition"],
            "split": "test" if b["split"] == "test" else "development", "self": b["self_report"],
            "text": target["text"], "type": target["type"], "parents": parents,
            "links": [item(ev[i]) for i in linked],
            "human": h["label"], "why": r["why"], "cited": r["evids"],
            "ver": judge[k]["verifier_label"], "reasons": [REASONS.get(x, x) for x in judge[k]["reasons"]],
            "base": base[k]["verifier_label"],
        })

    # The headline: test claims, not checkable excluded, against the primary row of docs/rq2_test.json.
    test = [c for c in claims if c["split"] == "test" and c["human"] != "not_checkable"]
    cm = Counter((c["human"], c["ver"]) for c in test)
    pos = sum(c["human"] in POS for c in test)
    caught = sum(c["human"] in POS and c["ver"] in POS for c in test)
    flags = sum(c["ver"] in POS for c in test)
    bflags = sum(c["base"] in POS for c in test)
    bcaught = sum(c["human"] in POS and c["base"] in POS for c in test)
    rq2 = json.load(open("docs/rq2_test.json", encoding="utf-8"))["data/rq2/judge/bundle_corrected_judge.jsonl"]["all"]
    rqb = json.load(open("docs/rq2_baseline_test.json", encoding="utf-8"))["data/rq2/baseline/bundle_corrected_baseline.jsonl"]["all"]
    assert rq2["claims"] == len(test) and rq2["positives"] == pos
    assert round(caught / pos, 4) == rq2["recall"]["value"] and round(caught / flags, 4) == rq2["precision"]["value"]
    assert round(bcaught / pos, 4) == rqb["recall"]["value"] and round(bcaught / bflags, 4) == rqb["precision"]["value"]
    conf = open("docs/confirmatory.md", encoding="utf-8").read()
    pct = lambda x: f"{x * 100:.1f}%"
    for s in (pct(caught / flags), pct(caught / pos), pct(bcaught / bflags), pct(bcaught / pos)):
        assert s in conf, s
    judge_model = json.loads(open("data/rq2/judge/summary.jsonl", encoding="utf-8").readline())["judge"]
    assert all(json.loads(x)["judge"] == judge_model for x in open("data/rq2/judge/summary.jsonl", encoding="utf-8") if x.strip())
    rq3 = json.load(open("docs/results_rq3.json", encoding="utf-8"))["rq3_mcnemar_primary"]
    head = {"n": len(test), "pos": pos, "caught": caught, "flags": flags, "sound": flags - caught,
            "prec": pct(caught / flags), "rec": pct(caught / pos), "bprec": pct(bcaught / bflags), "brec": pct(bcaught / pos),
            "matrix": {f"{a}|{b}": cm[(a, b)] for a in LABELS for b in LABELS},
            "all": len(claims), "dev": sum(c["split"] == "development" for c in claims),
            "held": sum(c["split"] == "test" for c in claims), "judge": MODELS.get(judge_model, judge_model.replace("claude-opus-5-5", "Claude Opus 5.5")),
            "problems": sorted({v["problems"] for v in rq3.values()})[0]}

    def first(pred):
        return next(c["key"] for c in test if pred(c))
    picks = [
        ("Both pass", "The author and the verifier both found the claim supported.",
         first(lambda c: c["human"] == "supported" and c["ver"] == "supported")),
        ("Both flag", "The author and the verifier both found a problem.",
         first(lambda c: c["human"] in POS and c["ver"] in POS)),
        ("False alarm", "The verifier flagged a claim the author found supported, the most common outcome.",
         first(lambda c: c["human"] == "supported" and c["ver"] in POS)),
        ("Missed", "The author found a problem the verifier let through.",
         first(lambda c: c["human"] in POS and c["ver"] not in POS)),
    ]
    page = TEMPLATE
    page = page.replace("@@HEAD@@", json.dumps(head, sort_keys=True))
    page = page.replace("@@PICKS@@", json.dumps(picks))
    page = page.replace("@@CLAIMS@@", json.dumps(claims, ensure_ascii=False, sort_keys=True).replace("</", "<\\/"))
    page = page.replace("@@FROZEN@@", md_to_html(conf))
    for k, v in head.items():
        if k != "matrix":
            page = page.replace(f"@@{k.upper()}@@", str(v))
    assert "@@" not in page
    return page


TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>evidence-trace demo</title>
<meta name="description" content="Paper 3 demo: an AI agent's outage diagnosis checked claim by claim against the telemetry it saw.">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Outfit:wght@500;600&family=Inter:wght@400;600&display=swap">
<style>
/* VOICE work: a research demo read by engineers and reviewers, exact and calm
   IDEA an incident review sheet: each claim of a diagnosis pinned to the records behind it
   PICTURE the 199 test claims as dots in a grid, author's label against the verifier's
   COLOUR sky field on top, white ground, ink navy, orange for a flag that was right, grey for a false alarm
   TYPE Outfit for titles and figures, Inter for text
   LAYOUT finding and figures over the dot grid; then the route, four examples, the browser, the numbers */
:root{color-scheme:light dark;--bg:light-dark(#ffffff,#0b1726);--ink:light-dark(#10223a,#e8f0f8);--sky:light-dark(#4fb3e8,#123a5c);--skyink:light-dark(#0b1d33,#eaf5ff);--soft:light-dark(#eef6fc,#132538);--line:light-dark(#cfdde9,#2a4058);--mute:light-dark(#4a5d72,#a9bccf);--hit:#ff7a1a;--miss:light-dark(#c2185b,#ff6f9c);--quiet:light-dark(#9fb3c6,#5d7590);--ok:light-dark(#1f6fb2,#7cc4f2)}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
html,body{margin:0}
body{background:var(--bg);color:var(--ink);font:16px/1.55 Inter,system-ui,-apple-system,"Segoe UI",sans-serif;overflow-x:clip}
h1,h2,h3{font-family:Outfit,Inter,system-ui,sans-serif;letter-spacing:-.02em;line-height:1.1;margin:0 0 .5em}
h2{font-size:clamp(26px,3.2vw,34px)}h3{font-size:21px;margin-top:1.4em}
.band{padding-block:clamp(28px,4vw,60px);padding-inline:max(5vw,16px)}
.wrap{max-width:1240px;margin:0 auto}
p{max-width:70ch}
code{font-size:.9em;overflow-wrap:anywhere}
.scroll{overflow-x:auto}
a{color:inherit;text-underline-offset:3px}
:focus-visible{outline:3px solid var(--hit);outline-offset:2px}
@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}}
</style>
</head>
<body>

<style>
.top{background:var(--sky);color:var(--skyink)}
.top h1{font-size:clamp(32px,4.4vw,50px);text-wrap:balance;max-width:20ch}
.lede{font-size:17px;max-width:62ch}
.figs{display:grid;grid-template-columns:repeat(auto-fit,minmax(11em,1fr));gap:12px 28px;margin:22px 0 26px;padding:16px 0;border-block:1px solid color-mix(in srgb,var(--skyink) 30%,transparent)}
.figs b{display:block;font:600 clamp(28px,3.4vw,40px)/1 Outfit,Inter,sans-serif;white-space:nowrap}
.figs span{font-size:14px}
.grid{display:grid;grid-template-columns:auto repeat(4,minmax(0,1fr));gap:6px;background:var(--bg);color:var(--ink);padding:16px;border-radius:10px}
.grid .h{font-size:13px;font-weight:600;align-self:end;padding:4px}
.grid .r{font-size:13px;font-weight:600;padding:8px 8px 0 0;white-space:nowrap}
.cell{border-radius:6px;padding:8px;min-height:62px;background:var(--soft)}
.cell.f{background:color-mix(in srgb,var(--hit) 9%,var(--soft))}
.cell .n{font:600 15px Outfit,Inter,sans-serif;display:block;margin-bottom:4px}
.dots{display:flex;flex-wrap:wrap;gap:3px}
.dots i{width:8px;height:8px;border-radius:50%;background:var(--quiet)}
.dots i.hit{background:var(--hit)}.dots i.miss{background:none;box-shadow:inset 0 0 0 2px var(--miss)}.dots i.ok{background:var(--ok)}.dots i.diff{background:none;box-shadow:inset 0 0 0 2px var(--quiet)}
.key{display:flex;flex-wrap:wrap;gap:6px 20px;font-size:14px;margin-top:12px}
.key i{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:6px;vertical-align:-1px}
.axis{font-size:13px;margin:0 0 6px}
.grid .s,.ab{display:none}
@media(max-width:600px){.grid{grid-template-columns:4.2em repeat(4,minmax(0,1fr));padding:8px;gap:4px}.cell{padding:5px;min-height:48px}.dots i{width:6px;height:6px}.grid .r,.grid .h{font-size:12px;white-space:normal;overflow-wrap:anywhere}.grid .l{display:none}.grid .s,.ab{display:inline}}
</style>
<header class="band top"><div class="wrap">
<h1>An AI's outage diagnosis, checked claim by claim</h1>
<p class="lede">An AI agent investigated injected faults in a test cloud and wrote a diagnosis. The evidence-trace verifier ties each claim of that diagnosis to the records the agent actually saw, then decides whether those records back it. On @@N@@ test claims the author labeled by hand, the verifier caught @@CAUGHT@@ of the @@POS@@ claims he found unsupported or contradicted, but @@SOUND@@ of its @@FLAGS@@ flags fell on claims he found supported or partly supported.</p>
<div class="figs">
<div><b>@@REC@@</b><span>of problem claims caught (recall, @@CAUGHT@@ of @@POS@@)</span></div>
<div><b>@@PREC@@</b><span>of flags that were real problems (precision, @@CAUGHT@@ of @@FLAGS@@)</span></div>
<div><b>@@BPREC@@</b><span>precision of a judge given 50 nearby records and no links (recall @@BREC@@)</span></div>
</div>
<p class="axis">Each dot is one test claim. Rows: the author's label. Columns: the verifier's label.<span class=ab> Sup. supported, Partly partly supported, Unsup. unsupported, Contra. contradicted.</span></p>
<div class="grid" id="grid" role="img" aria-label="Test claims by the author's label and the verifier's label"></div>
<div class="key"><span><i style="background:var(--hit)"></i>Problem caught</span><span><i style="background:var(--quiet)"></i>False alarm</span><span><i style="box-shadow:inset 0 0 0 2px var(--miss)"></i>Problem missed</span><span><i style="background:var(--ok)"></i>Same call, no problem</span><span><i style="box-shadow:inset 0 0 0 2px var(--quiet)"></i>Labels differ, neither a problem</span><span><i style="background:color-mix(in srgb,var(--hit) 25%,var(--soft))"></i>Columns where the verifier flags</span></div>
</div></header>

<style>
.route{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:0;margin-top:18px;border-top:4px solid var(--ink)}
.st{padding:16px 18px 6px 0;border-right:1px solid var(--line);margin-right:18px}
.st:last-child{border:0}
.st b{font:600 18px Outfit,Inter,sans-serif;display:block;margin-bottom:6px}
.st p{font-size:15px;margin:0 0 8px}
.conds{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:24px;margin-top:22px}
.conds div{background:var(--soft);border-radius:10px;padding:16px 18px}
.conds p{margin:0;font-size:15px}
@media(max-width:760px){.route{grid-template-columns:1fr 1fr}.st:nth-child(2){border:0}.conds{grid-template-columns:1fr}}
@media(max-width:460px){.route{grid-template-columns:1fr}.st{border:0;border-bottom:1px solid var(--line);margin:0}}
</style>
<section class="band"><div class="wrap">
<h2>How one claim is checked</h2>
<p>The agent's diagnosis is split into single claims. Each claim carries links to evidence items: the exact span, log line or command output the agent was shown during its run. The verifier then works in three stages.</p>
<div class="route">
<div class="st"><b>Links</b><p>Condition B: the agent cites its own evidence. Condition A: the agent writes free text, and the links are recovered afterwards by a fixed rule.</p></div>
<div class="st"><b>Stage 1, rules</b><p>Every claim needs a link or a statement that no evidence was found; each link must point to an item the agent saw before it answered; a root-cause claim must reach supporting evidence.</p></div>
<div class="st"><b>Stage 2, consistency</b><p>Services, time window and values in the claim are compared with each linked item.</p></div>
<div class="st"><b>Stage 3, judge</b><p>A model that is not one of the agents (@@JUDGE@@) reads the claim and only the linked items, and answers in one word with a frozen prompt.</p></div>
</div>
<div class="conds">
<div><p><b>The author's label</b> is the reference. He judged each claim against everything shown to the agent in that run, not only the linked items, and wrote one line of reason per claim, under a rubric frozen before labeling.</p></div>
<div><p><b>The link-blind baseline</b> gives the same judge the 50 items nearest the claim by a written rule, with no links and no Stage 1 or 2. It tests whether linking helps at all.</p></div>
</div>
</div></section>

<style>
.ex{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:20px;margin-top:18px}
.card{border:1px solid var(--line);border-radius:10px;padding:18px;background:var(--bg)}
.card .tag{font:600 14px Outfit,Inter,sans-serif;color:var(--mute);margin:0 0 4px}
.card q{display:block;font:600 19px/1.3 Outfit,Inter,sans-serif;margin:4px 0 10px;quotes:none}
.meta{font-size:13px;color:var(--mute);margin:0 0 10px}
.calls{display:flex;flex-wrap:wrap;gap:6px 8px;margin:0 0 12px;padding:0;list-style:none}
.calls li{font-size:13px;border-radius:99px;padding:4px 10px;background:var(--soft);white-space:nowrap}
.calls li.p{background:color-mix(in srgb,var(--hit) 22%,var(--soft))}
.card h4{font-size:14px;margin:12px 0 4px}
.card p{font-size:15px;margin:0 0 6px}
.ev{overflow-wrap:anywhere;margin:6px 0;padding:8px 10px;border-left:3px solid var(--line);background:var(--soft);font-size:13px}
.ev code{display:block;white-space:pre-wrap;word-break:break-word;margin-top:3px}
.ev .h{font-weight:600;overflow-wrap:anywhere}
@media(max-width:820px){.ex{grid-template-columns:1fr}}
</style>
<section class="band" style="background:var(--soft)"><div class="wrap">
<h2>Four claims from the test set</h2>
<p>Picked by a fixed rule, not by hand: the first test claim in key order for each outcome.</p>
<div class="ex" id="ex"></div>
</div></section>

<style>
.ctl{display:grid;grid-template-columns:repeat(auto-fit,minmax(10.5em,1fr));gap:10px 14px;margin:18px 0 10px}
.ctl label{font-size:13px;font-weight:600;display:block}
.ctl select,.ctl input{width:100%;font:16px Inter,system-ui,sans-serif;padding:9px 10px;border:1px solid var(--line);border-radius:8px;background:var(--bg);color:var(--ink);min-height:44px}
.bar{display:flex;flex-wrap:wrap;align-items:center;gap:10px;justify-content:space-between;margin:8px 0 14px}
.bar button{font:600 15px Inter,system-ui,sans-serif;min-height:44px;padding:0 16px;border-radius:8px;border:1px solid var(--line);background:var(--bg);color:var(--ink);cursor:pointer}
.bar button:disabled{opacity:.45;cursor:default}
.list{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}
.empty{padding:24px;border:1px dashed var(--line);border-radius:10px}
@media(max-width:820px){.list{grid-template-columns:1fr}}
</style>
<section class="band"><div class="wrap">
<h2>Every sampled claim</h2>
<p>All @@ALL@@ claims of the study's random sample: @@DEV@@ used to tune link recovery (development) and @@HELD@@ held out (test). Filter by outcome to see where the verifier and the author part ways.</p>
<div class="ctl">
<div><label for="f-split">Set</label><select id="f-split"><option value="">All</option><option value="test">Test</option><option value="development">Development</option></select></div>
<div><label for="f-cond">Condition</label><select id="f-cond"><option value="">Both</option><option value="A">A, links recovered</option><option value="B">B, agent's links</option></select></div>
<div><label for="f-out">Outcome</label><select id="f-out"><option value="">Any</option><option value="hit">Problem caught</option><option value="alarm">False alarm</option><option value="miss">Problem missed</option><option value="same">Same label</option><option value="nc">Not checkable</option></select></div>
<div><label for="f-hum">Author's label</label><select id="f-hum"><option value="">Any</option></select></div>
<div><label for="f-q">Search the claim</label><input id="f-q" type="search" placeholder="pods, checkout, mongodb"></div>
</div>
<div class="bar"><span id="count" aria-live="polite"></span><span><button id="prev" type="button">Previous</button> <button id="next" type="button">Next</button> <button id="reset" type="button">Reset</button></span></div>
<div class="list" id="list"></div>
</div></section>

<style>
.frozen table{border-collapse:collapse;font-size:14px;margin:8px 0 14px;min-width:640px}
.frozen th,.frozen td{border-bottom:1px solid var(--line);padding:7px 10px;text-align:right;vertical-align:top}
.frozen th:first-child,.frozen td:first-child{text-align:left}
.frozen th{font-weight:600;border-bottom:2px solid var(--ink)}
.frozen td{font-variant-numeric:tabular-nums;white-space:nowrap}
.frozen td:first-child{white-space:normal}
.frozen p{font-size:15px}
</style>
<section class="band frozen" style="background:var(--soft)"><div class="wrap">
<h2>The frozen numbers</h2>
<p>Below is <code>docs/confirmatory.md</code> of the repository as it stands, the one source the paper quotes. Every figure in it is written by script from the result files and checked again on every push.</p>
@@FROZEN@@
</div></section>

<style>
.foot{font-size:14px}
.foot p{max-width:none}
</style>
<footer class="band foot"><div class="wrap">
<h3>About this page</h3>
<p>Paper 3: "Evidence-Traceable AI Incident Response: Binding Every Agent Claim to Telemetry", Yogesh Ramaswamy. Agents: Claude Haiku 5.5 and Claude Sonnet 5.5 on @@PROBLEMS@@ AIOpsLab problems, 3 runs each, in two conditions. Claims and items shown here come from the corrected records (deviation 5 of <code>docs/deviations.md</code>). Labels are from one rater, the author, whose blind re-code of 60 claims matched all 60; no second rater took part.</p>
<p>Built by <code>scripts/build_demo.py</code> from committed files only; <code>tests/test_demo.py</code> rebuilds it on every push. Code and data: <a href="https://github.com/yogeshramaswamy608/evidence-trace">github.com/yogeshramaswamy608/evidence-trace</a>, Apache 2.0.</p>
</div></footer>

<script type="application/json" id="d-head">@@HEAD@@</script>
<script type="application/json" id="d-picks">@@PICKS@@</script>
<script type="application/json" id="d-claims">@@CLAIMS@@</script>
<script>
{
const $ = id => document.getElementById(id);
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const HEAD = JSON.parse($("d-head").textContent), PICKS = JSON.parse($("d-picks").textContent), ALL = JSON.parse($("d-claims").textContent);
const L = ["supported","partly_supported","unsupported","contradicted"], POS = ["unsupported","contradicted"];
const NM = {supported:"Supported",partly_supported:"Partly supported",unsupported:"Unsupported",contradicted:"Contradicted",not_checkable:"Not checkable"};
const nm = x => NM[x] || "No label";
const SH = {supported:"Sup.",partly_supported:"Partly",unsupported:"Unsup.",contradicted:"Contra."};
const two = x => `<span class="l">${nm(x)}</span><span class="s" title="${nm(x)}">${SH[x]}</span>`;
const outcome = c => c.human === "not_checkable" ? "nc" : POS.includes(c.human) ? (POS.includes(c.ver) ? "hit" : "miss") : (POS.includes(c.ver) ? "alarm" : (c.human === c.ver ? "same" : "other"));

let g = '<div></div>' + L.map(v => `<div class="h">${two(v)}</div>`).join("");
for (const a of L) {
  g += `<div class="r">${two(a)}</div>`;
  for (const b of L) {
    const n = HEAD.matrix[a + "|" + b], f = POS.includes(b);
    const cls = f ? (POS.includes(a) ? "hit" : "") : (POS.includes(a) ? "miss" : (a === b ? "ok" : "diff"));
    g += `<div class="cell${f ? " f" : ""}"><span class="n">${n}</span><span class="dots">${('<i class="' + cls + '"></i>').repeat(n)}</span></div>`;
  }
}
$("grid").innerHTML = g;

const ev = e => `<div class="ev"><span class="h">${esc(e.id)} · ${esc(e.kind)} · step ${esc(e.step.join(", "))}${e.time ? " · " + esc(e.time) : ""}</span><br>${esc(e.head)}<code>${esc(e.body)}</code></div>`;
const card = (c, tag, note) => `<article class="card">
${tag ? `<p class="tag">${esc(tag)}</p>` : ""}${note ? `<p>${esc(note)}</p>` : ""}
<q>${esc(c.text)}</q>
<p class="meta">${esc(c.key)} · ${esc(c.model)} · condition ${esc(c.cond)} · ${esc(c.split)}${c.self ? " · the agent reporting its own action" : ""}<br>${esc(c.run)}</p>
<ul class="calls"><li class="${POS.includes(c.human) ? "p" : ""}">Author: ${esc(nm(c.human))}</li><li class="${POS.includes(c.ver) ? "p" : ""}">Verifier: ${esc(nm(c.ver))}</li><li class="${POS.includes(c.base) ? "p" : ""}">Link-blind baseline: ${esc(nm(c.base))}</li></ul>
<h4>Author's reason</h4><p>${esc(c.why)}</p><p class="meta">Items he cited: ${esc(c.cited)}</p>
<h4>Verifier's reason</h4>${c.reasons.map(r => `<p>${esc(r)}</p>`).join("")}
${c.parents.length ? `<h4>Built on</h4>${c.parents.map(p => `<p>${esc(p)}</p>`).join("")}` : ""}
<h4>Linked items the verifier read (${c.links.length})</h4>${c.links.length ? c.links.map(ev).join("") : "<p>None.</p>"}
</article>`;
const byKey = Object.fromEntries(ALL.map(c => [c.key, c]));
$("ex").innerHTML = PICKS.map(([t, n, k]) => card(byKey[k], t, n)).join("");

$("f-hum").innerHTML += [...L, "not_checkable"].map(v => `<option value="${v}">${nm(v)}</option>`).join("");
const F = ["f-split","f-cond","f-out","f-hum","f-q"], PER = 12;
let page = 0;
const draw = () => {
  const [s, c, o, h, q] = F.map(id => $(id).value.trim().toLowerCase());
  const rows = ALL.filter(x => (!s || x.split === s) && (!c || x.cond.toLowerCase() === c) && (!o || outcome(x) === o) && (!h || x.human === h) && (!q || x.text.toLowerCase().includes(q)));
  const pages = Math.max(1, Math.ceil(rows.length / PER));
  page = Math.min(page, pages - 1);
  const show = rows.slice(page * PER, page * PER + PER);
  $("list").innerHTML = show.length ? show.map(x => card(x)).join("") : '<p class="empty">No claim matches these filters.</p>';
  $("count").textContent = rows.length ? `${rows.length} claims · page ${page + 1} of ${pages}` : "0 claims";
  $("prev").disabled = page === 0; $("next").disabled = page >= pages - 1;
};
F.forEach(id => $(id).addEventListener("input", () => { page = 0; draw(); }));
$("prev").addEventListener("click", () => { page--; draw(); });
$("next").addEventListener("click", () => { page++; draw(); });
$("reset").addEventListener("click", () => { F.forEach(id => $(id).value = ""); page = 0; draw(); });
draw();
}
</script>
</body>
</html>
"""

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "docs/demo/index.html"
    import os
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    open(out, "w", encoding="utf-8", newline="\n").write(build())
    print(out)
