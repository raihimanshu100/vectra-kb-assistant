import { useEffect, useRef, useState } from "react";
import { Headset, RotateCcw, SendHorizontal } from "lucide-react";
import Message from "./Message.jsx";
import ThemeToggle from "./ThemeToggle.jsx";
import Welcome from "./Welcome.jsx";

async function fetchAnswer(question, history) {
  const response = await fetch("/api/answer", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question, history }),
  });
  if (response.status === 429) return { text: "Too many questions. Please wait a minute and try again." };
  if (!response.ok) throw new Error(response.status);
  const data = await response.json();
  return { text: data.answer, citations: data.citations, status: data.status };
}

export default function App() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const bottom = useRef(null);

  useEffect(() => {
    if (messages.length) bottom.current.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  async function ask(question) {
    if (!question.trim() || loading) return;
    // Short-term memory: the last 6 messages of this chat. New chat or a refresh clears it.
    const history = messages.slice(-6).map(({ role, text, status = "" }) => ({ role, text, status }));
    setMessages((list) => [...list, { role: "user", text: question }]);
    setInput("");
    setLoading(true);
    const reply = await fetchAnswer(question, history).catch(() => ({
      text: "The assistant is unavailable right now. Please try again in a minute.",
    }));
    setMessages((list) => [...list, { role: "bot", ...reply }]);
    setLoading(false);
  }

  return (
    <div className="app">
      <header>
        <div className="logo"><Headset size={20} /></div>
        <div>
          <h1>Vectra IT Help Desk</h1>
          <p>Answers from the IT knowledge base</p>
        </div>
        <div className="actions">
          {messages.length > 0 && (
            <button className="ghost" onClick={() => setMessages([])} disabled={loading}>
              <RotateCcw size={14} /> New chat
            </button>
          )}
          <ThemeToggle />
        </div>
      </header>

      <main aria-live="polite">
        {messages.length === 0 && <Welcome onPick={ask} />}
        {messages.map((message, i) => <Message key={i} {...message} />)}
        {loading && <div className="row bot"><div className="bubble typing" aria-label="Searching"><i /><i /><i /></div></div>}
        <div ref={bottom} />
      </main>

      <footer>
        <form onSubmit={(e) => { e.preventDefault(); ask(input); }}>
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Write your problem"
            aria-label="Your IT question"
            maxLength={1000}
            autoFocus
          />
          <button className="send" disabled={loading || !input.trim()} aria-label="Send">
            <SendHorizontal size={18} />
          </button>
        </form>
        <p>Do not share passwords or OTPs. For P1 emergencies, call ext. 4357.</p>
      </footer>
    </div>
  );
}
