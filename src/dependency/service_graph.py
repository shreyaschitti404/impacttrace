import networkx as nx
def build_service_graph():
    graph = nx.DiGraph()
    graph.add_edge("PaymentService", "CheckoutService")
    graph.add_edge("CheckoutService", "OrderService")
    return graph
def get_affected_services(graph, failed_service):
    if failed_service not in graph:
        return []
    affected = nx.descendants(graph, failed_service)
    return sorted(affected)
