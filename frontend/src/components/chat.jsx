import { useState } from "react";
import { sendQuestion } from "../api";

export default function Chat({ sessionId, onCitationClick }) {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");

  async function send() {
    if (!input.trim()) return;

    const question = input;
    setInput("");

    setMessages((m) => [
      ...m,
      { role: "user", text: question },
    ]);

    try {
      const data = await sendQuestion(question, sessionId);

      setMessages((m) => [
        ...m,
        {
          role: "bot",
          text: data.answer,
          citations: data.citations || [],
        },
      ]);
    } catch {
      setMessages((m) => [
        ...m,
        { role: "bot", text: "❌ Server error" },
      ]);
    }
  }

  return (
    <div className="chat-panel">
      <div className="chat-messages">
        {messages.map((m, i) => (
          <div key={i} className="message">
            <div className={m.role}>
              <b>{m.role === "user" ? "You" : "Bot"}:</b> {m.text}
            </div>

            {m.citations?.length > 0 && (
              <div className="citations">
                {m.citations.map((c, idx) => (
                  <span
                    key={idx}
                    className="citation"
                    onClick={() => onCitationClick(c.page)}
                    style={{ cursor: "pointer", marginRight: "6px" }}
                  >
                    [page {c.page}]
                  </span>
                ))}
              </div>
            )}
          </div>
        ))}
      </div>

      <div className="chat-input">
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && send()}
          placeholder="Ask something about the PDF…"
        />
        <button onClick={send}>Send</button>
      </div>
    </div>
  );
}
