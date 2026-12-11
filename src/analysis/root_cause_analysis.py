
def identify_candidate_root_event(cluster):
    if not cluster:
        return None
    earliest_incident = min(
        cluster,
        key=lambda incident: incident["timestamp"]
    )
    return earliest_incident
"""Earliest incident in a cluster is a candidate root event"""