"""Disha - adaptive learning prototype (Streamlit). UI only; all logic lives in engine.py."""
import json, time, pathlib
import pandas as pd
import streamlit as st
import engine as E

st.set_page_config(page_title="Disha", page_icon="🎓", layout="wide")
SAVE = pathlib.Path(__file__).with_name("state.json")
FORMATS = ["Video tutorials", "Reading materials", "Interactive quizzes", "Practical exercises"]
PAGES = ["Dashboard", "Learner Profile", "Course Explorer", "Diagnostic Test", "Knowledge Graph",
         "Recommendations", "Learning Path", "Practice & Progress", "Explainable AI & Evaluation"]

def fresh(): return {"cur": "A", "L": {"A": E.seed("A"), "B": E.seed("B")}}
def load():
    try: return json.loads(SAVE.read_text())
    except Exception: return fresh()
if "S" not in st.session_state: st.session_state.S = load()
S = st.session_state.S
def save():
    try: SAVE.write_text(json.dumps(S))
    except Exception: pass
def cur(): return S["L"][S["cur"]]
def pct(m): return "n/a" if m is None else f"{m}%"
def go(page, cid=None):
    st.session_state.page = page
    if cid: cur()["active"] = cid; st.session_state.pop("pq", None)
def pin(cid):
    l = cur(); l["pins"] = sorted(set(l["pins"]) | {cid}); save()
def reset():
    S.clear(); S.update(fresh()); st.session_state.learner = "A"; st.session_state.pop("pq", None); st.session_state.pop("dq", None); save()
def switch(): S["cur"] = st.session_state.learner; st.session_state.pop("pq", None); st.session_state.pop("dq", None); save()

L = cur(); R = E.recs(L); M = L["mastery"]
CID = E.CID

# ---------------- sidebar ----------------
st.sidebar.markdown("## 🎓 Disha\nExplainable adaptive learning")
page = st.sidebar.radio("Navigate", PAGES, key="page")
st.sidebar.radio("Demo learner", ["A", "B"], key="learner", index=["A", "B"].index(S["cur"]), on_change=switch,
                 format_func=lambda k: {"A": "A: Strong foundation", "B": "B: Weak foundation"}[k])
st.sidebar.caption(L["profile"]["name"])
st.sidebar.button("Reset demo data", on_click=reset)
st.info("Academic prototype: learner histories, resources and evaluation figures are **seeded/simulated**. "
        "Mastery and recommendations are computed by deterministic rules; no ML model is trained.")

# ---------------- shared widgets ----------------
def rec_card(r, key):
    c = CID[r["c"]]
    with st.container(border=True):
        st.markdown(f"### {E.CAT_ICON[r['cat']]} {c['name']}  ·  *{r['cat']}*")
        st.write(r["act"])
        a, b, d, e = st.columns(4)
        a.metric("Difficulty", r["diff"]); b.metric("Duration", f"{r['mins']} min"); d.metric("Resource", r["res"]); e.metric("Priority", r["score"])
        st.write(f"**Objective:** {c['obj']}  ·  **Mastery:** {pct(M[r['c']])}")
        with st.expander("Why did Disha recommend this?"):
            for x in E.explain(L, r): st.write("- " + x)
        x, y = st.columns(2)
        x.button("Start Learning", key=f"s_{key}_{r['c']}", on_click=go, args=("Practice & Progress", r["c"]))
        y.button("In learning path ✓" if r["c"] in L["pins"] else "Add to Learning Path", key=f"p_{key}_{r['c']}", on_click=pin, args=(r["c"],))

def panel(cid):
    c = CID[cid]; m = M[cid]; rc = E.roots(M, cid); t = [a for a in L["attempts"] if a["c"] == cid]
    with st.container(border=True):
        st.markdown(f"### {c['name']} — {pct(m)}  ({E.status(m)[0]})")
        st.write(c["desc"]); st.write(f"**Difficulty:** {c['diff']}  ·  **Objective:** {c['obj']}")
        st.write("**Prerequisites:** " + (", ".join(f"{CID[p]['name']} ({pct(M[p])})" for p in c["pre"]) or "None"))
        st.write("**Dependent concepts:** " + (", ".join(x["name"] for x in E.deps(cid)) or "None"))
        st.write(f"**Assessment performance:** {sum(a['ok'] for a in t)}/{len(t)} responses correct" if t else "**Assessment performance:** no responses yet")
        if rc and (m is None or m < 75):
            st.warning("Foundational gap: weak prerequisite root(s) — " + ", ".join(f"{CID[p]['name']} ({pct(M[p])})" for p in rc))
        st.write("**Resources** (simulated catalogue): " + " · ".join(f"{k} ({v} min)" for k, v in [("Video tutorial", 12), ("Reading", 8), ("Quiz", 10), ("Exercise", 20)]))
        r = next((x for x in R if x["c"] == cid), None)
        st.write("**Recommended next action:** " + (f"{r['act']} ({r['cat']})" if r else "Mastered — review occasionally." if (m or 0) >= 75
                 else ("Revise " + ", ".join(CID[p]["name"] for p in rc) + " first.") if rc else "Practice to build mastery."))
        st.button("Practice this concept", key=f"pr_{cid}", on_click=go, args=("Practice & Progress", cid))

def mastery_chart():
    st.bar_chart(pd.Series({c["s"]: (M[c["id"]] or 0) for c in E.C}), horizontal=True)
def hist_chart(): st.line_chart(pd.DataFrame({"Overall mastery %": [h["v"] for h in L["hist"]]}))

# ---------------- pages ----------------
def dash():
    ov = E.overall(M); ms = sum(1 for v in M.values() if v is not None and v >= 75)
    weak = [c for c in E.C if M[c["id"]] is not None and M[c["id"]] < 60]
    lvl = "Beginner" if ov < 40 else "Intermediate" if ov < 70 else "Advanced"
    st.title(f"Welcome back, {L['profile']['name'].split()[0]}")
    st.caption(f"Level: {lvl} · Pilot course: Python Programming Fundamentals")
    a, b, c, d = st.columns(4)
    a.metric("Overall mastery", f"{ov}%"); b.metric("Course progress", f"{round(ms / 14 * 100)}%")
    c.metric("Concepts mastered", f"{ms} / 14"); d.metric("Need improvement", len(weak))
    st.subheader("Your Next Best Learning Activity")
    if R: rec_card(R[0], "dash")
    else: st.success("All concepts mastered!")
    l, r = st.columns(2)
    with l:
        st.subheader("Today's learning goals")
        for x in R[:3]: st.write(f"⬜ {x['act']} ({x['mins']} min)")
        st.subheader("Recently completed")
        pr = [a for a in L["attempts"] if a["src"] == "practice"][-5:][::-1]
        for a in pr: st.write(f"{'✓' if a['ok'] else '✗'} {CID[a['c']]['s']} — {pct(a['from'])} → {pct(a['to'])}")
        if not pr: st.caption("No practice yet.")
    with r:
        st.subheader("Learning progress"); hist_chart()
    st.subheader("Knowledge-gap indicators")
    for c in weak:
        rc = E.roots(M, c["id"]); st.write(f"**{c['name']}** {M[c['id']]}%" + (f" ← weak prerequisite: {', '.join(CID[p]['s'] for p in rc)}" if rc else ""))
    if not weak: st.caption("No active gaps below 60%.")

def profile():
    st.title("Learner Profile"); st.caption("Preferences feed the recommender (resource type and duration).")
    p = L["profile"]
    with st.form("prof"):
        name = st.text_input("Student name", p["name"])
        year = st.selectbox("Academic year", ["1st Year", "2nd Year", "3rd Year", "4th Year"], ["1st Year", "2nd Year", "3rd Year", "4th Year"].index(p["year"]))
        branch = st.text_input("Branch / course", p["branch"])
        lv = ["None", "Beginner", "Intermediate", "Advanced"]
        exp = st.selectbox("Programming experience", lv, lv.index(p["exp"]))
        lvl = st.selectbox("Current knowledge level", lv[1:], lv[1:].index(p["level"]))
        ints = st.text_input("Learning interests", p["interests"]); goals = st.text_input("Learning goals", p["goals"])
        fm = st.multiselect("Preferred formats (first = primary)", FORMATS, p["formats"])
        mins = st.select_slider("Daily study time (min)", [20, 30, 45, 60, 90], p["mins"])
        if st.form_submit_button("Save profile"):
            L["profile"] = dict(name=name or p["name"], year=year, branch=branch, exp=exp, level=lvl, interests=ints, goals=goals, formats=fm, mins=mins)
            save(); st.success("Saved — recommendations will use the new preferences."); st.rerun()

def courses():
    st.title("Course Explorer"); st.caption("Pilot course: Python Programming Fundamentals (14 concepts)")
    cols = st.columns(3)
    for i, c in enumerate(E.C):
        with cols[i % 3].container(border=True):
            st.markdown(f"**{c['name']}**"); st.caption(f"{c['desc']}  \n{c['diff']} · Needs: {', '.join(CID[p]['s'] for p in c['pre']) or 'none'}")
            st.progress((M[c["id"]] or 0) / 100, text=f"{pct(M[c['id']])} · {E.status(M[c['id']])[0]}")
    sel = st.selectbox("Open concept", [c["id"] for c in E.C], format_func=lambda k: CID[k]["name"], index=4)
    panel(sel)

def diag():
    if L["diag"] and not st.session_state.get("retake"):
        rs = L["diag"]["res"]; st.title("Diagnostic Results")
        if L["diag"].get("seed"): st.caption("Seeded demo result. Retake to compute fresh scores from your own answers.")
        a, b, c = st.columns(3); a.metric("Overall assessment score", f"{L['diag']['score']}%")
        b.write("**Strong:** " + (", ".join(CID[k]["s"] for k, v in rs.items() if v["pct"] >= 75) or "none yet"))
        c.write("**Weak:** " + (", ".join(CID[k]["s"] for k, v in rs.items() if v["pct"] < 50) or "none"))
        st.subheader("Concept-wise performance (difficulty-weighted)")
        for k, v in rs.items(): st.progress(v["pct"] / 100, text=f"{CID[k]['name']}: {v['pct']}%" + (f" ({v['ok']}/{v['n']})" if "n" in v else ""))
        st.write("**Suggested areas for improvement:** " + (", ".join(CID[k]["name"] for k, v in rs.items() if v["pct"] < 75) or "none"))
        a, b = st.columns(2)
        a.button("View recommendations", on_click=go, args=("Recommendations",))
        if b.button("Retake assessment"): st.session_state.retake = True; st.session_state.dq = {"i": 0, "a": {}}; st.rerun()
        return
    dq = st.session_state.setdefault("dq", {"i": 0, "a": {}}); i = dq["i"]; q = E.Q[i]
    st.title("Diagnostic Assessment"); st.progress((i + 1) / len(E.Q), text=f"Question {i + 1} of {len(E.Q)} · {len(dq['a'])} answered")
    st.caption(f"{CID[q['c']]['name']} · {['', 'Beginner', 'Intermediate', 'Advanced'][q['d']]}")
    ch = st.radio(q["q"], q["o"], index=dq["a"].get(i), key=f"dq_{i}")
    if ch is not None: dq["a"][i] = q["o"].index(ch)
    a, b, c = st.columns(3)
    if a.button("Previous", disabled=i == 0): dq["i"] -= 1; st.rerun()
    if b.button("Next", disabled=i == len(E.Q) - 1): dq["i"] += 1; st.rerun()
    if c.button("Submit Assessment", type="primary"):
        res = {}
        for k, x in enumerate(E.Q):
            r = res.setdefault(x["c"], dict(ok=0, n=0, w=0, tw=0)); r["n"] += 1; r["tw"] += x["d"]
            if dq["a"].get(k) == x["a"]: r["ok"] += 1; r["w"] += x["d"]
        now = time.time()
        for k, r in res.items(): r["pct"] = E.rnd(100 * r["w"] / r["tw"]); M[k] = r["pct"]
        L["attempts"] += [dict(c=x["c"], ok=dq["a"].get(k) == x["a"], d=x["d"], hint=False, t=20, ts=now, src="diag") for k, x in enumerate(E.Q)]
        L["diag"] = dict(ts=now, score=E.overall({k: r["pct"] for k, r in res.items()}), res=res)
        L["dh"].append(dict(ts=now, score=L["diag"]["score"])); L["hist"].append(dict(ts=now, v=E.overall(M)))
        st.session_state.retake = False; save(); st.rerun()
    st.caption("Unanswered questions count as incorrect.")

def graph():
    st.title("Knowledge Graph"); st.caption("Arrows go from prerequisite to dependent. Orange dashed edges leave a prerequisite below 60%.")
    d = ["digraph G{rankdir=LR;bgcolor=transparent;node[shape=ellipse,style=filled,fontcolor=white,fontname=Arial,fontsize=11];"]
    for c in E.C: d.append(f'{c["id"]}[label="{c["s"]}\\n{pct(M[c["id"]])}",fillcolor="{E.status(M[c["id"]])[1]}"];')
    for c in E.C:
        for p in c["pre"]:
            weak = M[p] is None or M[p] < 60
            d.append(f'{p}->{c["id"]}[color="{"#e07a1f" if weak else "#9aa3b8"}",style={"dashed" if weak else "solid"}];')
    st.graphviz_chart("".join(d) + "}", use_container_width=True)
    st.caption("🟢 Mastered   🔵 Developing   🟠 Needs improvement   ⚪ Not assessed")
    panel(st.selectbox("Select a concept node", [c["id"] for c in E.C], format_func=lambda k: CID[k]["name"], index=5))

def recommendations():
    st.title("AI-Powered Recommendations")
    n = {k: sum(r["cat"] == k for r in R) for k in E.CAT_ICON}
    st.caption(f"{len(R)} active: {n['Remediation']} remediation, {n['Reinforcement']} reinforcement, {n['Advancement']} advancement. Recomputed live from mastery, prerequisites and your profile.")
    for r in R: rec_card(r, "rec")
    if not R: st.success("All concepts mastered.")

def path():
    st.title("Personalized Learning Path"); ids = [r["c"] for r in R[:3]]; S_ = {}
    for c in E.C:
        m = M[c["id"]]
        S_[c["id"]] = ("Completed" if m is not None and m >= 75 else
                       ("Requires Revision" if m is not None and m < 40 else "Recommended Next") if c["id"] in ids else
                       "Requires Revision" if m is not None and m < 40 else "Currently Learning" if m is not None else "Upcoming")
    def done(cid):
        m = (25 if M[cid] is None else M[cid]) + 5; M[cid] = min(100, m); L["done"].append(dict(c=cid, ts=time.time()))
        L["hist"].append(dict(ts=time.time(), v=E.overall(M))); save()
    for sx in ["Completed", "Currently Learning", "Recommended Next", "Upcoming", "Requires Revision"]:
        cs = [c for c in E.C if S_[c["id"]] == sx]; st.subheader(f"{sx} ({len(cs)})")
        for c in cs:
            r = next((x for x in R if x["c"] == c["id"]), None)
            with st.container(border=True):
                st.markdown(f"**{E.C.index(c) + 1}. {c['name']}** {'📌' if c['id'] in L['pins'] else ''} · {c['diff']} · ~{r['mins'] if r else 15} min · mastery {pct(M[c['id']])}")
                st.progress((M[c["id"]] or 0) / 100)
                if c["pre"]: st.caption("Requires: " + ", ".join(f"{CID[p]['s']} ({pct(M[p])})" for p in c["pre"]))
                if r:
                    with st.expander("Why?"):
                        for x in E.explain(L, r): st.write("- " + x)
                a, b, _ = st.columns([1, 1, 4])
                a.button("Revisit" if sx == "Completed" else "Start", key=f"ps_{c['id']}", on_click=go, args=("Practice & Progress", c["id"]))
                b.button("Mark completed", key=f"pd_{c['id']}", on_click=done, args=(c["id"],))

def practice():
    cid = L["active"] or (R[0]["c"] if R else "intro")
    st.title("Practice & Progress Monitoring")
    cid = st.selectbox("Concept", [c["id"] for c in E.C], format_func=lambda k: CID[k]["name"], index=[c["id"] for c in E.C].index(cid))
    if cid != L["active"]: L["active"] = cid; st.session_state.pop("pq", None)
    qs = sorted([q for q in E.Q if q["c"] == cid], key=lambda q: q["d"])
    pq = st.session_state.get("pq")
    if not pq or pq["cid"] != cid:
        n = sum(1 for a in L["attempts"] if a["c"] == cid and a["src"] == "practice")
        pq = st.session_state.pq = dict(cid=cid, qi=n % len(qs), t0=time.time(), hint=False, sub=False)
    q = qs[pq["qi"]]
    st.write(f"Mastery **{pct(M[cid])}** · {['', 'Beginner', 'Intermediate', 'Advanced'][q['d']]} question")
    ch = st.radio(q["q"], q["o"], index=None, key=f"pa_{cid}_{pq['qi']}_{int(pq['t0'] * 1000)}", disabled=pq["sub"])
    if pq["hint"] and not pq["sub"]: st.info(f"💡 {CID[cid]['hint']} (a hint halves the mastery gain)")
    a, b, c = st.columns(3)
    if a.button("Show hint", disabled=pq["sub"] or pq["hint"]): pq["hint"] = True; st.rerun()
    if b.button("Submit answer", type="primary", disabled=pq["sub"] or ch is None):
        ok = q["o"].index(ch) == q["a"]; old = M[cid]; new = E.upd(old, ok, q["d"], pq["hint"], round(time.time() - pq["t0"]))
        M[cid] = new; L["attempts"].append(dict(c=cid, ok=ok, d=q["d"], hint=pq["hint"], t=round(time.time() - pq["t0"]), ts=time.time(), src="practice", **{"from": old, "to": new}))
        L["hist"].append(dict(ts=time.time(), v=E.overall(M))); pq.update(sub=True, ok=ok); save(); st.rerun()
    if pq["sub"]:
        la = L["attempts"][-1]; nr = E.recs(L)
        (st.success if pq["ok"] else st.error)(f"{'Correct!' if pq['ok'] else 'Not quite.'} {q['e']}  \nMastery {pct(la['from'])} → **{la['to']}%**." +
                                              (f"  \nNew top recommendation: {nr[0]['act']} ({nr[0]['cat']})." if nr else ""))
        if c.button("Next question"): st.session_state.pop("pq", None); st.rerun()
    st.divider(); st.subheader("Progress monitoring")
    A = [a for a in L["attempts"] if a["src"] == "practice"]; rk = sorted([c_ for c_ in E.C if M[c_["id"]] is not None], key=lambda c_: -M[c_["id"]])
    x, y = st.columns(2)
    with x: st.write("**Concept-wise mastery**"); mastery_chart()
    with y: st.write("**Mastery over time**"); hist_chart()
    k = st.columns(5); k[0].metric("Practice answers", len(A)); k[1].metric("Accuracy", f"{round(100 * sum(a['ok'] for a in A) / len(A)) if A else 0}%")
    k[2].metric("Hints used", sum(a["hint"] for a in A)); k[3].metric("Time", f"{sum(a['t'] for a in A)}s"); k[4].metric("Mastered", sum(1 for v in M.values() if v is not None and v >= 75))
    st.write("**Strongest:** " + ", ".join(f"{c_['s']} {M[c_['id']]}%" for c_ in rk[:3]) + "  \n**Weakest:** " + ", ".join(f"{c_['s']} {M[c_['id']]}%" for c_ in rk[-3:][::-1]))
    st.write("**Assessment history:** " + (" → ".join(f"{d['score']}%" for d in L["dh"]) or f"seeded {L['diag']['score']}%" if L["diag"] else "none"))
    if A: st.dataframe(pd.DataFrame([dict(Concept=CID[a["c"]]["s"], Correct=a["ok"], Level=["", "Beg", "Int", "Adv"][a["d"]], Hint=a["hint"], Seconds=a["t"], Mastery=f"{pct(a['from'])} → {a['to']}%") for a in A[-8:][::-1]]), hide_index=True)

def explain():
    st.title("Explainable AI, Feedback & Evaluation"); st.subheader("How Disha Works")
    for col, (t, d) in zip(st.columns(5), [("1. Assess", "Learner completes a diagnostic assessment."), ("2. Analyse", "Performance is evaluated per concept."),
                                          ("3. Map", "Knowledge graph exposes prerequisite gaps."), ("4. Recommend", "Rule-based ranking selects the next activity."),
                                          ("5. Adapt", "Learner model updates after every answer; the path regenerates.")]):
        col.info(f"**{t}**\n\n{d}")
    st.subheader("Explainability dashboard")
    if R:
        r = R[0]; gaps = [c for c in E.C if M[c["id"]] is not None and M[c["id"]] < 60]
        st.write(f"**Current recommendation:** {r['act']} · **{r['cat']}**  \n**Supporting mastery:** {pct(M[r['c']])}  ·  **Diagnostic evidence:** " +
                 (f"{L['diag']['res'][r['c']]['pct']}%" if L["diag"] and r["c"] in L["diag"]["res"] else "not assessed") +
                 "  \n**Identified gaps:** " + (", ".join(f"{g['s']} {M[g['id']]}%" for g in gaps) or "none"))
        for x in E.explain(L, r): st.write("- " + x)
    st.subheader("Methodology: implemented vs simulated")
    c = E.CFG
    st.markdown(f"**Implemented (deterministic):** correct → m′ = m + K·W·f·(100 − m); wrong → m′ = m − K·W·0.5·m; K={c['K']}, W={c['W'][1]}/{c['W'][2]}/{c['W'][3]}, "
                f"f=0.5 with a hint, 0.7 for correct answers under 4 s, prior={c['prior']}. Prerequisite threshold {c['met']}%. Ranking and explanations are rule-based graph traversals.  \n"
                "**Simulated:** resource catalogue, seeded learner histories, evaluation table. **No machine-learning model is trained.**")
    st.subheader("Feedback")
    with st.form("fb"):
        stars = st.feedback("stars"); use = st.radio("Was it useful?", ["Useful", "Not Useful"], horizontal=True)
        clar = st.slider("Explanation clarity", 1, 5, 4); skip = st.selectbox("Activity status / reason for skipping", ["Not skipped", "Completed", "Too easy", "Too difficult", "No time", "Not interested"])
        sug = st.text_area("Suggestions")
        if st.form_submit_button("Submit feedback"):
            L["fb"].append(dict(stars=(stars or 0) + 1, useful=use, clarity=clar, skip=skip, sug=sug, rec=R[0]["c"] if R else None, ts=time.time())); save(); st.success(f"Saved ({len(L['fb'])} total).")
    st.subheader("Adaptive vs Fixed Learning")
    st.warning("SIMULATED DEMONSTRATION DATA — illustrative only. No real experiment was run; no effectiveness or statistical significance is claimed.")
    ev = pd.DataFrame({"Adaptive": [48, 74, 26, 86, 31], "Fixed": [47, 61, 14, 71, 17]}, index=["Pre-test", "Post-test", "Learning gain", "Completion %", "Mastery gain"])
    st.bar_chart(ev); st.dataframe(ev)

{"Dashboard": dash, "Learner Profile": profile, "Course Explorer": courses, "Diagnostic Test": diag, "Knowledge Graph": graph,
 "Recommendations": recommendations, "Learning Path": path, "Practice & Progress": practice, "Explainable AI & Evaluation": explain}[page]()
