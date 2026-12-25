
import { useState } from "react";
import ELK from "elkjs/lib/elk.bundled.js";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { Prism as SyntaxHighlighter } from "react-syntax-highlighter";
import { oneDark } from "react-syntax-highlighter/dist/esm/styles/prism";

import {
  ReactFlow,
  Background,
  Controls,
  MiniMap,
  useNodesState,
  useEdgesState,
} from "@xyflow/react";

import "@xyflow/react/dist/style.css";
import "./App.css";

const elk = new ELK();
const API_URL = "https://repolens-backend-1085448809591.asia-south1.run.app";

const nodeWidth = 180;
const nodeHeight = 50;

function normalizeRepository(input) {
  let value = input.trim().replace(/\/+$/, "");

  if (!value) {
    throw new Error("Please enter a GitHub repository URL or owner/repository.");
  }

  if (value.startsWith("https://") || value.startsWith("http://")) {
    let url;

    try {
      url = new URL(value);
    } catch {
      throw new Error("Invalid GitHub repository URL.");
    }

    if (
      url.hostname.toLowerCase() !== "github.com" ||
      url.protocol !== "https:"
    ) {
      throw new Error("Please enter a valid HTTPS GitHub repository URL.");
    }

    value = url.pathname.replace(/^\/+|\/+$/g, "");
  }

  value = value.replace(/\.git$/i, "");

  const parts = value.split("/");

  if (
    parts.length !== 2 ||
    !parts[0] ||
    !parts[1] ||
    parts.some((part) => part === "." || part === "..")
  ) {
    throw new Error("Use a GitHub URL or owner/repository format.");
  }

  return `${parts[0]}/${parts[1]}`;
}

async function getLayoutedElements(nodes, edges) {
  const graph = {
    id: "root",
    layoutOptions: {
      "elk.algorithm": "layered",
      "elk.direction": "RIGHT",
      "elk.layered.spacing.nodeNodeBetweenLayers": "100",
      "elk.spacing.nodeNode": "50",
    },
    children: nodes.map((node) => ({
      id: node.id,
      width: nodeWidth,
      height: nodeHeight,
    })),
    edges: edges.map((edge) => ({
      id: edge.id,
      sources: [edge.source],
      targets: [edge.target],
    })),
  };

  const layout = await elk.layout(graph);

  const layoutedNodes = nodes.map((node) => {
    const position = layout.children.find(
      (child) => child.id === node.id
    );

    return {
      ...node,
      position: {
        x: position.x,
        y: position.y,
      },
    };
  });

  return {
    nodes: layoutedNodes,
    edges,
  };
}

function App() {
  const [nodes, setNodes, onNodesChange] = useNodesState([]);
  const [edges, setEdges, onEdgesChange] = useEdgesState([]);

  const [allNodes, setAllNodes] = useState([]);
  const [allEdges, setAllEdges] = useState([]);

  const [repository, setRepository] = useState("psf/requests");
  const [selectedFile, setSelectedFile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const [question, setQuestion] = useState("");
  const [chatLoading, setChatLoading] = useState(false);
  const [chatError, setChatError] = useState("");
  const [messages, setMessages] = useState([]);

  async function loadGraph() {
    setLoading(true);
    setError("");
    setSelectedFile(null);

    try {
      const normalizedRepository = normalizeRepository(repository);

      const response = await fetch(
        `${API_URL}/api/repos/graph?repository=${encodeURIComponent(normalizedRepository)}`
      );

      if (!response.ok) {
        throw new Error(`Failed to load dependency graph: HTTP ${response.status}`);
      }

      const data = await response.json();

      if (!Array.isArray(data.nodes) || !Array.isArray(data.edges)) {
        throw new Error("Invalid graph response from backend.");
      }

      if (data.nodes.length === 0) {
        throw new Error("No files found. Analyze the repository first.");
      }

      const graphNodes = data.nodes.map((node) => ({
        id: node.id,
        data: { label: node.id.split("/").pop() },
        position: { x: 0, y: 0 },
        style: {
          width: nodeWidth,
          height: nodeHeight,
          background: "#1e293b",
          color: "#e2e8f0",
          border: "1px solid #475569",
          borderRadius: "6px",
          padding: "12px",
          fontSize: "12px",
        },
      }));

      const graphEdges = data.edges.map((edge, index) => ({
        id: `e${index}`,
        source: edge.source,
        target: edge.target,
        type: "smoothstep",
        animated: false,
        style: {
          stroke: "#64748b",
          strokeWidth: 1.2,
        },
      }));

      const layouted = await getLayoutedElements(
        graphNodes,
        graphEdges
      );

      setRepository(normalizedRepository);
      setAllNodes(layouted.nodes);
      setAllEdges(layouted.edges);
      setNodes(layouted.nodes);
      setEdges(layouted.edges);

    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function askQuestion() {
    if (!question.trim() || chatLoading) return;

    const currentQuestion = question.trim();

    let normalizedRepository;

    try {
      normalizedRepository = normalizeRepository(repository);
    } catch (err) {
      setChatError(err.message);
      return;
    }

    setMessages((prev) => [
      ...prev,
      { type: "question", content: currentQuestion },
    ]);

    setQuestion("");
    setChatLoading(true);
    setChatError("");

    try {
      const response = await fetch(
        `${API_URL}/api/repos/ask`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({
            repository: normalizedRepository,
            question: currentQuestion,
          }),
        }
      );

      if (!response.ok) {
        const errorData = await response.json();

        throw new Error(
          errorData.detail || `Request failed: ${response.status}`
        );
      }

      const data = await response.json();

      setMessages((prev) => [
        ...prev,
        {
          type: "answer",
          content: data.answer,
          sources: data.sources,
        },
      ]);

    } catch (err) {
      setChatError(err.message);
    } finally {
      setChatLoading(false);
    }
  }

  async function exploreFile(fileId) {
    setSelectedFile(fileId);

    const connectedFiles = new Set([fileId]);

    allEdges.forEach((edge) => {
      if (edge.source === fileId) {
        connectedFiles.add(edge.target);
      }

      if (edge.target === fileId) {
        connectedFiles.add(edge.source);
      }
    });

    const filteredNodes = allNodes
      .filter((node) => connectedFiles.has(node.id))
      .map((node) => ({
        ...node,
        style: {
          ...node.style,
          background:
            node.id === fileId ? "#075985" : "#1e293b",
          border:
            node.id === fileId
              ? "2px solid #38bdf8"
              : "1px solid #475569",
        },
      }));

    const filteredEdges = allEdges.filter(
      (edge) =>
        edge.source === fileId || edge.target === fileId
    );

    const layouted = await getLayoutedElements(
      filteredNodes,
      filteredEdges
    );

    setNodes(layouted.nodes);
    setEdges(layouted.edges);
  }

  function showAllFiles() {
    setSelectedFile(null);
    setNodes(allNodes);
    setEdges(allEdges);
  }

  return (
    <div className="app">
      <header>
        <h1>RepoLens</h1>
        <p>Codebase Intelligence Platform</p>
      </header>

      <div className="toolbar">
        <input
          id="repository-url"
          name="repository"
          value={repository}
          onChange={(e) => setRepository(e.target.value)}
          placeholder="GitHub URL or owner/repository"
        />

        <button onClick={loadGraph} disabled={loading}>
          {loading ? "Loading..." : "Load Dependency Graph"}
        </button>

        <button
          onClick={showAllFiles}
          disabled={allNodes.length === 0}
        >
          Show All Files
        </button>
      </div>

      {error && <p className="error">{error}</p>}

      {selectedFile && (() => {
        const dependencies = allEdges
          .filter((edge) => edge.source === selectedFile)
          .map((edge) => edge.target);

        const dependents = allEdges
          .filter((edge) => edge.target === selectedFile)
          .map((edge) => edge.source);

        return (
          <div className="file-details">
            <h3>{selectedFile}</h3>

            <div className="file-stats">
              <div>
                <strong>{dependencies.length}</strong>
                <span>Dependencies</span>
              </div>

              <div>
                <strong>{dependents.length}</strong>
                <span>Dependents</span>
              </div>
            </div>

            <div className="file-lists">
              <div>
                <h4>Imports</h4>
                {dependencies.length === 0 ? (
                  <p>None</p>
                ) : (
                  dependencies.map((file) => (
                    <p key={file}>{file}</p>
                  ))
                )}
              </div>

              <div>
                <h4>Imported By</h4>
                {dependents.length === 0 ? (
                  <p>None</p>
                ) : (
                  dependents.map((file) => (
                    <p key={file}>{file}</p>
                  ))
                )}
              </div>
            </div>
          </div>
        );
      })()}

      <div className="chat-container">
        <h2>Ask Your Codebase</h2>

        <div className="chat-messages">
          {messages.map((message, index) => (
            <div
              key={index}
              className={`chat-message ${message.type}`}
            >
              <strong>
                {message.type === "question" ? "You" : "RepoLens"}
              </strong>

              <div className="message-content">
                <ReactMarkdown
                  remarkPlugins={[remarkGfm]}
                  components={{
                    code({ className, children, ...props }) {
                      const match = /language-(\w+)/.exec(
                        className || ""
                      );

                      if (!match) {
                        return (
                          <code className={className} {...props}>
                            {children}
                          </code>
                        );
                      }

                      return (
                        <SyntaxHighlighter
                          language={match[1]}
                          style={oneDark}
                          PreTag="div"
                        >
                          {String(children).replace(/\n$/, "")}
                        </SyntaxHighlighter>
                      );
                    },
                  }}
                >
                  {message.content}
                </ReactMarkdown>
              </div>

              {message.sources && (
                <div className="sources">
                  <h4>Sources</h4>

                  {message.sources.map((source, sourceIndex) => (
                    <p key={sourceIndex}>
                      {source.file} (chunk {source.chunk_index})
                    </p>
                  ))}
                </div>
              )}
            </div>
          ))}

          {chatLoading && (
            <p>RepoLens is analyzing the code...</p>
          )}
        </div>

        <div className="chat-input">
          <input
            id="repository-question"
            name="question"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter") askQuestion();
            }}
            placeholder="Ask something about this repository..."
          />

          <button
            onClick={askQuestion}
            disabled={chatLoading || !question.trim()}
          >
            {chatLoading ? "Thinking..." : "Ask"}
          </button>
        </div>

        {chatError && <p className="error">{chatError}</p>}
      </div>

      <div className="graph-container">
        <ReactFlow
          nodes={nodes}
          edges={edges}
          onNodesChange={onNodesChange}
          onEdgesChange={onEdgesChange}
          onNodeClick={(_, node) => exploreFile(node.id)}
          fitView
        >
          <Background />
          <Controls />
          <MiniMap />
        </ReactFlow>
      </div>
    </div>
  );
}

export default App;
