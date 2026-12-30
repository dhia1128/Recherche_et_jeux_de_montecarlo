"""Interface graphique : streamlit run app.py"""
import json

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
from app_gantt import gantt
from flowshop import SOLVERS, TAILLARD, taillard


st.set_page_config(page_title="Flow Shop MCS", layout="wide")
st.markdown("""<style>
.block-container{max-width:1180px;padding-top:4.5rem}
h1{font-size:1.7rem!important}
h2{font-size:1.25rem!important}
h3{font-size:1.05rem!important}
[data-testid="stMetricValue"]{font-size:1.5rem;font-variant-numeric:tabular-nums}
</style>""", unsafe_allow_html=True)

NOMS = {"random": "Aléatoire", "neh": "NEH", "sa": "Recuit simulé", "ig": "Iterated Greedy",
        "uct": "UCT", "nmcs1": "NMCS niveau 1", "nmcs2": "NMCS niveau 2", "nrpa": "NRPA",
        "gnrpa": "GNRPA", "nrpa_l3": "NRPA niveau 3", "gnrpa_l3": "GNRPA niveau 3"}
OBJECTIFS = {"makespan": "Makespan", "tardiness": "Retard total"}


def nom(label):
    return NOMS.get(label, label)


def description_instance(name):
    n, m, _, best = TAILLARD[name]
    return f"{name} : {n} jobs, {m} machines (meilleur connu {best})"


SIM_HTML = """
<style>
body{font-family:system-ui,sans-serif;margin:0;padding:10px;background:#fff;color:#1d2330}
button,select{font-size:14px;padding:6px 12px;border:1px solid #c5cad3;border-radius:2px;background:#f5f6f8;cursor:pointer}
input{accent-color:#1f4e79}
.bar{display:flex;gap:8px;align-items:center;flex-wrap:wrap}
#time{flex:1;min-width:160px}
.kpi{margin:12px 0;padding:8px 0;border-block:1px solid #d5d9dd;font-size:15px;font-variant-numeric:tabular-nums}
.sep{display:inline-block;width:28px}
.chip{display:inline-block;min-width:34px;text-align:center;padding:3px 6px;margin:2px;border-radius:2px;font-size:12px;font-weight:600}
.row{display:grid;grid-template-columns:44px 1fr 170px;gap:8px;align-items:center;margin:5px 0}
.queue{min-height:26px;text-align:right;background:#f5f6f8;border-radius:2px;padding:2px}
.machine{border:2px solid #c5cad3;border-radius:2px;padding:5px;height:44px;font-size:12px}
.prog{height:7px;background:#e4e7ec;border-radius:2px;margin-top:5px;overflow:hidden}
.prog div{height:100%}
#gantt{position:relative;border:1px solid #c5cad3;margin-left:44px}
.op{position:absolute;height:18px;font-size:10px;text-align:center;line-height:18px;overflow:hidden}
#cursor{position:absolute;top:0;bottom:0;width:2px;background:#d11}
</style>
<div class="bar">
 <button id="play">Lecture</button><button id="prev">−1</button><button id="next">+1</button>
 <button id="reset">Début</button>
 <select id="speed"><option value="2">Lent</option><option value="10" selected>Normal</option>
 <option value="40">Rapide</option><option value="150">Très rapide</option></select>
 <input id="time" type="range" min="0" step="1" value="0">
</div>
<div class="kpi" id="kpi"></div>
<div><b>Ordre de passage :</b> <span id="order"></span></div>
<div class="row"><b></b><b style="text-align:right">File d'attente (le prochain à droite)</b><b>Machine</b></div>
<div id="machines"></div>
<div><b>Jobs terminés :</b> <span id="done"></span></div>
<h4>Planning (la ligne rouge est l'instant présent)</h4>
<div id="gantt"></div>
<script>
const D = __DATA__;
const $ = id => document.getElementById(id);
const M = D.ops[0].length, T = Math.max(...D.ops.map(o => o[M-1][1]));
const color = j => `hsl(${(j*47)%360} 34% 76%)`;
const chip = (k, extra="") => `<span class="chip" style="background:${color(D.seq[k])};${extra}">J${D.seq[k]+1}</span>`;
let t = 0, playing = false, last = null;
$("time").max = T;

function draw(){
  const n = D.seq.length, now = Math.floor(t);
  let html = "", busy = 0, work = 0;
  for(let i=0;i<M;i++){
    let cur = -1, queue = [];
    for(let k=0;k<n;k++){
      const [a,b] = D.ops[k][i];
      work += Math.max(0, Math.min(t,b) - a);
      if(a <= t && t < b) cur = k;
      else if(a > t && (i === 0 || D.ops[k][i-1][1] <= t)) queue.push(k);
    }
    const shown = queue.slice(0,12).reverse().map(k => chip(k)).join("");
    const more = queue.length > 12 ? `+${queue.length-12} … ` : "";
    let box;
    if(cur >= 0){
      busy++;
      const [a,b] = D.ops[cur][i];
      box = `<div class="machine" style="border-color:#1f4e79">${chip(cur)} reste ${Math.ceil(b-t)} / ${b-a}
        <div class="prog"><div style="width:${100*(t-a)/(b-a)}%;background:${color(D.seq[cur])}"></div></div></div>`;
    } else {
      const finished = D.ops[n-1][i][1] <= t;
      box = `<div class="machine" style="background:${finished?"#eef1f3":"#f6f1e6"}">${finished?"terminée":"en attente d'un job"}</div>`;
    }
    html += `<div class="row"><b>M${i+1}</b><div class="queue">${more}${shown}</div>${box}</div>`;
  }
  $("machines").innerHTML = html;
  let order = "", done = "", late = 0;
  for(let k=0;k<n;k++){
    const start = D.ops[k][0][0], end = D.ops[k][M-1][1], due = D.due[D.seq[k]];
    order += chip(k, t >= end ? "opacity:.3" : t >= start ? "outline:2px solid #222" : "");
    if(t >= end){ const isLate = end > due; if(isLate) late += end - due;
      done += chip(k, isLate ? "outline:2px solid #d11" : "") ; }
  }
  $("order").innerHTML = order;
  $("done").innerHTML = done || "aucun pour l'instant";
  $("kpi").innerHTML = `Temps <b>${now}</b> / ${T} <span class="sep"></span> Machines actives <b>${busy}</b> / ${M} <span class="sep"></span> Utilisation <b>${t>0 ? Math.round(100*work/(M*t)) : 0} %</b> <span class="sep"></span> Retard cumulé <b>${late}</b>`;
  $("cursor").style.left = `${100*t/T}%`;
  $("time").value = now;
}

let g = "";
for(let k=0;k<D.seq.length;k++) for(let i=0;i<M;i++){
  const [a,b] = D.ops[k][i];
  g += `<div class="op" title="J${D.seq[k]+1} sur M${i+1} : ${a} → ${b} (durée ${b-a})"
    style="left:${100*a/T}%;width:${100*(b-a)/T}%;top:${i*20+1}px;background:${color(D.seq[k])}">J${D.seq[k]+1}</div>`;
}
for(let i=0;i<M;i++) g += `<b style="position:absolute;left:-34px;top:${i*20+2}px;font-size:12px">M${i+1}</b>`;
$("gantt").innerHTML = g + '<div id="cursor"></div>';
$("gantt").style.height = `${M*20}px`;

function pause(){ playing = false; $("play").textContent = "Lecture"; }
function set(v){ t = Math.max(0, Math.min(T, v)); draw(); }
function frame(ts){
  if(!playing) return;
  if(last !== null) set(t + (ts-last)/1000 * Number($("speed").value));
  last = ts;
  if(t >= T) pause(); else requestAnimationFrame(frame);
}
$("play").onclick = () => {
  if(playing) return pause();
  if(t >= T) t = 0;
  playing = true; last = null; $("play").textContent = "Pause"; requestAnimationFrame(frame);
};
$("prev").onclick = () => { pause(); set(Math.ceil(t)-1); };
$("next").onclick = () => { pause(); set(Math.floor(t)+1); };
$("reset").onclick = () => { pause(); set(0); };
$("time").oninput = e => { pause(); set(Number(e.target.value)); };
draw();
</script>
"""


def schedule(p, seq):
    """(début, fin) de chaque opération, dans l'ordre de la séquence."""
    free = [0] * p.shape[1]
    ops = []
    for job in seq:
        t, row = 0, []
        for i in range(p.shape[1]):
            start = max(t, free[i])
            t = free[i] = start + int(p[job, i])
            row.append((start, t))
        ops.append(row)
    return ops


def page_simulation():
    st.title("Simulation de l'atelier")
    st.write("Chaque job passe par M1, puis M2, etc. L'ordre des jobs est le même sur toutes les machines.")
    last = st.session_state.get("last")
    names = list(TAILLARD)
    name = st.selectbox("Instance", names, index=names.index(last[0].name) if last else 0,
                        format_func=description_instance)
    inst = taillard(name)
    st.caption(description_instance(name))

    orders = {}
    if last and last[0].name == name:
        for label, r in last[2].items():
            orders[f"{nom(label)} : {OBJECTIFS[last[1]].lower()} {r.value}"] = r.sequence
    orders["Heuristique NEH"] = SOLVERS["neh"](inst, budget=1).solve().sequence
    orders["Ordre naïf (1, 2, 3, …)"] = list(range(inst.n))
    orders["Mon propre ordre"] = None
    choice = st.selectbox("Ordre à simuler", list(orders))
    seq = orders[choice]
    if seq is None:
        text = st.text_input("Numéros des jobs, séparés par des espaces",
                             " ".join(str(j + 1) for j in range(inst.n)))
        try:
            seq = [int(x) - 1 for x in text.replace(",", " ").split()]
        except ValueError:
            seq = []
        if sorted(seq) != list(range(inst.n)):
            st.error(f"Saisissez chaque numéro de 1 à {inst.n} exactement une fois.")
            return

    ops = schedule(inst.p, seq)
    ends = [row[-1][1] for row in ops]
    a, b, c = st.columns(3)
    a.metric("Makespan", ends[-1], border=True)
    b.metric("Retard total", int(sum(max(0, e - inst.due[j]) for j, e in zip(seq, ends))), border=True)
    c.metric("Meilleur makespan connu", inst.best_known, border=True)

    data = {"seq": [int(j) for j in seq], "ops": ops, "due": [int(d) for d in inst.due]}
    html = SIM_HTML.replace("__DATA__", json.dumps(data))
    height = 330 + 80 * inst.m
    if hasattr(st, "iframe"):          # versions récentes de Streamlit
        st.iframe(html, height=height)
    else:
        components.html(html, height=height, scrolling=True)

    with st.expander("Durées des opérations et dates dues"):
        table = pd.DataFrame(inst.p, columns=[f"M{i + 1}" for i in range(inst.m)],
                             index=[f"J{j + 1}" for j in range(inst.n)])
        table["date due"] = inst.due
        st.dataframe(table)


def page_resultats():
    st.title("Comparaison des algorithmes")
    st.caption("Flow shop de permutation, instances de Taillard")

    with st.sidebar:
        st.subheader("Problème")
        name = st.selectbox("Instance", list(TAILLARD), format_func=description_instance)
        st.caption(description_instance(name))
        objective = st.radio("Objectif", list(OBJECTIFS), format_func=OBJECTIFS.get, horizontal=True)
        st.subheader("Recherche")
        chosen = st.multiselect("Algorithmes", list(SOLVERS), ["neh", "uct", "nrpa", "gnrpa"], format_func=nom)
        budget = st.number_input("Budget (évaluations)", 100, 1_000_000, 10_000, 1000)
        seed = st.number_input("Graine", 0, 10_000, 0)
        with st.expander("Paramètres"):
            c = st.slider("UCT : c", 0.0, 2.0, 0.4, 0.1)
            level = st.slider("NRPA/GNRPA : niveau", 1, 3, 2)
            iterations = st.slider("NRPA/GNRPA : itérations", 10, 100, 50, 10)
            alpha = st.slider("NRPA/GNRPA : alpha", 0.1, 2.0, 1.0, 0.1)
            coding = st.selectbox("NRPA/GNRPA : codage", ["successor", "position"])
            beta = st.slider("GNRPA : beta", 0.0, 5.0, 1.0, 0.1)
        run = st.button("Lancer la comparaison", type="primary", disabled=not chosen)

    if run:
        inst = taillard(name)
        params = {"uct": dict(c=c)}
        params["nrpa"] = dict(level=level, iterations=iterations, alpha=alpha, coding=coding)
        params["gnrpa"] = dict(params["nrpa"], beta=beta)
        # les variantes _l3 gardent leur niveau et leur nombre d'itérations
        params["nrpa_l3"] = dict(alpha=alpha, coding=coding)
        params["gnrpa_l3"] = dict(params["nrpa_l3"], beta=beta)
        results = {}
        bar = st.progress(0.0, "Calcul en cours")
        for k, label in enumerate(chosen):
            solver = SOLVERS[label](inst, budget=int(budget), seed=int(seed),
                                    objective=objective, **params.get(label, {}))
            results[label] = solver.solve()
            bar.progress((k + 1) / len(chosen), f"{nom(label)} terminé")
        bar.empty()
        st.session_state["last"] = (inst, objective, results)

    if "last" not in st.session_state:
        st.info("Choisissez une instance et des algorithmes, puis lancez la comparaison.")
        st.stop()

    inst, objective, results = st.session_state["last"]
    st.subheader(f"{inst.name} : {inst.n} jobs, {inst.m} machines, {OBJECTIFS[objective].lower()}")

    rows = []
    for label, r in results.items():
        row = {"algorithme": label, "valeur": r.value}
        if objective == "makespan":
            row["RPD (%)"] = round(100 * (r.value - inst.best_known) / inst.best_known, 2)
        row.update({"évaluations": r.evaluations, "temps (s)": round(r.time, 2)})
        rows.append(row)
    table = pd.DataFrame(rows).sort_values("valeur")

    best = table.iloc[0]
    k1, k2, k3 = st.columns(3)
    k1.metric("Meilleure valeur", int(best["valeur"]), border=True)
    k2.metric("Obtenue par", nom(best["algorithme"]), border=True)
    if objective == "makespan":
        k3.metric("Meilleur connu", inst.best_known, border=True)

    tab_table, tab_conv, tab_gantt = st.tabs(["Résultats", "Convergence", "Planning"])
    with tab_table:
        st.dataframe(
            table.assign(algorithme=table["algorithme"].map(nom)),
            hide_index=True,
            column_config={
                "algorithme": "Algorithme",
                "valeur": OBJECTIFS[objective],
                "RPD (%)": st.column_config.NumberColumn("Écart au meilleur (%)", format="%.2f"),
                "évaluations": st.column_config.NumberColumn("Évaluations", format="%d"),
                "temps (s)": st.column_config.NumberColumn("Temps (s)", format="%.2f"),
            },
        )
        st.caption("Le temps du premier lancement peut inclure la compilation Numba.")
    with tab_conv:
        fig, ax = plt.subplots(figsize=(10, 4))
        for label, r in results.items():
            x, y = zip(*r.history)
            ax.step([*x, r.evaluations], [*y, y[-1]], where="post", label=nom(label))
        ax.set_xscale("log")
        ax.set_xlabel("évaluations")
        ax.set_ylabel("meilleure valeur")
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", color="#e3e6e9")
        ax.legend(frameon=False)
        st.pyplot(fig)
    with tab_gantt:
        label = st.selectbox("Solution à afficher", table["algorithme"], format_func=nom)
        st.pyplot(gantt(inst, results[label].sequence))
        st.write("Séquence :", ", ".join(str(j + 1) for j in results[label].sequence))
    plt.close("all")


CONCEPTS_HTML = """
<style>
:root{--text-secondary:#5b6270;--bg-neutral:#f2f3f6;--bg-accent:#dcecfb;--surface-2:#fff;--radius:2px}
body{font-family:system-ui,sans-serif;margin:0;padding:10px;background:#fff;color:#1d2330}
button{font-size:13px;padding:5px 11px;border:1px solid #c5cad3;border-radius:2px;background:#fff;cursor:pointer}
.ts{font-size:12px;fill:#5b6270}
</style>
<div id="map"></div>
<div id="def" aria-live="polite" style="background:var(--bg-neutral);border-radius:2px;padding:12px;margin:12px 0;min-height:56px;font-size:14px"></div>
<div style="display:flex;gap:16px;flex-wrap:wrap;font-size:13px">
<label for="s">Graine <input type="range" id="s" min="0" max="9" value="0"> <b id="so"></b></label>
<label for="b">Budget <input type="range" id="b" min="1" max="200" value="10"> <b id="bo"></b></label>
</div>
<div id="res" style="font-size:14px;margin:8px 0"></div>
<svg id="g" width="100%" viewBox="0 0 640 100"></svg>
<svg id="h" width="100%" viewBox="0 0 640 110"></svg>
<script>
const groups=[["Le problème",[
["Instance","Un exemple précis du problème : les jobs, les machines et toutes les durées. Ici : 6 jobs et 3 machines."],
["Job","Une pièce à fabriquer. Elle passe sur M1, puis M2, puis M3."],
["Machine","Un poste de travail qui traite un seul job à la fois."],
["Séquence","L'ordre de passage des jobs, identique sur toutes les machines."]]],
["La qualité",[
["Makespan","Le moment où le dernier job sort de la dernière machine. Plus petit = meilleur."],
["Tardiness","La somme des retards par rapport aux dates dues. Elle n'est pas calculée dans cette démonstration."],
["RPD","Écart en % avec la meilleure valeur connue : 100 × (C − meilleur) / meilleur."]]],
["La recherche",[
["Graine","Le nombre qui fixe le hasard. Même graine et mêmes réglages = même résultat."],
["Budget","Le nombre de séquences complètes qu'un algorithme a le droit d'évaluer."],
["Playout","Compléter une séquence au hasard jusqu'à la fin, puis l'évaluer."],
["Politique","Les poids qui rendent certains choix plus probables. NRPA les apprend."],
["Biais","Une aide heuristique ajoutée à la politique dans GNRPA."]]]];
const $=i=>document.getElementById(i);
let sel;
groups.forEach(([title,items])=>{
  const row=document.createElement("div");
  row.style.cssText="display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin:6px 0";
  row.innerHTML=`<span style="width:100px;font-size:13px;color:var(--text-secondary)">${title}</span>`;
  items.forEach(([n,d])=>{
    const x=document.createElement("button"); x.textContent=n;
    x.onclick=()=>{ if(sel) sel.style.background=""; sel=x; x.style.background="var(--bg-accent)";
      $("def").innerHTML=`<b>${n}</b><br>${d}`; };
    row.appendChild(x);
  });
  $("map").appendChild(row);
});
document.querySelector("#map button").click();
const P=[[5,9,8],[9,3,10],[9,4,5],[4,8,8],[3,5,6],[7,2,3]];
const col=["#7F77DD","#1D9E75","#D85A30","#D4537E","#378ADD","#BA7517"];
function sched(q){const f=[0,0,0],ops=[];q.forEach(j=>{let t=0;for(let i=0;i<3;i++){const a=Math.max(t,f[i]);t=f[i]=a+P[j][i];ops.push([j,i,a,t])}});return{ops,c:f[2]}}
function rng(a){return()=>{a=(a+0x6D2B79F5)|0;let t=Math.imul(a^a>>>15,1|a);t^=t+Math.imul(t^t>>>7,61|t);return((t^t>>>14)>>>0)/4294967296}}
function run(){
  const s=+$("s").value,B=+$("b").value,r=rng(s+1); $("so").textContent=s; $("bo").textContent=B;
  let best=1e9,bq,hist=[];
  for(let k=0;k<B;k++){
    const q=[0,1,2,3,4,5];
    for(let i=5;i>0;i--){const j=Math.floor(r()*(i+1));[q[i],q[j]]=[q[j],q[i]]}
    const c=sched(q).c; if(c<best){best=c;bq=q} hist.push(best);
  }
  $("res").innerHTML=`Meilleur ordre : <b>${bq.map(j=>"J"+(j+1)).join(" → ")}</b> — makespan <b>${best}</b>`;
  const w=590/best;
  $("g").innerHTML=[0,1,2].map(i=>`<text class="ts" x="0" y="${i*32+20}">M${i+1}</text>`).join("")+
    sched(bq).ops.map(([j,i,a,b])=>`<rect x="${40+a*w}" y="${i*32+4}" width="${(b-a)*w}" height="24" rx="3" fill="${col[j]}" stroke="#fff"/><text x="${40+(a+b)*w/2}" y="${i*32+20}" text-anchor="middle" font-size="11" fill="#fff">J${j+1}</text>`).join("");
  const hi=Math.max(...hist),lo=Math.min(...hist),x=k=>40+590*k/Math.max(B-1,1),y=v=>18+(hi-v)/Math.max(hi-lo,1)*68;
  let pts=hist.map((v,k)=>`${x(k)},${y(v)}`).join(" "); if(B===1) pts+=` 630,${y(hist[0])}`;
  $("h").innerHTML=`<polyline points="${pts}" fill="none" stroke="#378ADD" stroke-width="2"/><text class="ts" x="0" y="${y(hi)+4}">${hi}</text>${lo<hi?`<text class="ts" x="0" y="${y(lo)+4}">${lo}</text>`:""}<text class="ts" x="630" y="106" text-anchor="end">évaluations : ${B} (meilleur makespan trouvé)</text>`;
}
$("s").oninput=$("b").oninput=run; run();
</script>
"""


def _svg(h, corps):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 {h}" width="640" height="{h}" '
            'font-family="sans-serif" font-size="14" text-anchor="middle">'
            f'<rect width="640" height="{h}" fill="#ffffff"/>{corps}</svg>')


def _boite(x, y, texte, l=140, fort=False):
    fond, trait = ("#dcecfb", "#1f4e79") if fort else ("#f3f4f5", "#b9bfc8")
    return (f'<rect x="{x - l / 2}" y="{y}" width="{l}" height="36" rx="3" fill="{fond}" stroke="{trait}"/>'
            f'<text x="{x}" y="{y + 23}" fill="#1c2126">{texte}</text>')


def _fleche(x1, y1, x2, y2):
    dx, dy = x2 - x1, y2 - y1
    d = (dx * dx + dy * dy) ** 0.5
    ux, uy = dx / d, dy / d
    bx, by = x2 - 8 * ux, y2 - 8 * uy
    return (f'<line x1="{x1}" y1="{y1}" x2="{bx}" y2="{by}" stroke="#5b6270"/>'
            f'<polygon points="{x2},{y2} {bx - 4 * uy},{by + 4 * ux} {bx + 4 * uy},{by - 4 * ux}" fill="#5b6270"/>')


METHODES = {
    "UCT": (
        "UCT construit un arbre. Il revient souvent dans les branches qui donnent de bons "
        "résultats, sans abandonner les autres.",
        _svg(330,
             _boite(320, 10, "Début") + _fleche(320, 46, 170, 80) + _fleche(320, 46, 320, 80)
             + _fleche(320, 46, 470, 80) + _boite(170, 80, "J1") + _boite(320, 80, "J2", fort=True)
             + _boite(470, 80, "J3") + _fleche(320, 116, 320, 150)
             + _boite(320, 150, "J2, J3", fort=True) + _fleche(320, 186, 320, 230)
             + _boite(320, 230, "J2, J3, J1 : 40", 180)
             + '<g fill="#5b6270" text-anchor="start"><text x="480" y="173">2. Expansion</text>'
               '<text x="400" y="213">3. Fin au hasard</text></g>'
             + '<text x="550" y="60" fill="#5b6270">1. Sélection</text>'
             + '<text x="320" y="305" fill="#1c2126">4. Le score remonte dans l’arbre, puis on recommence</text>'),
    ),
    "NMCS": (
        "Avant chaque coup, NMCS essaie chaque job et complète la séquence. Il suit la meilleure "
        "séquence mémorisée (la plus petite valeur). Au niveau 2, chaque essai est un NMCS de niveau 1.",
        _svg(270,
             _boite(320, 10, "Séquence vide", 160)
             + "".join(_fleche(320, 46, x, 80) + _boite(x, 80, f"Essayer {j}") + _fleche(x, 116, x, 150)
                       + _boite(x, 150, f"score {s}", fort=s == 40)
                       for x, j, s in ((120, "J1", 46), (320, "J2", 40), (520, "J3", 44)))
             + _fleche(320, 186, 320, 220) + _boite(320, 220, "Jouer J2, puis recommencer", 250, True)),
    ),
    "NRPA": (
        "NRPA apprend une politique : des poids qui rendent certains choix plus probables. "
        "Il renforce les choix de la meilleure séquence trouvée. Ces recherches sont imbriquées par niveaux.",
        _svg(170,
             _boite(100, 30, "Politique (poids)", 160, True) + _fleche(180, 48, 240, 48)
             + _boite(320, 30, "Tirer une séquence", 160) + _fleche(400, 48, 460, 48)
             + _boite(540, 30, "Garder le record", 160)
             + '<polyline points="540,66 540,110 100,110 100,76" fill="none" stroke="#5b6270"/>'
             + _fleche(100, 77, 100, 66)
             + '<text x="320" y="135" fill="#1c2126">Renforcer les choix du record</text>'),
    ),
    "GNRPA": (
        "GNRPA est un NRPA avec un biais : un job qui fait attendre les machines devient moins probable.",
        _svg(220,
             '<text x="160" y="25" fill="#1c2126">Job A : M2 attend</text>'
             '<text x="480" y="25" fill="#1c2126">Job B : peu d’attente</text>'
             '<g fill="#b9bfc8"><rect x="60" y="45" width="140" height="24"/>'
             '<rect x="380" y="45" width="40" height="24"/></g>'
             '<g fill="#f5c4b3"><rect x="60" y="75" width="140" height="24"/>'
             '<rect x="380" y="75" width="40" height="24"/></g>'
             '<g fill="#1f4e79"><rect x="200" y="75" width="60" height="24"/>'
             '<rect x="420" y="75" width="130" height="24"/></g>'
             '<g fill="#5b6270"><text x="40" y="62">M1</text><text x="40" y="92">M2</text>'
             '<text x="360" y="62">M1</text><text x="360" y="92">M2</text></g>'
             '<text x="130" y="92" fill="#1c2126">temps mort</text>'
             + _boite(160, 120, "Moins probable", 170) + _boite(480, 120, "Plus probable", 170, True)
             + '<text x="320" y="195" fill="#1c2126">score = poids appris − beta × temps mort / durée moyenne</text>'),
    ),
}


def section_methodes():
    st.header("Les méthodes Monte Carlo")
    st.caption("Schémas simplifiés : les valeurs sont des exemples, pas des résultats.")
    for onglet, (texte, dessin) in zip(st.tabs(list(METHODES)), METHODES.values()):
        with onglet:
            gauche, droite = st.columns([1, 2], gap="large")
            gauche.write(texte)
            droite.image(dessin)


def page_apropos():
    st.title("À propos")
    st.header("Position du problème")
    st.markdown("""
Dans un atelier de type Flow Shop, des jobs passent tous par les mêmes machines,
dans le même ordre : M1, puis M2, etc. Chaque machine traite un seul job à la fois.
Un mauvais ordre de passage crée des temps morts et allonge la production.

La question : dans quel ordre lancer les jobs pour terminer le plus tôt possible
(minimiser le makespan), ou pour limiter les retards (tardiness totale) ?

La difficulté : avec 20 jobs, il existe déjà environ 2,4 × 10¹⁸ ordres possibles.
On ne peut pas tous les tester, et dès 3 machines le problème du makespan est NP-difficile.

Notre approche : voir la construction de l'ordre comme un jeu à un joueur, où chaque
coup ajoute un job, puis comparer des méthodes Monte Carlo (UCT, NMCS, NRPA, GNRPA) à
des méthodes classiques (NEH, recuit simulé, Iterated Greedy) avec le même budget.
""")
    section_methodes()
    st.header("Les concepts en interactif")
    st.caption("Cliquez sur un concept, puis faites varier la graine et le budget. "
               "Démonstration sur un petit exemple (6 jobs, 3 machines) avec une recherche aléatoire.")
    if hasattr(st, "iframe"):
        st.iframe(CONCEPTS_HTML, height=640)
    else:
        components.html(CONCEPTS_HTML, height=640, scrolling=True)


st.navigation([
    st.Page(page_resultats, title="Comparaison", default=True),
    st.Page(page_simulation, title="Simulation"),
    st.Page(page_apropos, title="À propos"),
], position="top").run()