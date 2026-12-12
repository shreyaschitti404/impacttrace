
import csv
from pathlib import Path

import networkx as nx


DEFAULT_DEPENDENCY_FILE = (
    Path(__file__).resolve().parents[2]
    / "data"
    / "service_dependencies.csv"
)


def load_dependency_edges(file_path=None):
    """
    Load explicitly configured service dependencies.

    Expected CSV columns:
    upstream_service,downstream_service
    """

    path = Path(file_path) if file_path else DEFAULT_DEPENDENCY_FILE

    if not path.exists():
        return []

    edges = []
    seen = set()

    with open(path, "r", newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)

        required_columns = {
            "upstream_service",
            "downstream_service"
        }

        actual_columns = {
            column.strip().lower()
            for column in (reader.fieldnames or [])
        }

        if not required_columns.issubset(actual_columns):
            raise ValueError(
                "Dependency CSV must contain "
                "'upstream_service' and 'downstream_service' columns."
            )

        for line_number, row in enumerate(reader, start=2):
            normalized_row = {
                str(key).strip().lower(): value
                for key, value in row.items()
                if key is not None
            }

            upstream = str(
                normalized_row.get("upstream_service") or ""
            ).strip()

            downstream = str(
                normalized_row.get("downstream_service") or ""
            ).strip()

            if not upstream and not downstream:
                continue

            if not upstream or not downstream:
                raise ValueError(
                    f"Invalid dependency at CSV line {line_number}: "
                    "both service names are required."
                )

            if upstream == downstream:
                raise ValueError(
                    f"Invalid dependency at CSV line {line_number}: "
                    "a service cannot depend on itself."
                )

            edge = (upstream, downstream)

            if edge not in seen:
                edges.append(edge)
                seen.add(edge)

    return edges


def build_service_graph(edges=None, incidents=None):
    graph = nx.DiGraph()

    # Add explicitly configured dependencies.
    if edges:
        for edge in edges:
            if not edge or len(edge) < 2:
                continue

            upstream = str(edge[0]).strip()
            downstream = str(edge[1]).strip()

            if upstream and downstream and upstream != downstream:
                graph.add_edge(upstream, downstream)

    # Add services discovered in incident data.
    if incidents is not None:

        if hasattr(incidents, "columns"):
            if "service" in incidents.columns:
                services = (
                    incidents["service"]
                    .dropna()
                    .astype(str)
                    .str.strip()
                    .unique()
                )

                for service in services:
                    if service:
                        graph.add_node(service)

        else:
            for incident in incidents:
                if isinstance(incident, dict):
                    service = incident.get("service")
                else:
                    service = getattr(incident, "service", None)

                if service is not None:
                    service = str(service).strip()

                    if service:
                        graph.add_node(service)

    return graph


def get_affected_services(graph, root_service):
    if graph is None or root_service not in graph:
        return []

    return sorted(nx.descendants(graph, root_service))


def get_upstream_services(graph, service):
    if graph is None or service not in graph:
        return []

    return sorted(nx.ancestors(graph, service))


def add_dependency(graph, upstream_service, downstream_service):
    if graph is None:
        graph = nx.DiGraph()

    graph.add_edge(
        str(upstream_service).strip(),
        str(downstream_service).strip()
    )

    return graph


def remove_dependency(graph, upstream_service, downstream_service):
    if (
        graph is not None
        and graph.has_edge(upstream_service, downstream_service)
    ):
        graph.remove_edge(upstream_service, downstream_service)

    return graph


def get_direct_downstream_services(graph, service):
    if graph is None or service not in graph:
        return []

    return sorted(graph.successors(service))


def get_direct_upstream_services(graph, service):
    if graph is None or service not in graph:
        return []

    return sorted(graph.predecessors(service))


def get_impact_report(graph, root_service):
    affected = get_affected_services(graph, root_service)

    return {
        "root_service": root_service,
        "affected_services": affected,
        "affected_count": len(affected)
    }


def export_graph(graph):
    if graph is None:
        return {
            "nodes": [],
            "edges": []
        }

    return {
        "nodes": sorted(graph.nodes()),
        "edges": sorted(graph.edges())
    }
