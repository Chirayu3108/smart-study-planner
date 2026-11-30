"""Draw one subject's Bayesian Network as a PNG for the report and slides.

Run:  uv run python -m smart_study_planner.bayesian_network.network_plot
Writes docs/figures/bayesian_network.png (3 example topics T1-T3).

Nodes are placed in rows by depth (roots on top, outcomes at the bottom) and
coloured by role, so the figure also shows which CPDs are learned.
"""

from pathlib import Path

import networkx as nx
from matplotlib.figure import Figure
from matplotlib.lines import Line2D

from smart_study_planner.bayesian_network.cpds import LEARNED, variable_type
from smart_study_planner.bayesian_network.network import build_network

FIGURE_PATH = Path(__file__).resolve().parents[3] / "docs" / "figures" / "bayesian_network.png"

# role -> (fill colour, marker shape, legend text)
ROLES = {
    "evidence": ("#cfe2f3", "o", "Evidence (observed input)"),
    "decision": ("#f6b26b", "h", "Decision (StudyAction)"),
    "learned": ("#93c47d", "o", "Learned CPT (data + Laplace)"),
    "deterministic": ("#d9d9d9", "s", "Deterministic rule"),
    "hand": ("#b4a7d6", "o", "Hand-specified CPT"),
}


def role(model, node: str) -> str:
    kind = variable_type(node)
    if kind == "StudyAction":
        return "decision"
    if kind in LEARNED:
        return "learned"
    if kind in ("SubjectMastery", "Agg", "PlannedWorkload"):
        return "deterministic"
    if kind == "CrammingRisk":
        return "hand"
    if not model.get_parents(node):
        return "evidence"
    raise ValueError(f"No plot role for {node!r}")


# Left-to-right order of the top row: topic inputs, then shared student inputs,
# then the subject and stress inputs. Keeps related nodes next to each other.
ROOT_ORDER = ["CurrentMastery", "TopicDifficulty", "StudyConsistency", "SleepQuality",
              "StudyAction", "DaysToExam", "SubjectDifficulty", "AvailableStudyTime",
              "CurrentStress"]
GAP = 1.4  # minimum horizontal distance between nodes in a row
NODE_SIZE = 3200  # marker area in points²
FIG_SIZE = (18, 10)  # inches


def layout(graph: nx.DiGraph) -> dict[str, tuple[float, float]]:
    """Rows by depth (roots on top). Roots in ROOT_ORDER; every other node sits
    under the average x of its parents, pushed apart so nodes never overlap."""
    pos = {}
    for depth, layer in enumerate(nx.topological_generations(graph)):
        if depth == 0:
            def root_key(n):
                rank = ROOT_ORDER.index(variable_type(n))
                is_topic = "_" in n  # topic inputs first, grouped by topic
                return (0, n.split("_")[1], rank) if is_topic else (1, "", rank)

            ordered = sorted(layer, key=root_key)
            target = {n: i * GAP for i, n in enumerate(ordered)}
        else:
            target = {n: sum(pos[p][0] for p in graph.predecessors(n)) / graph.in_degree(n)
                      for n in layer}
            ordered = sorted(layer, key=lambda n: target[n])
        x_prev = None
        for n in ordered:
            x = target[n] if x_prev is None else max(target[n], x_prev + GAP)
            pos[n], x_prev = (x, -depth), x
    return pos


def plot_network(model, path: Path = FIGURE_PATH) -> Path:
    graph = nx.DiGraph(model.edges())
    pos = layout(graph)

    fig = Figure(figsize=FIG_SIZE)
    ax = fig.add_subplot()
    # Edges that skip a row are curved, so they don't run straight behind a node
    # in between (which would look like an edge from that node).
    # Arrows stop at a circle of the node's size, but a square's edge is further
    # away the closer the arrow comes to a corner. So for square targets, stop at
    # the square's edge along the arrow's direction (half-side / max(|cos|, |sin|)),
    # using the figure's scale to get the on-screen angle.
    xs, ys = [x for x, _ in pos.values()], [y for _, y in pos.values()]
    sx, sy = FIG_SIZE[0] / (max(xs) - min(xs)), FIG_SIZE[1] / (max(ys) - min(ys))
    half_side = NODE_SIZE ** 0.5 / 2

    def margin(u, v):
        if ROLES[role(model, v)][1] != "s":
            return 0
        dx, dy = (pos[v][0] - pos[u][0]) * sx, (pos[v][1] - pos[u][1]) * sy
        return half_side * (dx * dx + dy * dy) ** 0.5 / max(abs(dx), abs(dy))

    for skips_row, rad in [(False, 0.0), (True, 0.25)]:
        edges = [(u, v) for u, v in graph.edges() if (pos[u][1] - pos[v][1] > 1) == skips_row]
        margins = [margin(u, v) for u, v in edges]
        nx.draw_networkx_edges(graph, pos, edgelist=edges, ax=ax, node_size=NODE_SIZE,
                               arrowsize=14, edge_color="#666666", min_target_margin=margins,
                               connectionstyle=f"arc3,rad={rad}")
    for name, (colour, shape, _) in ROLES.items():
        nodes = [n for n in graph if role(model, n) == name]
        nx.draw_networkx_nodes(graph, pos, nodelist=nodes, ax=ax, node_color=colour,
                               node_shape=shape, node_size=NODE_SIZE, edgecolors="#333333")
    labels = {n: n.replace("_", "\n", 1) for n in graph}  # FutureMastery_T1 -> two lines
    nx.draw_networkx_labels(graph, pos, labels, ax=ax, font_size=7)

    ax.legend(handles=[Line2D([], [], marker=shape, linestyle="", markersize=12,
                              markerfacecolor=colour, markeredgecolor="#333333", label=text)
                       for colour, shape, text in ROLES.values()],
              loc="lower left", fontsize=9, frameon=False)
    ax.set_title(f"Smart Study Planner: one subject's Bayesian Network "
                 f"({graph.number_of_nodes()} nodes, {graph.number_of_edges()} edges)")
    ax.axis("off")

    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150, bbox_inches="tight")
    return path


if __name__ == "__main__":
    print("Saved", plot_network(build_network(["T1", "T2", "T3"])))
