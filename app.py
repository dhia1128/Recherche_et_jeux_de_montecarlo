"""Interface graphique : streamlit run app.py"""
import json

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
from app_gantt import gantt
from flowshop import SOLVERS, TAILLARD, taillard


st.set_page_config(page_title="Flow Shop MCS", layout="wide")


SIM_HTML = """
<style>
body{font-family:system-ui,sans-serif;margin:0;padding:10px;background:#fff;color:#1d2330}
button,select{font-size:14px;padding:6px 12px;border:1px solid #c5cad3;border-radius:6px;background:#f5f6f8;cursor:pointer}
.bar{display:flex;gap:8px;align-items:center;flex-wrap:wrap}
#time{flex:1;min-width:160px}
.kpi{margin:10px 0;font-size:15px}
.chip{display:inline-block;min-width:34px;text-align:center;padding:3px 6px;margin:2px;border-radius:5px;font-size:12px;font-weight:600}
.row{display:grid;grid-template-columns:44px 1fr 170px;gap:8px;align-items:center;margin:5px 0}
.queue{min-height:26px;text-align:right;background:#f5f6f8;border-radius:6px;padding:2px}
.machine{border:2px solid #c5cad3;border-radius:8px;padding:5px;height:44px;font-size:12px}
.prog{height:7px;background:#e4e7ec;border-radius:4px;margin-top:5px;overflow:hidden}
.prog div{height:100%}
#gantt{position:relative;border:1px solid #c5cad3;margin-left:44px}
.op{position:absolute;height:18px;font-size:10px;text-align:center;line-height:18px;overflow:hidden}
#cursor{position:absolute;top:0;bottom:0;width:2px;background:#d11}
</style>
<div class="bar">
 <button id="play">▶ Lecture</button><button id="prev">◀ −1</button><button id="next">+1 ▶</button>
 <button id="reset">⟲ Début</button>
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
const color = j => `hsl(${(j*47)%360} 70% 72%)`;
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
      box = `<div class="machine" style="border-color:#2a9d55">⚙️ ${chip(cur)} reste ${Math.ceil(b-t)} / ${b-a}
        <div class="prog"><div style="width:${100*(t-a)/(b-a)}%;background:${color(D.seq[cur])}"></div></div></div>`;
    } else {
      const finished = D.ops[n-1][i][1] <= t;
      box = `<div class="machine" style="background:${finished?"#eef8f0":"#fdecec"}">${finished?"✅ terminée":"⏸️ en attente d'un job"}</div>`;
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
  $("kpi").innerHTML = `⏱️ Temps <b>${now}</b> / ${T} &nbsp; | &nbsp; Machines actives <b>${busy}</b> / ${M}
    &nbsp; | &nbsp; Utilisation <b>${t>0 ? Math.round(100*work/(M*t)) : 0} %</b> &nbsp; | &nbsp; Retard cumulé <b>${late}</b>`;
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

function pause(){ playing = false; $("play").textContent = "▶ Lecture"; }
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
  playing = true; last = null; $("play").textContent = "⏸ Pause"; requestAnimationFrame(frame);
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
    name = st.selectbox("Instance", names, index=names.index(last[0].name) if last else 0)
    inst = taillard(name)

    orders = {}
    if last and last[0].name == name:
        for label, r in last[2].items():
            orders[f"Solution {label} ({last[1]} = {r.value})"] = r.sequence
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
    a.metric("Makespan", ends[-1])
    b.metric("Tardiness totale", int(sum(max(0, e - inst.due[j]) for j, e in zip(seq, ends))))
    c.metric("Meilleur makespan connu", inst.best_known)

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
    st.title("Flow Shop et Monte Carlo Search")

    with st.sidebar:
        name = st.selectbox("Instance", list(TAILLARD))
        objective = st.radio("Objectif", ["makespan", "tardiness"])
        chosen = st.multiselect("Algorithmes", list(SOLVERS), ["neh", "uct", "nrpa", "gnrpa"])
        budget = st.number_input("Budget (évaluations)", 100, 1_000_000, 10_000, 1000)
        seed = st.number_input("Graine", 0, 10_000, 0)
        with st.expander("Paramètres"):
            c = st.slider("UCT : c", 0.0, 2.0, 0.4, 0.1)
            level = st.slider("NRPA/GNRPA : niveau", 1, 3, 2)
            iterations = st.slider("NRPA/GNRPA : itérations", 10, 100, 50, 10)
            alpha = st.slider("NRPA/GNRPA : alpha", 0.1, 2.0, 1.0, 0.1)
            coding = st.selectbox("NRPA/GNRPA : codage", ["successor", "position"])
            beta = st.slider("GNRPA : beta", 0.0, 5.0, 1.0, 0.1)
        run = st.button("Lancer", type="primary", disabled=not chosen)

    if run:
        inst = taillard(name)
        params = {"uct": dict(c=c)}
        params["nrpa"] = dict(level=level, iterations=iterations, alpha=alpha, coding=coding)
        params["gnrpa"] = dict(params["nrpa"], beta=beta)
        results = {}
        bar = st.progress(0.0, "Calcul en cours")
        for k, label in enumerate(chosen):
            solver = SOLVERS[label](inst, budget=int(budget), seed=int(seed),
                                    objective=objective, **params.get(label, {}))
            results[label] = solver.solve()
            bar.progress((k + 1) / len(chosen), f"{label} terminé")
        bar.empty()
        st.session_state["last"] = (inst, objective, results)

    if "last" not in st.session_state:
        st.info("Choisissez les réglages à gauche, puis cliquez sur « Lancer ».")
        st.stop()

    inst, objective, results = st.session_state["last"]
    st.subheader(f"{inst.name} : {inst.n} jobs, {inst.m} machines, objectif {objective}")

    rows = []
    for label, r in results.items():
        row = {"algorithme": label, "valeur": r.value}
        if objective == "makespan":
            row["RPD (%)"] = round(100 * (r.value - inst.best_known) / inst.best_known, 2)
        row.update({"évaluations": r.evaluations, "temps (s)": round(r.time, 2)})
        rows.append(row)
    table = pd.DataFrame(rows).sort_values("valeur")
    st.dataframe(table, hide_index=True)
    st.caption("Le temps du premier lancement peut inclure la compilation Numba.")

    st.subheader("Convergence")
    fig, ax = plt.subplots(figsize=(10, 4))
    for label, r in results.items():
        x, y = zip(*r.history)
        ax.step([*x, r.evaluations], [*y, y[-1]], where="post", marker=".", label=label)
    ax.set_xscale("log")
    ax.set_xlabel("évaluations")
    ax.set_ylabel("meilleure valeur")
    ax.legend()
    st.pyplot(fig)

    st.subheader("Diagramme de Gantt")
    label = st.selectbox("Solution à afficher", table["algorithme"])
    st.pyplot(gantt(inst, results[label].sequence))
    st.write("Séquence :", " → ".join(str(j + 1) for j in results[label].sequence))
    plt.close("all")


CONCEPTS_HTML = """
<style>
:root{--text-secondary:#5b6270;--bg-neutral:#f2f3f6;--bg-accent:#dcecfb;--surface-2:#fff;--radius:8px}
body{font-family:system-ui,sans-serif;margin:0;padding:10px;background:#fff;color:#1d2330}
button{font-size:13px;padding:5px 11px;border:1px solid #c5cad3;border-radius:8px;background:#fff;cursor:pointer}
.ts{font-size:12px;fill:#5b6270}
</style>
<div id="map"></div>
<div id="def" aria-live="polite" style="background:var(--bg-neutral);border-radius:8px;padding:12px;margin:12px 0;min-height:56px;font-size:14px"></div>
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


def page_apropos():
    st.title("À propos du projet")
    st.header("Position du problème")
    st.markdown("""
Dans un atelier de type **Flow Shop**, des jobs passent tous par les mêmes machines,
dans le même ordre : M1, puis M2, etc. Chaque machine traite un seul job à la fois.
Un mauvais ordre de passage crée des temps morts et allonge la production.

**La question :** dans quel ordre lancer les jobs pour terminer le plus tôt possible
(minimiser le **makespan**), ou pour limiter les retards (**tardiness totale**) ?

**La difficulté :** avec 20 jobs, il existe déjà environ 2,4 × 10¹⁸ ordres possibles.
On ne peut pas tous les tester, et dès 3 machines le problème du makespan est NP-difficile.

**Notre approche :** voir la construction de l'ordre comme un jeu à un joueur, où chaque
coup ajoute un job, puis comparer des méthodes Monte Carlo (UCT, NMCS, NRPA, GNRPA) à
des méthodes classiques (NEH, recuit simulé, Iterated Greedy) avec le même budget.
""")
    st.header("Les concepts en interactif")
    st.caption("Cliquez sur un concept, puis faites varier la graine et le budget. "
               "Démonstration sur un petit exemple (6 jobs, 3 machines) avec une recherche aléatoire.")
    if hasattr(st, "iframe"):
        st.iframe(CONCEPTS_HTML, height=640)
    else:
        components.html(CONCEPTS_HTML, height=640, scrolling=True)


st.navigation([
    st.Page(page_resultats, title="Comparaison des algorithmes", icon="📊", default=True),
    st.Page(page_simulation, title="Simulation de l'atelier", icon="🏭"),
    st.Page(page_apropos, title="À propos", icon="ℹ️"),
]).run()