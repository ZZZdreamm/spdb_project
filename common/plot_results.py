"""Render results/charts as PNG figures and one vector PDF. Requires matplotlib and numpy."""
import csv
from collections import defaultdict
from pathlib import Path
from statistics import mean, median

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.colors import TwoSlopeNorm
from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter

ROOT = Path(__file__).resolve().parents[1] / "results"
OUT = ROOT / "charts"
OUT.mkdir(exist_ok=True)
DB = {"postgres": "PostGIS", "mysql": "MySQL", "mongodb": "MongoDB"}
COLOR = dict(zip(DB, ["#24639c", "#b85218", "#15836c"]))
MARK = dict(zip(DB, ["o", "s", "^"]))
SCALES = [10, 25, 50, 100]
LABEL = dict(zip("Q1a Q1b Q2a Q2b Q3a Q3b Q4a Q4b Q5a Q5b Q6 Q7a Q7b Q7c".split(), [
    "Areas containing a point", "Roads within 5 m", "Roads crossing a segment", "Areas intersecting a 1 km square",
    "POIs inside a 4 km square", "Buildings inside a land-use polygon", "Ten nearest restaurants", "Restaurants within 500 m",
    "Total building area in a window", "Ten largest buildings", "Roads within 1 km, by distance", "Restaurants around each school",
    "Nearest road to each pharmacy", "POIs inside each building"]))
Q = list(LABEL)
FULL = [f"{q}   {LABEL[q]}" for q in Q]
summary, counts, samples = {}, {}, defaultdict(list)
for db in DB:
    with (ROOT / db / "summary.csv").open() as f:
        for r in csv.DictReader(f):
            summary[db, int(r["scale"]), r["variant"], r["query"]] = r
    with (ROOT / db / "results.csv").open() as f:
        for r in csv.DictReader(f):
            key = db, int(r["scale"]), r["variant"], r["query"]
            if int(r["rows"]) < 0:
                raise ValueError(f"Timeout in {key}: review distributions before plotting")
            i, run = int(r["param_idx"]), int(r["run"])
            samples[key].append((i, run, float(r["time_ms"])))
            if run == 1 and r["rep"] == "0" and r["variant"] == "idx":
                counts[db, key[1], key[3], i] = int(r["rows"])


def value(db, scale, q, variant="idx", field="runmed_ms"):
    return float(summary[db, scale, variant, q][field])


plt.rcParams.update({"font.size": 10, "text.color": "#172e41", "axes.labelcolor": "#374e5f",
                     "axes.edgecolor": "#aec0ca", "axes.spines.top": False, "axes.spines.right": False,
                     "axes.axisbelow": True, "grid.color": "#dce4e8", "pdf.fonttype": 42})


def page(title, subtitle):
    fig = plt.figure(figsize=(14, 8.6), facecolor="white")
    fig.text(.055, .95, "WARSAW  /  SPATIAL DATABASE BENCHMARK", color="#3f6977", weight="bold", size=10)
    fig.text(.055, .892, title, size=24, weight="bold")
    fig.text(.055, .85, subtitle, size=12)
    return fig


def legend(fig):
    handles = [Line2D([], [], color=COLOR[d], marker=MARK[d], label=DB[d]) for d in DB]
    fig.legend(handles=handles, loc="upper right", bbox_to_anchor=(.96,.98), ncol=3, frameon=False)


def save(fig, pdf, name, note):
    fig.text(.055, .035, note, fontsize=9, color="#42596a")
    fig.savefig(OUT / (name + ".png"), dpi=150)
    pdf.savefig(fig)
    plt.close(fig)


def human(x, _=None):
    return f"{x:,.3g}" if x < 1 else f"{x:,.0f}"


def heat(fig, data, cols, cmap, norm, fmt, left=.33):
    ax = fig.add_axes([left,.115,.945-left,.66])
    ax.imshow(data, cmap=cmap, norm=norm, aspect="auto")
    ax.set_xticks(range(len(cols)), cols)
    ax.xaxis.tick_top()
    ax.set_yticks(range(len(Q)), FULL)
    ax.tick_params(length=0, pad=8)
    for (i,j), v in np.ndenumerate(data):
        rgb = plt.get_cmap(cmap)(norm(v))[:3]
        ink = "white" if np.dot(rgb,[.21,.72,.07]) < .49 else "#132b38"
        ax.text(j,i,fmt(v),ha="center",va="center",color=ink,weight="bold")
    for spine in ax.spines.values():
        spine.set_visible(False)


def matched_time(db, q, variant):
    runs = defaultdict(list)
    for i, run, t in samples[db,10,variant,q]:
        if i < 10:
            runs[run].append(t)
    return median(mean(ts) for ts in runs.values())


with PdfPages(OUT / "spatial-benchmark.pdf") as pdf:
    groups = [
        ("Point lookups", "01-full-scale", ["Q1a", "Q1b"]),
        ("Intersections", "01b-intersections", ["Q2a", "Q2b"]),
        ("Containment", "01c-containment", ["Q3a", "Q3b"]),
        ("Nearest neighbors", "01d-neighbors", ["Q4a", "Q4b"]),
        ("Building areas", "01e-areas", ["Q5a", "Q5b"]),
        ("Distance to roads", "01f-distance", ["Q6"]),
        ("Correlated queries", "01g-correlated", ["Q7a", "Q7b", "Q7c"]),
    ]
    for title, filename, queries in groups:
        fig = page(title, "Full dataset  ·  standard indexes  ·  shorter bars mean faster answers")
        grid = fig.add_gridspec(1, len(queries), left=.095, right=.965, bottom=.18, top=.71, wspace=.34)
        for column, query in enumerate(queries):
            ax = fig.add_subplot(grid[0, column])
            times = [value(db, 100, query) for db in DB]
            bars = ax.bar(list(DB.values()), times, color=list(COLOR.values()), width=.54)
            ax.bar_label(bars, labels=[f"{t:,.2f}" for t in times], padding=5, fontsize=12)
            ax.set_title(f"{query}  ·  {LABEL[query]}", fontsize=13, weight="bold", pad=18)
            ax.set_ylim(0, max(times) * 1.18)
            ax.set_ylabel("Elapsed time (ms)")
            ax.grid(axis="y")
            ax.tick_params(axis="x", length=0, pad=8, labelsize=12)
        save(fig, pdf, filename,
             "Median of three run averages. Each panel starts at zero and uses its own time scale.")

    fig = page("How each query responds to a tenfold increase in data",
               "Four nested samples of the same map  ·  standard indexes  ·  shared logarithmic time axis")
    grid = fig.add_gridspec(3,5,left=.07,right=.97,bottom=.15,top=.76,wspace=.31,hspace=.68)
    for k,q in enumerate(Q):
        ax=fig.add_subplot(grid[k//5,k%5])
        for db in DB:
            ax.plot(SCALES,[value(db,s,q) for s in SCALES],color=COLOR[db],marker=MARK[db],ms=3,lw=1.6)
        ax.set_title(q+"   "+LABEL[q],fontsize=8,loc="left",weight="bold",wrap=True)
        ax.set_yscale("log"); ax.set_ylim(.07,3500); ax.set_yticks([.1,10,1000],["0.1","10","1k"])
        if k%5: ax.tick_params(labelleft=False)
        ax.set_xticks(SCALES,["10","25","50","100"],fontsize=8); ax.grid(axis="y")
    legend(fig)
    save(fig,pdf,"02-scaling","Horizontal axis: dataset share (%). Vertical axis: milliseconds. Each marker is the median of three run averages.")

    fig=page("Which queries absorb more data, and which amplify the cost?",
             "Full-scale time divided by 10%-scale time  ·  a value of 10× tracks the roughly tenfold growth in rows")
    a=np.array([[value(d,100,q)/value(d,10,q) for d in DB] for q in Q])
    heat(fig,np.log2(a),list(DB.values()),"PuOr_r",TwoSlopeNorm(np.log2(10),-1,7),lambda x:f"{2**x:.2f}×")
    save(fig,pdf,"03-growth","For MySQL, counting restaurants around each school and finding each pharmacy’s nearest road both take over 90× longer at full scale.")

    fig=page("Where do the standard indexes pay off?",
             "10% scale  ·  same ten parameter sets on both sides  ·  speedup = time without indexes / time with indexes")
    a=np.array([[matched_time(d,q,"noidx")/matched_time(d,q,"idx") for d in DB] for q in Q])
    heat(fig,np.log2(a),list(DB.values()),"BrBG",TwoSlopeNorm(0,-2.5,11),lambda x:f"{2**x:,.2f}×")
    save(fig,pdf,"04-index-effects","Above 1× favors indexes. MongoDB changes algorithms for some unindexed queries. Matching parameters can give different ratios from the report.")

    fig=page("Composite PostGIS indexes help most with nearest restaurants",
             "Basic-index time divided by composite-index time  ·  above 1× favors the additional indexes")
    a=np.array([[value("postgres",s,q)/value("postgres",s,q,"comp") for s in SCALES] for q in Q])
    heat(fig,np.log2(a),[f"{s}%" for s in SCALES],"BrBG",TwoSlopeNorm(0,-3,2),lambda x:f"{2**x:.2f}×")
    save(fig,pdf,"05-composite-indexes","Full-scale index storage rises from 65.1 to 109.9 MiB. Ratios compare measured configurations; execution plans are available for full scale.")

    fig=page("Averages hide the spread across locations and repetitions",
             "Full-scale indexed queries  ·  empirical distributions of all 180 timings per engine per panel")
    grid=fig.add_gridspec(1,3,left=.075,right=.965,bottom=.20,top=.73,wspace=.24)
    for j,q in enumerate(["Q3b","Q4a","Q7c"]):
        ax=fig.add_subplot(grid[0,j])
        for db in DB:
            t=sorted(v for _,_,v in samples[db,100,"idx",q])
            ax.step(t,np.arange(1,len(t)+1)/len(t)*100,where="post",color=COLOR[db],lw=2)
        ax.set_title(q+"   "+LABEL[q],fontsize=11,weight="bold")
        ax.set_xscale("log"); ax.xaxis.set_major_formatter(FuncFormatter(human))
        ax.set_yticks([0,25,50,75,100]); ax.grid(); ax.set_xlabel("Elapsed time (ms, log scale)")
        if not j: ax.set_ylabel("Measurements completed (%)")
    legend(fig)
    save(fig,pdf,"06-distributions","At 90% on the vertical axis, read across to a curve and down to find the time within which 90% of its measurements completed.")

    fig=page("How repeatable were the three full-scale runs?",
             "Spread of run means  ·  (slowest run mean − fastest run mean) / overall mean  ·  lower is more consistent")
    a=np.array([[value(d,100,q,field="run_spread_pct") for d in DB] for q in Q])
    heat(fig,a,list(DB.values()),"Blues",plt.Normalize(0,max(50,a.max())),lambda x:f"{x:.1f}%")
    save(fig,pdf,"07-repeatability","Each run uses the same 20 parameter sets. A large percentage on a sub-millisecond query can represent a small absolute time difference.")

    fig=page("Every observed row-count mismatch involved a distance cutoff",
             "Indexed variant  ·  PostgreSQL reference  ·  first timed repetition of run 1  ·  20 input sets per query and scale")
    ax=fig.add_axes([.12,.21,.78,.51])
    x=np.arange(4)
    for j,q in enumerate(["Q4b","Q6"]):
        vals=[sum(counts["postgres",s,q,i]!=counts["mongodb",s,q,i] for i in range(20)) for s in SCALES]
        bars=ax.bar(x+(j-.5)*.32,vals,.30,color=["#71b9ac","#26746c"][j],label=q+" · "+LABEL[q])
        ax.bar_label(bars,padding=4)
    ax.set_xticks(x,[f"{s}%" for s in SCALES]); ax.set_xlabel("Dataset share")
    ax.set_ylim(0,21); ax.set_yticks([0,5,10,15,20]); ax.set_ylabel("Input sets with different row counts (of 20)")
    ax.legend(frameon=False,loc="upper left"); ax.grid(axis="y")
    save(fig,pdf,"08-row-counts","MySQL and PostgreSQL agree on all 1,120 counts. MongoDB differs on 58. Spherical and planar distances can place objects on opposite sides of a cutoff.")

    fig=page("How much space did the full dataset and its indexes occupy?",
             "Reported table or collection storage and index storage  ·  full scale  ·  MiB")
    ax=fig.add_axes([.22,.25,.68,.44])
    rows=[]
    for db,label in DB.items():
        with (ROOT/db/"sizes.csv").open() as f:
            for r in csv.DictReader(f):
                rows.append((label+(" · composite" if r["variant"]=="comp" else " · standard"),
                             float(r["data_mb"]),float(r["index_mb"])))
    for i,(_,data,index) in enumerate(rows):
        ax.barh(i,data,color="#365e77",height=.55,label="Data" if i==0 else None)
        bar=ax.barh(i,index,left=data,color="#83c7b9",height=.55,label="Reported indexes" if i==0 else None)
        if rows[i][0].startswith("MySQL"):
            bar[0].set_hatch("///")
        ax.text(data/2,i,f"{data:.1f}",color="white",va="center",ha="center")
        ax.text(data+index+4,i,f"+ {index:.1f}",va="center")
    ax.set_yticks(range(len(rows)),[r[0] for r in rows]); ax.invert_yaxis()
    ax.set_xlim(0,380); ax.set_xlabel("Reported storage (MiB)"); ax.grid(axis="x")
    ax.legend(loc="lower right",bbox_to_anchor=(1,1.05),ncol=2,frameon=False)
    save(fig,pdf,"09-storage","Hatching marks MySQL index_length, which may omit spatial indexes. Storage accounting differs by engine; the two PostGIS configurations use the same tables.")
