import { KeyRound, Mail, ShieldCheck, Timer } from "lucide-react";

const SAMPLES = [
  ["Account", KeyRound, "My account got locked. How long until it unlocks?"],
  ["VPN", ShieldCheck, "What VPN server address should I use from home?"],
  ["Tickets", Timer, "What is the resolution target for a P2 ticket?"],
  ["Email", Mail, "Company mail is not showing in my iPhone Mail app."],
];

export default function Welcome({ onPick }) {
  return (
    <section className="welcome">
      <h2>What do you need help with?</h2>
      <p>Write your problem below, or pick a common one.</p>
      <div className="cards">
        {SAMPLES.map(([topic, Icon, question]) => (
          <button key={topic} className="card" onClick={() => onPick(question)}>
            <strong><Icon size={15} /> {topic}</strong>
            <span>{question}</span>
          </button>
        ))}
      </div>
    </section>
  );
}
