import { useState } from "react";
import Markdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { AlertCircle, Check, Copy, FileText, Headset } from "lucide-react";

const newTab = { a: ({ node, ...props }) => <a {...props} target="_blank" rel="noreferrer" /> };

export default function Message({ role, text, citations = [], status }) {
  const [copied, setCopied] = useState(false);
  const needsTicket = status === "not_covered";
  if (role === "user") return <div className="row user"><div className="bubble">{text}</div></div>;

  function copy() {
    navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  }

  return (
    <div className="row bot">
      <div className="avatar"><Headset size={18} /></div>
      <div className={`bubble ${needsTicket ? "abstained" : ""}`}>
        {needsTicket && <div className="label"><AlertCircle size={14} /> Not answered from the knowledge base</div>}
        <Markdown remarkPlugins={[remarkGfm]} components={newTab}>{text}</Markdown>
        {citations.length > 0 && (
          <div className="sources">
            <FileText size={14} /> Source
            {citations.map((id) => <span key={id} className="chip">{id}</span>)}
            <button className="icon" onClick={copy} aria-label="Copy answer">
              {copied ? <Check size={15} /> : <Copy size={15} />}
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
