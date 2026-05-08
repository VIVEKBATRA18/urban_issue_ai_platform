import React from "react";
import Navbar from "../components/Navbar";

const METRICS = [
  {
    label: "Accuracy",
    value: "92%",
    description: "Overall correctness of predictions",
  },
  {
    label: "Precision",
    value: "90%",
    description: "How often predicted issues are correct",
  },
  {
    label: "Recall",
    value: "91%",
    description: "How many real issues are correctly detected",
  },
  {
    label: "F1 Score",
    value: "90%",
    description: "Balanced measure of precision and recall",
  },
];

const MATRIX = [
  [74, 6, 5],
  [7, 69, 8],
  [4, 9, 71],
];

const LABELS = ["Road", "Garbage", "Water"];

export default function ModelPerformance() {
  return (
    <div className="model-performance-page">
      <style>{`
        .model-performance-page {
          min-height: 100vh;
          background: #020617;
          color: #f8fafc;
          font-family: 'Inter', sans-serif;
        }
        .performance-container {
          max-width: 1100px;
          margin: 0 auto;
          padding: 40px 20px 70px;
        }
        .performance-header {
          text-align: center;
          margin: 20px 0 36px;
        }
        .performance-header h1 {
          margin: 0;
          font-size: clamp(2rem, 3vw, 2.8rem);
          font-weight: 800;
          background: linear-gradient(to right, #ffffff, #60a5fa);
          -webkit-background-clip: text;
          -webkit-text-fill-color: transparent;
        }
        .performance-header p {
          margin: 12px auto 0;
          max-width: 700px;
          color: #94a3b8;
          font-size: 1rem;
        }
        .metrics-grid {
          display: grid;
          grid-template-columns: repeat(2, minmax(220px, 1fr));
          gap: 16px;
          margin-bottom: 36px;
        }
        .metric-card {
          background: rgba(15, 23, 42, 0.75);
          border: 1px solid rgba(148, 163, 184, 0.3);
          border-radius: 16px;
          padding: 20px;
          box-shadow: 0 12px 26px rgba(2, 6, 23, 0.25);
        }
        .metric-label {
          color: #93c5fd;
          font-size: 0.8rem;
          font-weight: 700;
          letter-spacing: 0.7px;
          text-transform: uppercase;
        }
        .metric-value {
          margin-top: 10px;
          font-size: 2rem;
          font-weight: 800;
          color: #f8fafc;
        }
        .metric-description {
          margin-top: 8px;
          color: #cbd5e1;
          font-size: 0.9rem;
          line-height: 1.5;
        }
        .matrix-section {
          background: rgba(15, 23, 42, 0.6);
          border: 1px solid rgba(148, 163, 184, 0.25);
          border-radius: 18px;
          padding: 22px;
        }
        .matrix-title {
          margin: 0 0 16px;
          font-size: 1.2rem;
          font-weight: 700;
          color: #dbeafe;
        }
        .matrix-wrapper {
          display: grid;
          grid-template-columns: auto 1fr;
          gap: 14px;
          align-items: center;
        }
        .actual-label {
          writing-mode: vertical-rl;
          transform: rotate(180deg);
          color: #93c5fd;
          font-size: 0.76rem;
          font-weight: 700;
          letter-spacing: 0.6px;
          text-transform: uppercase;
        }
        .matrix-content {
          display: flex;
          flex-direction: column;
          gap: 10px;
        }
        .predicted-label {
          color: #93c5fd;
          font-size: 0.76rem;
          font-weight: 700;
          letter-spacing: 0.6px;
          text-transform: uppercase;
          text-align: center;
        }
        .matrix-grid {
          display: grid;
          grid-template-columns: auto repeat(3, minmax(70px, 1fr));
          gap: 8px;
          align-items: stretch;
        }
        .matrix-axis-label {
          display: flex;
          align-items: center;
          justify-content: center;
          font-size: 0.8rem;
          font-weight: 700;
          color: #cbd5e1;
          background: rgba(30, 41, 59, 0.7);
          border: 1px solid rgba(148, 163, 184, 0.2);
          border-radius: 10px;
          min-height: 46px;
          padding: 4px 8px;
        }
        .matrix-cell {
          display: flex;
          align-items: center;
          justify-content: center;
          border-radius: 10px;
          font-size: 0.95rem;
          font-weight: 700;
          color: #0f172a;
          min-height: 46px;
          border: 1px solid rgba(15, 23, 42, 0.1);
        }
        .insight-box {
          margin-top: 20px;
          padding: 14px 16px;
          border-left: 4px solid #3b82f6;
          border-radius: 10px;
          background: rgba(30, 41, 59, 0.45);
          color: #cbd5e1;
          line-height: 1.55;
          font-size: 0.92rem;
        }
        .prototype-note {
          margin-top: 16px;
          padding: 12px 14px;
          border: 1px solid rgba(250, 204, 21, 0.45);
          background: rgba(234, 179, 8, 0.12);
          color: #fde68a;
          border-radius: 10px;
          font-size: 0.88rem;
          line-height: 1.5;
        }
        @media (max-width: 760px) {
          .metrics-grid {
            grid-template-columns: 1fr;
          }
          .matrix-grid {
            grid-template-columns: repeat(3, minmax(58px, 1fr));
          }
          .matrix-axis-label {
            display: none;
          }
        }
      `}</style>

      <Navbar />

      <div className="performance-container">
        <header className="performance-header">
          <h1>AI Model Performance</h1>
          <p>Evaluation metrics of the intelligent issue detection system</p>
        </header>

        <section className="metrics-grid">
          {METRICS.map((metric) => (
            <article key={metric.label} className="metric-card">
              <div className="metric-label">{metric.label}</div>
              <div className="metric-value">{metric.value}</div>
              <div className="metric-description">{metric.description}</div>
            </article>
          ))}
        </section>

        <section className="matrix-section">
          <h2 className="matrix-title">Confusion Matrix</h2>
          <div className="matrix-wrapper">
            <div className="actual-label">Actual</div>
            <div className="matrix-content">
              <div className="predicted-label">Predicted</div>
              <div className="matrix-grid">
                <div className="matrix-axis-label"></div>
                {LABELS.map((label) => (
                  <div key={`col-${label}`} className="matrix-axis-label">{label}</div>
                ))}

                {MATRIX.map((row, rowIndex) => (
                  <React.Fragment key={`row-${LABELS[rowIndex]}`}>
                    <div className="matrix-axis-label">{LABELS[rowIndex]}</div>
                    {row.map((value, colIndex) => {
                      const isDiagonal = rowIndex === colIndex;
                      const bg = isDiagonal
                        ? "rgba(34, 197, 94, 0.85)"
                        : value > 8
                        ? "rgba(251, 191, 36, 0.75)"
                        : "rgba(191, 219, 254, 0.8)";

                      return (
                        <div
                          key={`cell-${rowIndex}-${colIndex}`}
                          className="matrix-cell"
                          style={{ background: bg }}
                        >
                          {value}
                        </div>
                      );
                    })}
                  </React.Fragment>
                ))}
              </div>
            </div>
          </div>

          <div className="insight-box">
            The model performs best in detecting road and garbage-related issues, with slightly lower accuracy in ambiguous cases.
          </div>
          <div className="prototype-note">
            This system uses a prototype ML pipeline. Models may be trained on limited or sample data and are intended for demonstration purposes.
          </div>
        </section>
      </div>
    </div>
  );
}
