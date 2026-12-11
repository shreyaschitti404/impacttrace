
import networkx as nx


def build_service_graph(edges=None, incidents=None):
    graph = nx.DiGraph()

    # Add manually defined dependencies
    if edges:
        for edge in edges:
            if len(edge) >= 2:
                graph.add_edge(edge[0], edge[1])

    # Discover services from incident data
    if incidents is not None:
        if hasattr(incidents, "columns"):
            # Pandas DataFrame
            if "service" in incidents.columns:
                services = incidents["service"].dropna().unique()
                for service in services:
                    graph.add_node(str(service))
        else:
            # List of dictionaries or incident objects
            for incident in incidents:
                if isinstance(incident, dict):
                    service = incident.get("service")
                else:
                    service = getattr(incident, "service", None)

                if service:
                    graph.add_node(str(service))

    return graph


def get_affected_services(graph, root_service):
    if graph is None or root_service not in graph:
        return []

    return list(nx.descendants(graph, root_service))


def get_upstream_services(graph, service):
    if graph is None or service not in graph:
        return []

    return list(nx.ancestors(graph, service))


def add_dependency(graph, upstream_service, downstream_service):
    if graph is None:
        graph = nx.DiGraph()

    graph.add_edge(upstream_service, downstream_service)
    return graph


def remove_dependency(graph, upstream_service, downstream_service):
    if graph is not None and graph.has_edge(upstream_service, downstream_service):
        graph.remove_edge(upstream_service, downstream_service)

    return graph


def get_direct_downstream_services(graph, service):
    if graph is None or service not in graph:
        return []

    return list(graph.successors(service))


def get_direct_upstream_services(graph, service):
    if graph is None or service not in graph:
        return []

    return list(graph.predecessors(service))


def get_impact_report(graph, root_service):
    affected = get_affected_services(graph, root_service)

    return {
        "root_service": root_service,
        "affected_services": affected,
        "affected_count": len(affected)
    }


def export_graph(graph):
    if graph is None:
        return {"nodes": [], "edges": []}

    return {
        "nodes": list(graph.nodes()),
        "edges": list(graph.edges())
    }
