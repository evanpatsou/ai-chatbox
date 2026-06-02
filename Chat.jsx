import { useEffect, useRef, useState } from "react";
import { streamChat } from "../api.js";
import Message from "./Message.jsx";

const SUGGESTIONS = [
  "What audio products do you have?",
  "Show me laptops under $1500",
  "Which monitors are in stock?",
];

export default function Chat() {
  const [messages, setMessages] = useState([
    {
      role: "assistant",
      content:
        "Hi — I can help you find anything in our catalog. Ask me about products, prices, or what's in stock.",
    },
  ]);
  const [input, setInput] = useState("");
  const [status, setStatus] = useState(null); // transient "searching…" label
  const [busy, setBusy] = useState(false);
  const scrollRef = useRef(null);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [messages, status]);

  async function send(text) {
    const trimmed = text.trim();
    if (!trimmed || busy) return;

    const history = [...messages, { role: "user", content: trimmed }];
    // Add the user message + an empty assistant slot we'll stream into.
    setMessages([...history, { role: "assistant", content: "" }]);
    setInput("");
    setBusy(true);
    setStatus(null);

    const appendToLast = (chunk) =>
      setMessages((prev) => {
        const next = [...prev];
        next[next.length - 1] = {
          ...next[next.length - 1],
          content: next[next.length - 1].content + chunk,
        };
        return next;
      });

    try {
      await streamChat(history, {
        onToken: (t) => {
          setStatus(null);
          appendToLast(t);
        },
        onStatus: (s) => setStatus(s),
        onError: (e) => appendToLast(`\n\n⚠️ ${e}`),
      });
    } finally {
      setBusy(false);
      setStatus(null);
    }
  }

  const lastIsStreamingBot =
    busy && messages.length > 0 && messages[messages.length - 1].role === "assistant";

  return (
    <div className="chat">
      <header className="chat__header">
        <div className="chat__mark" aria-hidden>✦</div>
        <div>
          <h1 className="chat__title">Site Assistant</h1>
          <p className="chat__subtitle">Ask me to find anything in the catalog</p>
        </div>
      </header>

      <div className="chat__scroll" ref={scrollRef}>
        {messages.map((m, i) => (
          <Message
            key={i}
            role={m.role}
            content={m.content}
            streaming={lastIsStreamingBot && i === messages.length - 1 && !m.content}
          />
        ))}

        {status && (
          <div className="status">
            <span className="status__dots"><i /><i /><i /></span>
            {status}…
          </div>
        )}

        {messages.length === 1 && (
          <div className="suggestions">
            {SUGGESTIONS.map((s) => (
              <button key={s} className="chip" onClick={() => send(s)}>
                {s}
              </button>
            ))}
          </div>
        )}
      </div>

      <div className="composer">
        <input
          className="composer__input"
          placeholder="Ask about products, prices, availability…"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && send(input)}
          disabled={busy}
        />
        <button
          className="composer__send"
          onClick={() => send(input)}
          disabled={busy || !input.trim()}
          aria-label="Send"
        >
          ↑
        </button>
      </div>
    </div>
  );
}
