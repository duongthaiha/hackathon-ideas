import { useState, useEffect, useRef, useCallback } from "react";
import type { Assessment } from "../types/assessment";

interface ChatMessage {
  role: string;
  author: string;
  content: string;
}

interface ChatPanelProps {
  assessment: Assessment;
}

const AUTHOR_COLORS: Record<string, string> = {
  ImpactManager: "#2563eb",
  NetworkSME: "#059669",
  DataSME: "#7c3aed",
  SecuritySME: "#dc2626",
  FinanceSME: "#d97706",
  LegalSME: "#0891b2",
  User: "#374151",
  System: "#6b7280",
};

function getAuthorColor(author: string): string {
  return AUTHOR_COLORS[author] || "#374151";
}

function getAuthorLabel(author: string): string {
  const labels: Record<string, string> = {
    ImpactManager: "🎯 Impact Manager",
    NetworkSME: "🌐 Network SME",
    DataSME: "📊 Data SME",
    SecuritySME: "🔒 Security SME",
    FinanceSME: "💰 Finance SME",
    LegalSME: "⚖️ Legal SME",
    User: "👤 You",
    System: "⚙️ System",
  };
  return labels[author] || author;
}

export default function ChatPanel({ assessment }: ChatPanelProps) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [isConnected, setIsConnected] = useState(false);
  const [isRunning, setIsRunning] = useState(false);
  const [isIdle, setIsIdle] = useState(false);
  const wsRef = useRef<WebSocket | null>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(scrollToBottom, [messages]);

  const connect = useCallback(() => {
    const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
    const host = window.location.host;
    const wsUrl = `${protocol}//${host}/ws/assessments/${assessment.id}/chat`;

    const ws = new WebSocket(wsUrl);
    wsRef.current = ws;

    ws.onopen = () => setIsConnected(true);

    ws.onmessage = (event) => {
      const msg: ChatMessage = JSON.parse(event.data);
      setMessages((prev) => [...prev, msg]);

      if (msg.role === "system" && msg.content.includes("started")) {
        setIsRunning(true);
        setIsIdle(false);
      }
      if (msg.role === "system" && (msg.content.includes("complete") || msg.content.includes("completed"))) {
        setIsRunning(false);
        setIsIdle(true);
      }
      if (msg.role === "system" && msg.content.includes("Error")) {
        setIsRunning(false);
      }
      if (msg.role === "system" && msg.content.includes("reset")) {
        setIsRunning(false);
        setIsIdle(false);
      }
    };

    ws.onclose = () => {
      setIsConnected(false);
      setIsRunning(false);
    };

    ws.onerror = () => {
      setIsConnected(false);
    };

    return ws;
  }, [assessment.id]);

  useEffect(() => {
    const ws = connect();
    return () => {
      ws.close();
    };
  }, [connect]);

  // If history is loaded on connect, mark as idle
  useEffect(() => {
    if (messages.length > 0 && !isRunning) {
      const hasCompletionMsg = messages.some(
        (m) => m.role === "system" && (m.content.includes("complete") || m.content.includes("completed"))
      );
      if (hasCompletionMsg) {
        setIsIdle(true);
      }
    }
  }, [messages.length > 0]); // eslint-disable-line react-hooks/exhaustive-deps

  const startChat = () => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      setMessages([]);
      wsRef.current.send(JSON.stringify({ type: "start" }));
      // Auto-send the initial user message after a brief delay to let the session initialize
      setTimeout(() => {
        if (wsRef.current?.readyState === WebSocket.OPEN) {
          wsRef.current.send(
            JSON.stringify({
              type: "message",
              content: "Use the data provided start the estimate the impact",
            })
          );
        }
      }, 500);
    }
  };

  const resetChat = () => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ type: "reset" }));
      setMessages([]);
      setIsRunning(false);
      setIsIdle(false);
    }
  };

  const sendMessage = () => {
    const trimmed = input.trim();
    if (!trimmed || !wsRef.current || wsRef.current.readyState !== WebSocket.OPEN) return;

    wsRef.current.send(JSON.stringify({ type: "message", content: trimmed }));
    setInput("");
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  return (
    <div className="chat-panel">
      <div className="chat-header">
        <h3>🤖 Multi-Agent Assessment Chat</h3>
        <div className="chat-status">
          <span className={`status-dot ${isConnected ? "connected" : "disconnected"}`} />
          {isConnected ? "Connected" : "Disconnected"}
          {messages.length > 0 && (
            <button
              className="btn-reset chat-reset-btn"
              onClick={resetChat}
              disabled={!isConnected}
              title="Reset chat"
            >
              🔄 Reset
            </button>
          )}
        </div>
      </div>

      <div className="chat-messages">
        {messages.length === 0 && (
          <div className="chat-empty">
            <p>Click "Start Assessment Chat" to begin the multi-agent discussion.</p>
            <p>
              The Impact Manager will coordinate Network, Data, Security, Finance,
              and Legal SMEs to evaluate your assessment.
            </p>
          </div>
        )}
        {messages.map((msg, i) => (
          <div key={i} className={`chat-message chat-${msg.role}`}>
            <div
              className="chat-author"
              style={{ color: getAuthorColor(msg.author) }}
            >
              {getAuthorLabel(msg.author)}
            </div>
            <div className="chat-content">
              {msg.content.split("\n").map((line, j) => (
                <span key={j}>
                  {line}
                  {j < msg.content.split("\n").length - 1 && <br />}
                </span>
              ))}
            </div>
          </div>
        ))}
        <div ref={messagesEndRef} />
      </div>

      <div className="chat-input-area">
        {!isRunning && !isIdle && messages.length === 0 && (
          <button
            className="btn-primary chat-start-btn"
            onClick={startChat}
            disabled={!isConnected}
          >
            Start Assessment Chat
          </button>
        )}

        <div className="chat-input-row">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder={
              isRunning
                ? "Agents are responding... add context if needed"
                : isIdle
                  ? "Ask a follow-up question..."
                  : "Type a message..."
            }
            disabled={!isConnected}
            className="chat-input"
          />
          <button
            onClick={sendMessage}
            disabled={!isConnected || !input.trim()}
            className="btn-primary chat-send-btn"
          >
            Send
          </button>
        </div>
      </div>
    </div>
  );
}
