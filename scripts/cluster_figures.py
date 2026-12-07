"""Figures 14-17: how the answers of each open-ended field cluster, coloured by the final checkbox option.

Each dot is a unique fragment of the field (deduplicated as in clustering.py: lower-cased, punctuation removed,
first copy kept). Position = a separate 2D UMAP of the fragment embeddings (embeddings.npy), for display only;
it does not affect the clustering (clustering.py uses its own 5D UMAP).
Colour = final_option of the fragment's fine topic (topic_mapping.csv via fragment_topics.csv), with the fragment rule
final_option_rule applied to the fragment's original text, as in option_coverage.py. HDBSCAN noise (topic -1) and
topics without an option are drawn as small light-grey dots in the background.
Each option is labelled next to its largest fine topic (the median of all its dots often falls between clusters):
the label sits a little above that island with a thin leader line to the dot closest to the island's median;
overlapping labels are pushed apart. Options that reuse a colour get bigger markers and a dashed label frame.
Palette: Okabe-Ito (colour-blind safe, 8 colours). Fields with more options reuse the colours with other markers."""
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.text import Text
import umap
from clustering import normalise
from option_coverage import FIELD_ORDER
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]          # project root (scripts/ is one level down)
EMBEDDINGS_NPY = ROOT / "data" / "intermediate" / "embeddings.npy"
FIGURES_FINAL = ROOT / "figures" / "final"
FRAGMENT_TOPICS_CSV = ROOT / "data" / "intermediate" / "fragment_topics.csv"
FRAGMENTS_CSV = ROOT / "data" / "intermediate" / "fragments.csv"
TOPIC_MAPPING_CSV = ROOT / "results" / "topic_mapping.csv"

OUT = FIGURES_FINAL
NAVY, GREY, NOISE = "#1F3864", "#6B7280", "#D9D9D9"
OKABE_ITO = ["#0072B2", "#E69F00", "#009E73", "#CC79A7", "#56B4E9", "#D55E00", "#F0E442", "#000000"]
MARKERS = ["o", "^", "s"]
FIELD_NAME = {"activities_took_place": "activities", "reason_for_rating": "reason for rating",
              "main_reason_for_challenges": "main reason for challenges", "suggested_next_steps": "suggested next steps"}
NOTE = ("Each dot is a fragment of an answer; nearby dots have similar meaning. Colours = final checkbox options; "
        "grey = noise or unmapped topics.\n2D UMAP projection for display only.")
UNMAPPED_ACTIVITIES = ("\nUnmapped = mostly topics about what was worked on (thesis, arguments, evidence, prompt), "
                       "covered by \"The session focused mainly on\".")
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.titleweight": "bold", "axes.titlesize": 13, "axes.titlelocation": "left", "figure.dpi": 100,
})


def title(fig, t, sub, y=0.985):
    fig.text(0.01, y, t, fontsize=15, fontweight="bold", color=NAVY, ha="left", va="top")
    fig.text(0.01, y - 0.035, sub, fontsize=9.5, color=GREY, ha="left", va="top")


def fragment_options(mapping, frags, assigned):
    """final_option per fragment ('' = noise or unmapped topic), with final_option_rule applied."""
    m = mapping[["field", "topic", "final_option"]].copy()
    m["topic"] = m.topic.astype(int)
    out = assigned.join(frags[["fragment", "original"]]).reset_index().merge(m, on=["field", "topic"], how="left")
    out["final_option"] = out.final_option.fillna("").str.strip()
    assert not out.final_option.str.contains(";").any(), "multi-option topics are not supported here"
    for _, r in mapping[mapping.final_option_rule.str.strip().ne("")].iterrows():
        pattern, option = (s.strip() for s in r.final_option_rule.split("=>"))
        hit = (out.field == r.field) & (out.topic == int(r.topic)) & out.original.str.contains(pattern, case=False, regex=True)
        out.loc[hit, "final_option"] = option
    return out.set_index("frag_id")


def spread_labels(fig, ax, texts, iterations=300):
    """Push overlapping label boxes apart (in display pixels) until none overlap, and keep every label off every
    anchor dot (the leader-line ends), so no label hides the island it points to."""
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    to_data = ax.transData.inverted()
    for _ in range(iterations):
        boxes = [Text.get_window_extent(t, renderer).expanded(1.08, 1.25) for t in texts]   # text only, not the leader
        moved = False
        for i in range(len(texts)):
            for j in range(i + 1, len(texts)):
                a, b = boxes[i], boxes[j]
                dx = min(a.x1, b.x1) - max(a.x0, b.x0)
                dy = min(a.y1, b.y1) - max(a.y0, b.y0)
                if dx <= 0 or dy <= 0:
                    continue
                moved = True
                # move apart along the axis with the smaller overlap
                sign = lambda d: 1 if d >= 0 else -1
                if dy < dx:
                    s = sign((a.y0 + a.y1) - (b.y0 + b.y1)) * (dy / 2 + 1)
                    shifts = [(0, s), (0, -s)]
                else:
                    s = sign((a.x0 + a.x1) - (b.x0 + b.x1)) * (dx / 2 + 1)
                    shifts = [(s, 0), (-s, 0)]
                for k, (sx, sy) in zip((i, j), shifts):
                    px, py = ax.transData.transform(texts[k].get_position())
                    texts[k].set_position(to_data.transform((px + sx, py + sy)))
                boxes = [Text.get_window_extent(t, renderer).expanded(1.08, 1.25) for t in texts]   # text only, not the leader
        anchors = [ax.transData.transform(t.xy) for t in texts]
        for i, t in enumerate(texts):             # a label covering an anchor dot moves up (or down) off it
            for ax_x, ax_y in anchors:
                b = boxes[i].expanded(1.0, 1.0).padded(4)
                if b.x0 < ax_x < b.x1 and b.y0 < ax_y < b.y1:
                    moved = True
                    up, down = ax_y - b.y0, b.y1 - ax_y
                    sy = up + 1 if up <= down else -(down + 1)
                    px, py = ax.transData.transform(t.get_position())
                    t.set_position(to_data.transform((px, py + sy)))
                    boxes[i] = Text.get_window_extent(t, renderer).expanded(1.08, 1.25)
        ax_box = ax.get_window_extent(renderer)
        for t, b in zip(texts, boxes):            # keep every label inside the axes
            sx = max(0, ax_box.x0 + 2 - b.x0) + min(0, ax_box.x1 - 2 - b.x1)
            sy = max(0, ax_box.y0 + 2 - b.y0) + min(0, ax_box.y1 - 2 - b.y1)
            if sx or sy:
                px, py = ax.transData.transform(t.get_position())
                t.set_position(to_data.transform((px + sx, py + sy)))
        if not moved:
            return True
    return False


def plot_field(field, frags, emb, opts, number):
    part = frags[frags.field == field]
    key = part.fragment.map(normalise)
    uniq = part[~key.duplicated()]
    xy = umap.UMAP(n_neighbors=15, min_dist=0.1, metric="cosine", random_state=42,
                   n_components=2).fit_transform(emb[frags.index.get_indexer(uniq.index)])
    lab = opts.loc[uniq.index]
    option = lab.final_option.values
    noise_share = (lab.topic == -1).mean()
    unmapped_share = ((lab.topic != -1) & (lab.final_option == "")).mean()
    order = pd.Series(option[option != ""]).value_counts().index.tolist()      # largest option first

    fig, ax = plt.subplots(figsize=(12, 9))
    fig.subplots_adjust(left=0.02, right=0.72, top=0.9, bottom=0.08)
    grey = option == ""
    ax.scatter(xy[grey, 0], xy[grey, 1], s=2, color=NOISE, alpha=0.5, linewidths=0, zorder=1)
    handles, labels = [], []
    for k, opt in enumerate(order):
        color, marker = OKABE_ITO[k % len(OKABE_ITO)], MARKERS[k // len(OKABE_ITO)]
        repeated = k >= len(OKABE_ITO)                 # colour reused: bigger marker, dashed label frame
        sel = option == opt
        ax.scatter(xy[sel, 0], xy[sel, 1], s=13 if repeated else 5, color=color, marker=marker,
                   alpha=0.6 if repeated else 0.5, linewidths=0, zorder=2 + k)
        handles.append(Line2D([], [], ls="", marker=marker, color=color, markersize=8 if repeated else 7,
                              label=f"{opt}  ({sel.sum():,})"))
        # an option usually spans several fine topics far apart in the map, so the median of all its dots can fall
        # in empty space; the label goes next to its largest topic (the topic with most fragments in this option):
        # anchor = the dot closest to the median of that topic, label a little above, with a thin leader line
        topics = lab.topic.values[sel]
        biggest = pd.Series(topics).value_counts().index[0]
        pts = xy[sel][topics == biggest]
        anchor = pts[np.argmin(((pts - np.median(pts, axis=0)) ** 2).sum(axis=1))]
        labels.append((opt, color, repeated, anchor, np.percentile(pts[:, 1], 90)))
    handles.append(Line2D([], [], ls="", marker="o", color=NOISE, markersize=6,
                          label=f"Noise or unmapped  ({grey.sum():,})"))

    ax.set_xlim(ax.get_xlim()), ax.set_ylim(ax.get_ylim())      # freeze limits before placing labels in pixels
    texts = []
    for opt, color, repeated, anchor, top in labels:
        start = ax.transData.inverted().transform(ax.transData.transform((anchor[0], top)) + (0, 22))
        texts.append(ax.annotate(
            opt, xy=anchor, xytext=start, fontsize=8.5, ha="center", va="bottom", zorder=50, color="#111",
            bbox=dict(boxstyle="round,pad=0.25", facecolor="white", edgecolor=color, lw=1.4, alpha=0.9,
                      linestyle="--" if repeated else "-"),
            arrowprops=dict(arrowstyle="-", color="#444", lw=0.8, shrinkA=0, shrinkB=1)))
        ax.plot(*anchor, "o", color="#444", ms=2.5, zorder=49)
    ok = spread_labels(fig, ax, texts)

    ax.set_xticks([]), ax.set_yticks([])
    ax.set_xlabel("UMAP 1 (axes have no units)", color=GREY)
    ax.set_ylabel("UMAP 2 (axes have no units)", color=GREY)
    ax.legend(handles=handles, frameon=False, fontsize=8.5, loc="upper left", bbox_to_anchor=(1.01, 1.0),
              title="Final option (fragments)", title_fontsize=9, alignment="left")
    title(fig, f"How answers cluster: {FIELD_NAME[field]}",
          f"{len(uniq):,} unique fragments; {noise_share:.0%} HDBSCAN noise, {unmapped_share:.0%} topics not mapped "
          f"to an option; {len(order)} checkbox options.")
    note = NOTE + (UNMAPPED_ACTIVITIES if field == "activities_took_place" else "")
    fig.text(0.01, 0.035, note, fontsize=8, color=GREY, va="top")          # grows downwards, below the x label
    name = f"{number}_clusters_{field}.png"
    fig.savefig(os.path.join(OUT, name), dpi=170, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"saved {name}" + ("" if ok else "  (labels may still overlap)"))


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    frags = pd.read_csv(FRAGMENTS_CSV, index_col="frag_id")
    emb = np.load(EMBEDDINGS_NPY)
    assigned = pd.read_csv(FRAGMENT_TOPICS_CSV, index_col="frag_id")[["field", "topic"]]
    mapping = pd.read_csv(TOPIC_MAPPING_CSV, dtype=str, keep_default_na=False)
    opts = fragment_options(mapping, frags, assigned)
    for number, field in zip(range(14, 18), FIELD_ORDER):
        plot_field(field, frags, emb, opts, number)
