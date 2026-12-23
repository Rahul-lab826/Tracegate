
def trace_dependencies(
    component: str,
    dependency_map: dict[str, list[str]]
) -> dict:
    """
    Trace upstream and downstream dependencies using a supplied dependency map.
    """
    if not isinstance(dependency_map, dict):
        dependency_map = {}

    visited_up = set()
    upstream_dependencies = []

    def visit_upstream(current):
        if current in visited_up:
            return
        visited_up.add(current)
        deps = dependency_map.get(current, [])
        if not isinstance(deps, list):
            return
        for dependency in deps:
            if dependency not in visited_up:
                upstream_dependencies.append(dependency)
                visit_upstream(dependency)

    visit_upstream(component)

    # Reverse map for downstream blast-radius tracing
    reverse_map: dict[str, list[str]] = {}
    for parent, children in dependency_map.items():
        if not isinstance(children, list):
            continue
        for child in children:
            reverse_map.setdefault(child, []).append(parent)

    visited_down = set()
    downstream_dependencies = []

    def visit_downstream(current):
        if current in visited_down:
            return
        visited_down.add(current)
        for dependent in reverse_map.get(current, []):
            if dependent not in visited_down:
                downstream_dependencies.append(dependent)
                visit_downstream(dependent)

    visit_downstream(component)

    return {
        "component": component,
        "upstream_dependencies": upstream_dependencies,
        "downstream_dependencies": downstream_dependencies,
        "dependency_count": len(upstream_dependencies),
        "downstream_count": len(downstream_dependencies),
    }
