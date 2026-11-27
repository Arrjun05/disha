"""Disha engine: learner model, knowledge graph, recommender, explainer (deterministic, rule-based)."""
import json, math, pathlib, time

_D = json.loads(pathlib.Path(__file__).with_name("data.json").read_text(encoding="utf-8"))
C, Q = _D["C"], _D["Q"]
CID = {c["id"]: c for c in C}
CFG = dict(K=0.35, W={1: 0.8, 2: 1.0, 3: 1.2}, hint=0.5, fast=0.7, wrong=0.5, prior=30, met=60, master=75)
CAT_ICON = {"Remediation": "🟠", "Reinforcement": "🔵", "Advancement": "🟢"}
rnd = lambda x: int(math.floor(x + 0.5))

# ---------- masteryEngine ----------
def upd(m, ok, d, hint, t):
    p = CFG["prior"] if m is None else m
    f = (CFG["hint"] if hint else 1) * (CFG["fast"] if ok and t < 4 else 1)
    dl = CFG["K"] * CFG["W"][d] * f * (100 - p) if ok else -CFG["K"] * CFG["W"][d] * CFG["wrong"] * p
    return rnd(max(0, min(100, p + dl)))

def overall(M):
    v = [x for x in M.values() if x is not None]
    return rnd(sum(v) / len(v)) if v else 0

def status(m):
    if m is None: return "Not assessed", "#9aa3b8"
    if m >= 75: return "Mastered", "#1f9d63"
    if m >= 40: return "Developing", "#3b6fd4"
    return "Needs improvement", "#e07a1f"

# ---------- knowledgeGraph ----------
def deps(cid): return [c for c in C if cid in c["pre"]]

def roots(M, cid, seen=None):
    """Deepest weak prerequisites (below 60% or unassessed) with no weak ancestors."""
    seen = set() if seen is None else seen
    out = []
    for p in CID[cid]["pre"]:
        if p in seen: continue
        seen.add(p)
        r = roots(M, p, seen); out += r
        if (M[p] is None or M[p] < CFG["met"]) and not r: out.append(p)
    return out

# ---------- recommendationEngine ----------
def recs(L):
    M, out = L["mastery"], []
    pf = (L["profile"]["formats"] or ["Interactive quizzes"])[0]
    for c in C:
        m = M[c["id"]]
        if m is not None and m >= CFG["master"]: continue
        if any((M[p] if M[p] is not None else -1) < CFG["met"] for p in c["pre"]): continue  # locked
        nd = len(deps(c["id"])); wr = sum(1 for a in L["attempts"] if a["c"] == c["id"] and not a["ok"])
        if m is None: cat, sc = "Advancement", 50 - C.index(c) + nd * 2
        elif m < 50: cat, sc = "Remediation", 100 - m + 8 * nd + 2 * wr
        else: cat, sc = "Reinforcement", 60 + (75 - m) * 0.5 + 3 * nd
        if c["id"] in L["pins"]: sc += 10
        diff = c["diff"] if m is None else "Beginner" if m < 40 else "Intermediate" if m < 70 else "Advanced"
        base = {"Remediation": 25, "Reinforcement": 15, "Advancement": 20}[cat]
        out.append(dict(c=c["id"], cat=cat, score=math.floor(sc * 10 + 0.5) / 10, diff=diff,
                        mins=min(base, max(10, rnd(L["profile"]["mins"] / 2))),
                        res="Interactive practice" if cat == "Reinforcement" else pf,
                        act=(f"Revise {c['name']} fundamentals" if cat == "Remediation" else
                             f"{diff} practice set on {c['name']}" if cat == "Reinforcement" else f"Begin {c['name']}")))
    return sorted(out, key=lambda r: -r["score"])

# ---------- explainabilityEngine ----------
def explain(L, r):
    c, M = CID[r["c"]], L["mastery"]; m = M[r["c"]]
    t = [a for a in L["attempts"] if a["c"] == r["c"]]; ok = sum(a["ok"] for a in t); hn = sum(a["hint"] for a in t)
    d = [x["name"] for x in deps(r["c"])]; pc = lambda p: "n/a" if M[p] is None else f"{M[p]}%"
    o = [f"{c['name']} has not been assessed, so there is no mastery estimate yet; all prerequisites meet the 60% threshold." if m is None
         else f"{c['name']} has a current mastery of {m}% ({status(m)[0]})."]
    o.append(f"Evidence: {ok} of {len(t)} recorded responses were correct" + (f" ({hn} used hints)" if hn else "") +
             f"; the latest was {'correct' if t[-1]['ok'] else 'incorrect'}." if t else "Evidence: no responses recorded yet.")
    o.append("Prerequisites: " + ", ".join(f"{CID[p]['name']} {pc(p)}" for p in c["pre"]) + " (all at or above 60%, so this concept is unlocked)."
             if c["pre"] else "This is a root concept with no prerequisites.")
    if d: o.append(f"{c['name']} is a prerequisite for {', '.join(d)}; strengthening it affects {len(d)} downstream concept(s).")
    why = {"Remediation": f"mastery below 50% triggers remediation. Priority = (100 - mastery) + 8 x dependents + 2 x wrong attempts + pin bonus = {r['score']}.",
           "Reinforcement": f"mastery of 50-74% with prerequisites met triggers reinforcement. Priority = 60 + 0.5 x (75 - mastery) + 3 x dependents = {r['score']}.",
           "Advancement": f"prerequisites are met and the concept is not yet mastered, so you are ready to progress. Priority = 50 - curriculum position + 2 x dependents = {r['score']}."}
    o.append(f"{r['cat']}: {why[r['cat']]}")
    o.append(f"Format ({r['res']}) follows your preference; duration ({r['mins']} min) respects your {L['profile']['mins']} min daily study time.")
    return o

# ---------- learnerModel (seeded demo learners) ----------
def seed(k):
    A = k == "A"
    m0 = ({"intro": 95, "vars": 92, "ops": 88, "cond": 84, "loops": 80, "func": 68, "lists": 82, "dicts": 66, "str": 78} if A else
          {"intro": 70, "vars": 68, "ops": 64, "cond": 62, "loops": 30, "func": 15, "str": 55})
    M = {c["id"]: m0.get(c["id"]) for c in C}; now = time.time(); at = []
    for c, m in m0.items():
        for i in (1, 2): at.append(dict(c=c, ok=(m >= 35 if i == 1 else m >= 65), d=i, hint=False, t=25, ts=now - 6 * 86400, src="diag"))
    ov = overall(M)
    prof = (dict(name="Aarav Mehta", year="3rd Year", branch="B.Tech CSE", exp="Intermediate", level="Intermediate", interests="Machine learning, web development",
                 goals="Build OOP projects", formats=["Practical exercises", "Interactive quizzes"], mins=60) if A else
            dict(name="Riya Sharma", year="2nd Year", branch="B.Tech CSE", exp="Beginner", level="Beginner", interests="Data science",
                 goals="Pass the Python lab", formats=["Video tutorials", "Interactive quizzes"], mins=30))
    hist = [dict(ts=now - (5 - i) * 86400, v=v) for i, v in enumerate([58, 62, 66, 70, 73] if A else [30, 34, 38, 40, 43])] + [dict(ts=now, v=ov)]
    return dict(profile=prof, mastery=M, attempts=at, hist=hist, dh=[], done=[], pins=[], fb=[], active=None,
                diag=dict(seed=True, ts=now, score=ov, res={c: dict(pct=m) for c, m in m0.items()}))
