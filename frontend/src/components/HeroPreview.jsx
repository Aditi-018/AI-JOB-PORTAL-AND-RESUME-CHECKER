import { Lightbulb, Sparkles } from "lucide-react";
import { Avatar, ScoreRing } from "./bits.jsx";

// Example numbers only. They follow the real rule: 5*35 + 8*30 + 6*20 + 7*15 = 640 -> 64.
const BARS = [
  ["Impact", 5],
  ["Skills fit", 8],
  ["ATS readiness", 6],
  ["Clarity", 7],
];

/** Home-page illustration of a resume review, built from the real components. */
export default function HeroPreview() {
  return (
    <figure className="preview" aria-label="Example of a resume review: a score of 64, four criteria, matched and missing skills">
      <div className="preview-glow" aria-hidden="true" />
      <div className="preview-card card" aria-hidden="true">
        <div className="preview-head">
          <Avatar name="Arjun Verma" size={42} />
          <div>
            <p className="preview-name">Arjun Verma</p>
            <p className="muted small">Backend developer, 1 year</p>
          </div>
          <ScoreRing value={64} size={76} label="Example score" />
        </div>
        <div className="preview-bars">
          {BARS.map(([label, score]) => (
            <div key={label} className="mini-bar">
              <span>{label}</span>
              <span className="bar">
                <span style={{ width: `${score * 10}%` }} />
              </span>
              <b>{score}</b>
            </div>
          ))}
        </div>
        <ul className="skills">
          <li className="skill has">Python</li>
          <li className="skill has">FastAPI</li>
          <li className="skill has">Docker</li>
          <li className="skill lacks">Kubernetes</li>
        </ul>
      </div>
      <div className="preview-tip card" aria-hidden="true">
        <span className="tile tile-warn">
          <Lightbulb size={16} />
        </span>
        <p>
          <b>Fix first</b>
          “Worked on various backend tasks” says nothing. Add numbers.
        </p>
      </div>
      <div className="preview-chat card" aria-hidden="true">
        <Sparkles size={15} />3 Python jobs in Bengaluru fit your resume
      </div>
    </figure>
  );
}
