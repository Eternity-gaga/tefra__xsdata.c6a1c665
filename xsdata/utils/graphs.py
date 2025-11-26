from typing import Dict
from typing import Iterator
from typing import List
from typing import Set


def strongly_connected_components(edges: Dict[str, List[str]]) -> Iterator[Set[str]]:
    """
    Compute Strongly Connected Components of a directed graph.

    From https://code.activestate.com/recipes/578507/ From
    https://github.com/python/mypy/blob/master/mypy/build.py

    :param edges: Mapping of vertex-edges values
    """
    identified = set()
    stack = []
    order = {}
    lowlink = {}

    def dfs(v):
        nonlocal current_order
        order[v] = current_order
        lowlink[v] = current_order
        current_order += 1
        stack.append(v)

        for w in edges.get(v, []):
            if w not in order:
                yield from dfs(w)
                lowlink[v] = min(lowlink[v], lowlink[w])
            elif w not in identified:
                lowlink[v] = min(lowlink[v], order[w])

        if lowlink[v] == order[v]:
            component = set()
            while True:
                w = stack.pop()
                component.add(w)
                identified.add(w)
                if w == v:
                    break
            yield component

    current_order = 0
    for v in edges:
        if v not in order:
            yield from dfs(v)

    # Handle nodes not present in edges (isolated nodes)
    all_nodes = set(edges.keys())
    for node in edges:
        all_nodes.update(edges[node])
    for node in all_nodes:
        if node not in identified:
            yield {node}
