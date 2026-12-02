// "Policy Help" chat: the client asks in their own words; the assistant replies like a helpful expert
// (answer, key points, next steps, sources) and then shows which of their active policies apply.
// Follow-up questions work because the last few messages are sent along as "history".
// The conversation is kept in sessionStorage, so it survives going to the claim form and back.
import { useEffect, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import useAuth from "../hooks/useAuth";
import { checkCoverage, isAssistantOffline } from "../services/assistantService";
import { getErrorMessage } from "../services/api";
import PageHeader from "../components/PageHeader";
import StatusBadge from "../components/StatusBadge";
import Icon from "../components/Icon";

const MIN_CHARS = 10;
const MAX_CHARS = 1000;
const HISTORY_TURNS = 6; // how many earlier messages the assistant sees
const STORAGE_KEY = "policyHelpChat";
const EXAMPLES = [
  "My mother was hospitalised 4 days for dengue",
  "I want to get cosmetic surgery on my nose",
  "My father needs a knee replacement operation next month",
  "My car was stolen from outside my house",
];
const VERDICTS = {
  likely_covered: { label: "Likely covered", tone: "green", icon: "check" },
  not_covered: { label: "Not covered", tone: "red", icon: "x" },
  unclear: { label: "Unclear", tone: "gray", icon: "alert" },
};
const OFFLINE_MESSAGE = "Policy Help is offline right now. Please try again later, or ask us in Help & Support.";

// sessionStorage can be unavailable (private mode): never let that break the page
const loadChat = () => {
  try {
    return JSON.parse(sessionStorage.getItem(STORAGE_KEY)) || [];
  } catch {
    return [];
  }
};
const saveChat = (messages) => {
  try {
    sessionStorage.setItem(STORAGE_KEY, JSON.stringify(messages));
  } catch {
    /* ignore */
  }
};

// Counts the seconds while waiting, so the user can see something is happening
function useElapsedSeconds(running) {
  const [seconds, setSeconds] = useState(0);
  useEffect(() => {
    if (!running) return undefined;
    setSeconds(0);
    const timer = setInterval(() => setSeconds((s) => s + 1), 1000);
    return () => clearInterval(timer);
  }, [running]);
  return seconds;
}

function Citations({ items }) {
  if (!items.length) return null;
  return (
    <ul className="citations">
      {items.map((c) => (
        <li key={`${c.document}-${c.section}-${c.page}`}>
          <Icon name="file" size={14} /> {c.document} · {c.section} · Page {c.page}
        </li>
      ))}
    </ul>
  );
}

function PolicyCard({ result, question }) {
  const navigate = useNavigate();
  const verdict = VERDICTS[result.verdict];
  const fileClaim = () =>
    navigate(`/client/claims?${new URLSearchParams({ purchase_id: result.purchase_id, description: question })}`);
  return (
    <div className={`verdict-card verdict-${verdict.tone}`}>
      <div className="verdict-head">
        <div>
          <strong>{result.policy_name}</strong>
          <span className="muted small"> · {result.policy_number}</span>
        </div>
        <StatusBadge status={result.verdict} label={verdict.label} tone={verdict.tone} />
      </div>
      <p className="verdict-reason"><Icon name={verdict.icon} size={16} /> {result.reason}</p>
      <Citations items={result.citations} />
      {result.verdict === "likely_covered" && (
        <button type="button" className="btn btn-primary btn-sm" onClick={fileClaim}>
          <Icon name="gavel" size={14} /> File claim
        </button>
      )}
    </div>
  );
}

function AssistantReply({ reply, question }) {
  const relevant = reply.results.filter((r) => r.relevant);
  const others = reply.results.filter((r) => !r.relevant);
  return (
    <div className="chat-reply">
      <p className="chat-answer">{reply.answer}</p>
      {reply.key_points.length > 0 && (
        <>
          <h3 className="small-heading">Key points</h3>
          <ul className="chat-list">{reply.key_points.map((k) => <li key={k}>{k}</li>)}</ul>
        </>
      )}
      {reply.next_steps.length > 0 && (
        <>
          <h3 className="small-heading">What to do next</h3>
          <ol className="chat-list">{reply.next_steps.map((s) => <li key={s}>{s}</li>)}</ol>
        </>
      )}
      {reply.sources.length > 0 && (
        <>
          <h3 className="small-heading">Sources</h3>
          <Citations items={reply.sources} />
        </>
      )}
      {reply.message && (
        <p><Link className="text-link" to="/client/policies">Browse plans</Link></p>
      )}

      {relevant.length > 0 && (
        <>
          <h3 className="small-heading">Your policies for this question</h3>
          <div className="verdict-grid">
            {relevant.map((r) => <PolicyCard key={r.purchase_id} result={r} question={question} />)}
          </div>
        </>
      )}
      {others.length > 0 && (
        <details className="other-policies">
          <summary>Other policies ({others.length}) - not related to this question</summary>
          <ul>
            {others.map((r) => <li key={r.purchase_id}><strong>{r.policy_name}</strong> · {r.policy_number}: {r.reason}</li>)}
          </ul>
        </details>
      )}
      <p className="disclaimer muted small"><Icon name="scales" size={14} /> {reply.disclaimer}</p>
    </div>
  );
}

function Message({ message, question }) {
  if (message.role === "user") {
    return <div className="chat-row chat-row-user"><div className="chat-bubble chat-bubble-user">{message.content}</div></div>;
  }
  return (
    <div className="chat-row">
      <span className="chat-avatar" aria-hidden="true"><Icon name="scales" size={18} /></span>
      <div className={`chat-bubble ${message.error ? "chat-bubble-error" : ""}`}>
        {message.error ? <p className="chat-answer">{message.error}</p> : <AssistantReply reply={message.reply} question={question} />}
      </div>
    </div>
  );
}

export default function CoverageCheckerPage() {
  const { user } = useAuth();
  const [messages, setMessages] = useState(loadChat); // [{ role: "user", content } | { role: "assistant", reply | error }]
  const [draft, setDraft] = useState("");
  const [loading, setLoading] = useState(false);
  const seconds = useElapsedSeconds(loading);
  const bottom = useRef(null);
  const firstName = (user?.full_name || "").split(" ")[0];

  useEffect(() => {
    saveChat(messages);
    bottom.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages, loading]);

  // Earlier messages sent to the backend: the user's questions and the assistant's answer text
  const historyFor = (list) =>
    list
      .filter((m) => m.role === "user" || m.reply)
      .map((m) => ({ role: m.role, content: (m.role === "user" ? m.content : m.reply.answer).slice(0, 2000) }))
      .slice(-HISTORY_TURNS);

  const send = async (text) => {
    const question = text.trim();
    if (question.length < MIN_CHARS || loading) return;
    const history = historyFor(messages);
    setMessages((list) => [...list, { role: "user", content: question }]);
    setDraft("");
    setLoading(true);
    try {
      const reply = await checkCoverage(question, history);
      setMessages((list) => [...list, { role: "assistant", reply }]);
    } catch (err) {
      const error = isAssistantOffline(err) ? OFFLINE_MESSAGE : getErrorMessage(err);
      setMessages((list) => [...list, { role: "assistant", error }]);
    } finally {
      setLoading(false);
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) { // Enter sends, Shift+Enter makes a new line
      e.preventDefault();
      send(draft);
    }
  };

  // The question each assistant reply answers (used to pre-fill the claim form)
  const questionBefore = (index) => [...messages.slice(0, index)].reverse().find((m) => m.role === "user")?.content || "";

  return (
    <>
      <PageHeader
        title="Policy Help"
        subtitle="Ask anything about your cover - answers are based on your policy documents"
        action={messages.length > 0 && (
          <button type="button" className="btn btn-ghost" disabled={loading} onClick={() => setMessages([])}>
            <Icon name="plus" size={16} /> New chat
          </button>
        )}
      />

      <div className="card chat-card">
        <div className="chat-log">
          <div className="chat-row">
            <span className="chat-avatar" aria-hidden="true"><Icon name="scales" size={18} /></span>
            <div className="chat-bubble">
              <p className="chat-answer">
                Hi{firstName ? ` ${firstName}` : ""}! Tell me what happened - an illness, an accident, a theft or a
                planned treatment - and I'll explain what your policies cover, what to watch out for and what to do next.
              </p>
              {messages.length === 0 && (
                <div className="chips">
                  {EXAMPLES.map((example) => (
                    <button key={example} type="button" className="chip chip-sm" onClick={() => send(example)}>{example}</button>
                  ))}
                </div>
              )}
            </div>
          </div>

          {messages.map((m, i) => <Message key={i} message={m} question={questionBefore(i)} />)}

          {loading && (
            <div className="chat-row">
              <span className="chat-avatar" aria-hidden="true"><Icon name="scales" size={18} /></span>
              <div className="chat-bubble chat-typing">
                <span className="typing-dots"><span /><span /><span /></span>
                <span className="muted small">Reading your policy documents… {seconds}s (usually 5–20 s)</span>
              </div>
            </div>
          )}
          <div ref={bottom} />
        </div>

        <form className="chat-composer" onSubmit={(e) => { e.preventDefault(); send(draft); }}>
          <label htmlFor="situation" className="sr-only">Your question</label>
          <textarea id="situation" rows="2" maxLength={MAX_CHARS} value={draft} disabled={loading}
            placeholder="Describe your situation… (Enter to send, Shift+Enter for a new line)"
            onChange={(e) => setDraft(e.target.value)} onKeyDown={handleKeyDown} />
          <div className="chat-composer-side">
            <span className="muted small char-count">{draft.length}/{MAX_CHARS}</span>
            <button type="submit" className="btn btn-primary" disabled={loading || draft.trim().length < MIN_CHARS}>
              {loading ? <span className="spinner" /> : <Icon name="arrow" size={16} />} Send
            </button>
          </div>
        </form>
      </div>
    </>
  );
}
