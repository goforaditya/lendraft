import React, { useState, useEffect, useRef, useCallback } from 'react';
import ForceGraph2D from 'react-force-graph-2d';
import { chat, getGraph } from './api';

interface Message {
    role: string;
    content: string;
}

interface GraphNode {
    id: string;
    label: string;
    group: number;
}

interface GraphLink {
    source: string;
    target: string;
    label?: string;
}

interface GraphData {
    nodes: GraphNode[];
    links: GraphLink[];
}

interface ProcessingStep {
    step: number;
    icon: string;
    action: string;
    detail: string;
    timestamp: number;
}

function App() {
    const [messages, setMessages] = useState<Message[]>([
        { role: 'system', content: 'Welcome to the Idea Incubator! 🚀 Paste your ideas using "Ingest this text: <your idea>" and watch your knowledge graph grow.' }
    ]);
    const [input, setInput] = useState('');
    const [graphData, setGraphData] = useState<GraphData>({ nodes: [], links: [] });
    const [isLoading, setIsLoading] = useState(false);
    const [currentNode, setCurrentNode] = useState<string>("Supervisor");
    const [processingSteps, setProcessingSteps] = useState<ProcessingStep[]>([]);
    const [showTimeline, setShowTimeline] = useState(true);
    const fileInputRef = useRef<HTMLInputElement>(null);
    const graphRef = useRef<any>(null);
    const timelineRef = useRef<HTMLDivElement>(null);

    // Fetch graph data from backend
    const fetchGraph = useCallback(async () => {
        try {
            const response = await getGraph();
            if (response.success && response.graph) {
                setGraphData(response.graph);
            }
        } catch (error) {
            console.error('Failed to fetch graph:', error);
        }
    }, []);

    // Load graph on mount
    useEffect(() => {
        fetchGraph();
    }, [fetchGraph]);

    // Auto-fit graph when data changes
    useEffect(() => {
        if (graphRef.current && graphData.nodes.length > 0) {
            setTimeout(() => {
                graphRef.current.zoomToFit(400, 50);
            }, 500);
        }
    }, [graphData]);

    // Auto-scroll timeline
    useEffect(() => {
        if (timelineRef.current) {
            timelineRef.current.scrollTop = timelineRef.current.scrollHeight;
        }
    }, [processingSteps]);

    const sendMessage = async () => {
        if (!input.trim()) return;

        const userMsg: Message = { role: 'user', content: input };
        setMessages(prev => [...prev, userMsg]);
        setInput('');
        setIsLoading(true);
        setProcessingSteps([]);

        try {
            const threadId = "default_thread";
            const userId = "default_user";
            const response = await chat(input, threadId, userId);

            // Update node indicator
            if (response.node) {
                setCurrentNode(response.node);
            }

            // Update processing steps
            if (response.processing_steps) {
                setProcessingSteps(response.processing_steps);
            }

            // Update graph if returned
            if (response.graph && response.graph.nodes) {
                setGraphData(response.graph);
            }

            const botMsg: Message = {
                role: 'assistant',
                content: response.response || "Processed successfully."
            };
            setMessages(prev => [...prev, botMsg]);

        } catch (error) {
            console.error(error);
            setMessages(prev => [...prev, { role: 'assistant', content: "Error processing request. Please try again." }]);
            setProcessingSteps([{
                step: 1,
                icon: "❌",
                action: "Error occurred",
                detail: "Failed to process request",
                timestamp: 0
            }]);
        } finally {
            setIsLoading(false);
        }
    };

    const handleFileUpload = (event: React.ChangeEvent<HTMLInputElement>) => {
        const file = event.target.files?.[0];
        if (!file) return;

        const reader = new FileReader();
        reader.onload = (e) => {
            const text = e.target?.result as string;
            setInput(`Ingest this text:\n\n${text}`);
        };
        reader.readAsText(file);
    };

    // Custom node renderer for the graph with category-based colors
    const nodeCanvasObject = useCallback((node: any, ctx: CanvasRenderingContext2D, globalScale: number) => {
        const label = node.label || node.id;
        const fontSize = 12 / globalScale;
        ctx.font = `${fontSize}px Inter, sans-serif`;

        // Node circle - size based on type
        const radius = node.group === 1 ? 10 : 6;
        ctx.beginPath();
        ctx.arc(node.x, node.y, radius, 0, 2 * Math.PI);

        // Color based on group/category
        // 1 = Idea (purple), 2 = Technology (cyan), 3 = Business (orange), 4 = Platform (green), 5 = Other (gray)
        const colors: Record<number, string> = {
            1: '#4f46e5', // Ideas - indigo
            2: '#06b6d4', // Technology - cyan
            3: '#f59e0b', // Business - amber
            4: '#10b981', // Platform - emerald
            5: '#64748b'  // Other - slate
        };
        ctx.fillStyle = colors[node.group] || '#64748b';
        ctx.fill();

        // White border
        ctx.strokeStyle = '#ffffff';
        ctx.lineWidth = 2 / globalScale;
        ctx.stroke();

        // Label
        ctx.textAlign = 'center';
        ctx.textBaseline = 'top';
        ctx.fillStyle = '#1e293b';

        // Truncate long labels
        const maxLabelLength = 20;
        const displayLabel = label.length > maxLabelLength
            ? label.substring(0, maxLabelLength) + '...'
            : label;
        ctx.fillText(displayLabel, node.x, node.y + radius + 2);
    }, []);

    return (
        <div className="app-container">
            {/* Sidebar / Chat */}
            <div className="chat-panel">
                <div className="chat-header">
                    <h2>LangGraph Research Assistant</h2>
                    <div className="status-badge">{currentNode}</div>
                </div>

                <div className="messages-list">
                    {messages.map((m, i) => (
                        <div key={i} className={`message ${m.role}`}>
                            <div className="message-content">{m.content}</div>
                        </div>
                    ))}
                    {isLoading && <div className="message assistant">Thinking...</div>}
                </div>

                <div className="input-area">
                    <textarea
                        value={input}
                        onChange={(e) => setInput(e.target.value)}
                        placeholder="Type 'Ingest this text: <your idea>' to add ideas to the graph..."
                        onKeyDown={(e) => e.key === 'Enter' && !e.shiftKey && sendMessage()}
                    />
                    <div className="action-buttons">
                        <input
                            type="file"
                            ref={fileInputRef}
                            style={{ display: 'none' }}
                            accept=".txt,.md"
                            onChange={handleFileUpload}
                        />
                        <button className="upload-btn" onClick={() => fileInputRef.current?.click()}>
                            📎
                        </button>
                        <button onClick={sendMessage} disabled={isLoading}>Send</button>
                    </div>
                </div>
            </div>

            {/* Processing Timeline Panel */}
            <div className={`timeline-panel ${showTimeline ? 'visible' : 'collapsed'}`}>
                <div className="timeline-header">
                    <h3>⚡ Processing Pipeline</h3>
                    <button
                        className="toggle-btn"
                        onClick={() => setShowTimeline(!showTimeline)}
                    >
                        {showTimeline ? '◀' : '▶'}
                    </button>
                </div>

                {showTimeline && (
                    <div className="timeline-content" ref={timelineRef}>
                        {processingSteps.length === 0 ? (
                            <div className="timeline-empty">
                                <div className="empty-icon">🔄</div>
                                <p>Send a message to see the processing pipeline in action!</p>
                            </div>
                        ) : (
                            <div className="timeline-steps">
                                {processingSteps.map((step, idx) => (
                                    <div
                                        key={idx}
                                        className={`timeline-step ${idx === processingSteps.length - 1 ? 'active' : ''}`}
                                        style={{ animationDelay: `${idx * 0.1}s` }}
                                    >
                                        <div className="step-connector">
                                            <div className="step-line"></div>
                                            <div className="step-dot">{step.icon}</div>
                                        </div>
                                        <div className="step-content">
                                            <div className="step-header">
                                                <span className="step-number">Step {step.step}</span>
                                                <span className="step-time">{step.timestamp.toFixed(2)}s</span>
                                            </div>
                                            <div className="step-action">{step.action}</div>
                                            <div className="step-detail">{step.detail}</div>
                                        </div>
                                    </div>
                                ))}
                            </div>
                        )}
                    </div>
                )}
            </div>

            {/* Visualization Panel */}
            <div className="viz-panel">
                {/* Graph Stats */}
                {graphData.nodes.length > 0 && (
                    <div className="graph-stats">
                        <div className="stat">
                            <span>Nodes:</span>
                            <span className="stat-value">{graphData.nodes.length}</span>
                        </div>
                        <div className="stat">
                            <span>Links:</span>
                            <span className="stat-value">{graphData.links.length}</span>
                        </div>
                    </div>
                )}

                {/* Graph or Empty State */}
                {graphData.nodes.length > 0 ? (
                    <div className="graph-container">
                        <ForceGraph2D
                            ref={graphRef}
                            graphData={graphData}
                            nodeCanvasObject={nodeCanvasObject}
                            nodePointerAreaPaint={(node: any, color, ctx) => {
                                ctx.beginPath();
                                ctx.arc(node.x, node.y, 10, 0, 2 * Math.PI);
                                ctx.fillStyle = color;
                                ctx.fill();
                            }}
                            linkCanvasObject={(link: any, ctx, globalScale) => {
                                const start = link.source;
                                const end = link.target;

                                if (typeof start !== 'object' || typeof end !== 'object') return;

                                // Draw the link line
                                ctx.beginPath();
                                ctx.moveTo(start.x, start.y);
                                ctx.lineTo(end.x, end.y);
                                ctx.strokeStyle = '#cbd5e1';
                                ctx.lineWidth = 1.5;
                                ctx.stroke();

                                // Draw relationship label
                                const label = link.label || '';
                                if (label) {
                                    const midX = (start.x + end.x) / 2;
                                    const midY = (start.y + end.y) / 2;

                                    const fontSize = 8 / globalScale;
                                    ctx.font = `${fontSize}px Inter, sans-serif`;
                                    ctx.textAlign = 'center';
                                    ctx.textBaseline = 'middle';

                                    // Background for label
                                    const textWidth = ctx.measureText(label).width;
                                    ctx.fillStyle = 'rgba(255, 255, 255, 0.9)';
                                    ctx.fillRect(midX - textWidth / 2 - 2, midY - fontSize / 2 - 1, textWidth + 4, fontSize + 2);

                                    // Label text
                                    ctx.fillStyle = '#64748b';
                                    ctx.fillText(label, midX, midY);
                                }
                            }}
                            linkDirectionalParticles={2}
                            linkDirectionalParticleWidth={3}
                            linkDirectionalParticleColor={() => '#4f46e5'}
                            backgroundColor="transparent"
                            enableNodeDrag={true}
                            enableZoomPanInteraction={true}
                        />
                    </div>
                ) : (
                    <div className="empty-graph">
                        <div className="icon">🌐</div>
                        <h3>Your Knowledge Graph is Empty</h3>
                        <p>Start by ingesting some ideas to build your graph!</p>
                    </div>
                )}

                {/* Legend */}
                {graphData.nodes.length > 0 && (
                    <div className="graph-legend">
                        <div className="legend-item">
                            <div className="legend-dot" style={{ background: '#4f46e5' }}></div>
                            <span>Ideas</span>
                        </div>
                        <div className="legend-item">
                            <div className="legend-dot" style={{ background: '#06b6d4' }}></div>
                            <span>Technology</span>
                        </div>
                        <div className="legend-item">
                            <div className="legend-dot" style={{ background: '#f59e0b' }}></div>
                            <span>Business</span>
                        </div>
                        <div className="legend-item">
                            <div className="legend-dot" style={{ background: '#10b981' }}></div>
                            <span>Platform</span>
                        </div>
                    </div>
                )}
            </div>
        </div>
    );
}

export default App;
