
import { useMemo } from "react";
import {
  ReactFlow,
  Background,
  Controls,
  MiniMap,
  MarkerType
} from "@xyflow/react";

import dagre from "@dagrejs/dagre";
import "@xyflow/react/dist/style.css";

const NODE_WIDTH = 190;
const NODE_HEIGHT = 70;

function getLayoutedElements(nodes, edges) {
  const graph = new dagre.graphlib.Graph();

  graph.setDefaultEdgeLabel(() => ({}));

  graph.setGraph({
    rankdir: "TB",
    nodesep: 60,
    ranksep: 100
  });

  nodes.forEach((node) => {
    graph.setNode(node.id, {
      width: NODE_WIDTH,
      height: NODE_HEIGHT
    });
  });

  edges.forEach((edge) => {
    graph.setEdge(edge.source, edge.target);
  });

  dagre.layout(graph);

  const layoutedNodes = nodes.map((node) => {
    const position = graph.node(node.id);

    return {
      ...node,
      position: {
        x: position.x - NODE_WIDTH / 2,
        y: position.y - NODE_HEIGHT / 2
      }
    };
  });

  return {
    nodes: layoutedNodes,
    edges
  };
}

function MetricCard({ label, value, color }) {
  return (
    <div
      style={{
        background: "#111827",
        border: "1px solid #263244",
        borderRadius: "12px",
        padding: "16px",
        flex: 1,
        minWidth: "120px"
      }}
    >
      <div
        style={{
          fontSize: "12px",
          color: "#94a3b8",
          marginBottom: "8px"
        }}
      >
        {label}
      </div>

      <div
        style={{
          fontSize: "24px",
          fontWeight: 700,
          color
        }}
      >
        {value}
      </div>
    </div>
  );
}

function ServiceGraph({ report }) {
  const root = report?.candidate_root_service;

  const affected =
    report?.potential_downstream_impact || [];

  const services =
    report?.services || [];

  const dependencyEdges =
    report?.dependency_edges || [];

  const graph = useMemo(() => {
    const allServices = new Set([
      ...services,
      root,
      ...affected,
      ...dependencyEdges.map((edge) => edge.source),
      ...dependencyEdges.map((edge) => edge.target)
    ]);

    allServices.delete(null);
    allServices.delete(undefined);

    const nodes = Array.from(allServices).map((service) => {
      let background = "#16212f";
      let border = "#38bdf8";

      if (service === root) {
        background = "#451a1a";
        border = "#ef4444";
      } else if (affected.includes(service)) {
        background = "#422006";
        border = "#f59e0b";
      }

      return {
        id: service,
        position: { x: 0, y: 0 },
        data: { label: service },
        style: {
          background,
          color: "#e2e8f0",
          border: `2px solid ${border}`,
          borderRadius: "12px",
          padding: "16px",
          width: NODE_WIDTH,
          height: NODE_HEIGHT,
          fontSize: "13px",
          fontWeight: 600,
          textAlign: "center"
        }
      };
    });

    const edges = dependencyEdges.map((edge) => ({
      id: `${edge.source}-${edge.target}`,
      source: edge.source,
      target: edge.target,
      type: "smoothstep",
      animated: true,
      markerEnd: {
        type: MarkerType.ArrowClosed,
        color: "#64748b"
      },
      style: {
        stroke: "#64748b",
        strokeWidth: 2
      }
    }));

    return getLayoutedElements(nodes, edges);
  }, [report, root, affected, services, dependencyEdges]);

  const totalServices = graph.nodes.length;

  const impactedServices = affected.length;

  const totalConnections = graph.edges.length;

  return (
    <div style={{ width: "100%" }}>

      {/* Graph Metrics */}
      <div
        style={{
          display: "flex",
          gap: "12px",
          flexWrap: "wrap",
          marginBottom: "20px"
        }}
      >
        <MetricCard
          label="Total Services"
          value={totalServices}
          color="#38bdf8"
        />

        <MetricCard
          label="Dependencies"
          value={totalConnections}
          color="#a78bfa"
        />

        <MetricCard
          label="Potential Impact"
          value={impactedServices}
          color="#f59e0b"
        />

        <MetricCard
          label="Candidate Root"
          value={root || "Unknown"}
          color="#ef4444"
        />
      </div>

      {/* Dependency Graph */}
      <div
        style={{
          width: "100%",
          height: "500px",
          background: "#0b1018",
          borderRadius: "12px",
          overflow: "hidden",
          border: "1px solid #263244"
        }}
      >
        <ReactFlow
          nodes={graph.nodes}
          edges={graph.edges}
          fitView
          fitViewOptions={{ padding: 0.2 }}
          nodesDraggable
          nodesConnectable={false}
          elementsSelectable
        >
          <Background color="#334155" gap={20} />

          <Controls />

          <MiniMap
            nodeColor={(node) => {
              if (node.id === root) {
                return "#ef4444";
              }

              if (affected.includes(node.id)) {
                return "#f59e0b";
              }

              return "#38bdf8";
            }}
            maskColor="rgba(5, 10, 20, 0.7)"
          />
        </ReactFlow>
      </div>

      {/* Legend */}
      <div
        style={{
          display: "flex",
          gap: "20px",
          flexWrap: "wrap",
          marginTop: "16px",
          fontSize: "12px",
          color: "#94a3b8"
        }}
      >
        <span>🔴 Candidate Root</span>
        <span>🟠 Potential Impact</span>
        <span>🔵 Other Services</span>
      </div>

    </div>
  );
}

export default ServiceGraph;
