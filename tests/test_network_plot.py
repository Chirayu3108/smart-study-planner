import networkx as nx
import pytest

from smart_study_planner.bayesian_network.network import build_network
from smart_study_planner.bayesian_network.network_plot import GAP, layout, plot_network, role


@pytest.mark.parametrize("n", [1, 3, 5])
def test_every_node_has_a_role_and_nodes_never_overlap(n):
    model = build_network([f"T{i}" for i in range(1, n + 1)])
    assert all(role(model, node) for node in model.nodes())
    pos = layout(nx.DiGraph(model.edges()))
    rows = {}
    for x, y in pos.values():
        rows.setdefault(y, []).append(x)
    for xs in rows.values():
        xs.sort()
        assert all(b - a >= GAP - 1e-9 for a, b in zip(xs, xs[1:]))


def test_parents_are_always_drawn_above_children():
    model = build_network(["T1", "T2", "T3"])
    pos = layout(nx.DiGraph(model.edges()))
    assert all(pos[u][1] > pos[v][1] for u, v in model.edges())


def test_png_is_written(tmp_path):
    path = plot_network(build_network(["T1", "T2", "T3"]), tmp_path / "net.png")
    assert path.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
