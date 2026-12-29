"""Diagramme de Gantt partagé."""
import colorsys
import matplotlib.pyplot as plt
import numpy as np


def gantt(inst, seq):
    fig, ax = plt.subplots(figsize=(10, 1 + 0.4 * inst.m))
    end = np.zeros(inst.m)
    colors = [colorsys.hls_to_rgb((j * 47 % 360) / 360, 0.76, 0.34) for j in range(20)]
    for job in seq:
        t = 0
        for i in range(inst.m):
            start = max(t, end[i])
            t = end[i] = start + inst.p[job, i]
            ax.barh(i, inst.p[job, i], left=start, color=colors[job % 20],
                    edgecolor="black", linewidth=0.4)
            if inst.n <= 20:
                ax.text(start + inst.p[job, i] / 2, i, str(job + 1),
                        ha="center", va="center", fontsize=7)
    ax.set_yticks(range(inst.m), [f"M{i + 1}" for i in range(inst.m)])
    ax.invert_yaxis()
    ax.set_xlabel("temps")
    return fig