"""Iterative postorder for bounded, request-local owner graphs."""

from collections.abc import Collection, Hashable, Mapping


def dependencies[T: Hashable](graph: Mapping[T, Collection[T]]) -> list[T]:
    """Visit each node once without recursion or allocating a reverse graph.

    A producer can reference withdrawn inputs. Return only present nodes,
    leaving the caller to require closure or withhold the affected rows.
    """
    complete: set[T] = set()
    active: set[T] = set()
    ordered: list[T] = []
    stack: list[T] = []
    for start in graph:
        if start in complete:
            continue
        stack.append(start)
        while stack:
            node = stack[-1]
            if node in complete:
                stack.pop()
            elif node in active:
                active.remove(node)
                complete.add(node)
                ordered.append(stack.pop())
            else:
                active.add(node)
                for key in graph[node]:
                    if key in active:
                        raise ValueError("cyclic dependency")
                    if key in graph and key not in complete:
                        stack.append(key)
    return ordered
