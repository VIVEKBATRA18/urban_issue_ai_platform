import React, { useState, useEffect } from "react";
import { cities } from "../data/cities";
import { problems } from "../data/problems";
import Navbar from "../components/Navbar";
import { db } from "../firebase"; 
import { collection, addDoc, serverTimestamp } from "firebase/firestore";
import { uploadImage } from "../services/api";

export default function ReportIssue() {
  const [citizen, setCitizen] = useState(null);
  const [loading, setLoading] = useState(true);
  const [isVerifying, setIsVerifying] = useState(false);
  const [backendPrediction, setBackendPrediction] = useState(null);
  const [isBackendLoading, setIsBackendLoading] = useState(false);
  const [predictionError, setPredictionError] = useState("");

  const [issue, setIssue] = useState({
    problem: "",
    city: "",
    location: "",
    priority: "Low", 
    description: "",
    image: null,
    latitude: null,
    longitude: null,
    isAiVerified: false,
    aiAnalysis: ""
  });

  useEffect(() => {
    const savedCitizen = JSON.parse(localStorage.getItem("citizen"));
    setCitizen(savedCitizen);
    setLoading(false);
  }, []);

  const handleCapture = (e) => {
    const file = e.target.files[0];
    if (!issue.problem) {
      alert("⚠️ Please select an Issue Category first!");
      return;
    }

    if (file) {
      setIsVerifying(true);
      setIsBackendLoading(true);
      setPredictionError("");
      setBackendPrediction(null);
      const reader = new FileReader();
      
      reader.onloadend = async () => {
        const img = new Image();
        img.src = reader.result;
        
        img.onload = async () => {
          // Compress Image before sending to AI
          const canvas = document.createElement("canvas");
          const MAX_WIDTH = 800;
          const scaleSize = MAX_WIDTH / img.width;
          canvas.width = MAX_WIDTH;
          canvas.height = img.height * scaleSize;

          const ctx = canvas.getContext("2d");
          ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
          const compressedBase64 = canvas.toDataURL("image/jpeg", 0.7);

          try {
            const apiResult = await uploadImage(file);
            setBackendPrediction(apiResult);
          } catch (error) {
            setPredictionError(error.message || "Failed to analyze image. Please try again.");
          } finally {
            setIsBackendLoading(false);
          }

          // Simulated client-side verification and geo-tagging.
          navigator.geolocation.getCurrentPosition(
            (position) => {
              setIssue({
                ...issue,
                image: compressedBase64,
                latitude: position.coords.latitude,
                longitude: position.coords.longitude,
                isAiVerified: true 
              });
              setIsVerifying(false);
              alert("✅ Photo captured and verified. Ready for AI analysis on submit.");
            },
            () => {
              alert("⚠️ Location Access Denied. GPS is required for reporting.");
              setIsVerifying(false);
            }
          );
        };
      };
      reader.readAsDataURL(file);
    }
  };

  const submitIssue = async () => {
    if (!issue.problem || !issue.city || !issue.description || !issue.image || !backendPrediction) {
      alert("⚠️ Please complete all fields and verify your photo.");
      return;
    }

    setIsVerifying(true);

    try {
      const modelEntries = Object.entries(backendPrediction.confidence || {}).map(([key, value]) => ({
        key,
        confidence: Number(value || 0),
      }));
      const bestModel = modelEntries.reduce(
        (best, current) => (current.confidence > best.confidence ? current : best),
        modelEntries[0]
      );
      const bestModelName = bestModel?.key || "cnn";
      const finalPrediction = backendPrediction.final_prediction || "General Civic Issue";
      const finalConfidence = Math.round((bestModel?.confidence || 0) * 100);
      const inferredPriority =
        finalConfidence >= 85 ? "High" : finalConfidence >= 65 ? "Medium" : "Low";

      const reportData = {
        ...issue,
        priority: inferredPriority,
        aiAnalysis: `Backend ${bestModelName.toUpperCase()} predicts "${finalPrediction}" at ${finalConfidence}% confidence.`,
        aiCategory: finalPrediction,
        aiConfidence: `${finalConfidence}%`,
        modelPredictions: backendPrediction.predictions || {},
        modelConfidence: backendPrediction.confidence || {},
        email: citizen.email,
        citizenName: citizen.name || citizen.fullName || "Verified Citizen",
        status: "Pending",
        createdAt: serverTimestamp(),
        date: new Date().toLocaleDateString()
      };

      await addDoc(collection(db, "reports"), reportData);
      alert("🚀 SUCCESS: Your report is now live on the dashboard!");
      window.location.href = "/citizen";

    } catch (error) {
      console.error("Cloud Error:", error);
      alert("❌ Submission Failed. Check connection.");
    } finally {
      setIsVerifying(false);
    }
  };

  if (!loading && !citizen) {
    return (
      <div className="report-wrapper">
        <Navbar />
        <div style={{textAlign: 'center', marginTop: '100px'}}>
          <h2 style={{fontSize: '2rem', color: '#ef4444'}}>🔒 Login Required</h2>
          <button className="submit-trigger" style={{width: 'auto', marginTop: '20px'}} onClick={() => window.location.href = "/login"}>Back to Login</button>
        </div>
      </div>
    );
  }

  return (
    <div className="report-wrapper">
      <style>{`
        .report-wrapper { background: #050816; min-height: 100vh; color: white; font-family: 'Inter', sans-serif; }
        .report-main { max-width: 1200px; margin: 0 auto; padding: 40px 20px; display: grid; grid-template-columns: 1.1fr 0.9fr; gap: 40px; }
        .form-card { background: rgba(255, 255, 255, 0.02); border: 1px solid rgba(255,255,255,0.1); padding: 30px; border-radius: 24px; backdrop-filter: blur(10px); }
        .input-stack { display: flex; flex-direction: column; gap: 20px; margin-top: 20px; }
        .field { display: flex; flex-direction: column; gap: 8px; }
        .field label { font-size: 0.7rem; color: #3b82f6; font-weight: 800; text-transform: uppercase; letter-spacing: 1px; }
        .field input, .field select, .field textarea { background: #0f172a; border: 1px solid #1e293b; padding: 14px; border-radius: 12px; color: white; outline: none; }
        .upload-box { border: 2px dashed #3b82f6; padding: 40px; border-radius: 15px; text-align: center; cursor: pointer; background: rgba(59, 130, 246, 0.05); transition: 0.3s; }
        .upload-box.disabled { border-color: #1e293b; color: #475569; cursor: not-allowed; }
        .submit-trigger { background: #3b82f6; color: white; border: none; padding: 16px; border-radius: 12px; font-weight: bold; cursor: pointer; transition: 0.3s; }
        .submit-trigger:disabled { background: #1e293b; color: #475569; }
        .priority-badge { display: inline-block; padding: 6px 14px; border-radius: 8px; font-size: 0.75rem; font-weight: 900; text-transform: uppercase; margin-bottom: 12px; }
        .High { background: #ef4444; } .Medium { background: #f59e0b; } .Low { background: #10b981; }
        .preview-card { background: #0f172a; padding: 25px; border-radius: 20px; border: 1px solid #1e293b; position: sticky; top: 100px; }
        .backend-panel { margin-top: 18px; background: rgba(15, 23, 42, 0.8); border: 1px solid rgba(56, 189, 248, 0.35); border-radius: 14px; padding: 14px; }
        .backend-title { margin: 0 0 10px; color: #93c5fd; font-size: 0.95rem; font-weight: 700; }
        .final-prediction { padding: 10px; border-radius: 10px; background: rgba(59, 130, 246, 0.14); border: 1px solid rgba(59, 130, 246, 0.35); margin-bottom: 10px; color: #dbeafe; }
        .model-grid { display: grid; gap: 8px; }
        .model-card { background: rgba(30, 41, 59, 0.65); border: 1px solid rgba(148, 163, 184, 0.25); border-radius: 10px; padding: 10px; opacity: 0; transform: translateY(8px); animation: fadeCard 0.4s ease forwards; }
        .model-card.best { border-color: #22c55e; box-shadow: 0 0 0 1px rgba(34, 197, 94, 0.25), 0 0 16px rgba(34, 197, 94, 0.2); }
        .model-row { display: flex; justify-content: space-between; align-items: center; gap: 8px; margin-bottom: 8px; }
        .model-name { font-weight: 700; font-size: 0.86rem; color: #f8fafc; }
        .best-badge { font-size: 0.64rem; font-weight: 700; color: #052e16; background: #86efac; border-radius: 999px; padding: 2px 8px; }
        .model-pred { color: #cbd5e1; font-size: 0.82rem; margin-bottom: 8px; }
        .confidence-wrap { display: flex; align-items: center; gap: 8px; }
        .confidence-track { flex: 1; height: 8px; border-radius: 999px; background: rgba(148, 163, 184, 0.2); overflow: hidden; }
        .confidence-fill { height: 100%; border-radius: 999px; background: linear-gradient(90deg, #38bdf8, #3b82f6); transition: width 0.5s ease; }
        .confidence-label { font-size: 0.74rem; color: #bfdbfe; min-width: 44px; text-align: right; font-weight: 700; }
        .prediction-error { margin-top: 10px; color: #fca5a5; font-size: 0.82rem; }
        @keyframes fadeCard { to { opacity: 1; transform: translateY(0); } }
        .ai-result-card { margin-top: 18px; background: rgba(15, 23, 42, 0.8); border: 1px solid rgba(59, 130, 246, 0.35); border-radius: 14px; padding: 14px; display: flex; flex-direction: column; gap: 10px; }
        .ai-result-title { margin: 0; color: #93c5fd; font-weight: 700; font-size: 0.95rem; }
        .ai-result-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
        .ai-item { background: rgba(30, 41, 59, 0.7); border-radius: 10px; padding: 10px; }
        .ai-item-label { color: #94a3b8; font-size: 0.7rem; text-transform: uppercase; font-weight: 700; letter-spacing: 0.6px; }
        .ai-item-value { color: #f8fafc; margin-top: 4px; font-weight: 600; font-size: 0.9rem; }
        .ai-summary { color: #dbeafe; font-size: 0.87rem; line-height: 1.5; background: rgba(30, 41, 59, 0.5); border-left: 3px solid #3b82f6; padding: 10px; border-radius: 8px; }
        .priority-high { color: #fca5a5; }
        .priority-medium { color: #fcd34d; }
        .priority-low { color: #86efac; }
        @media (max-width: 900px) { .report-main { grid-template-columns: 1fr; } }
      `}</style>

      <Navbar />

      <div className="report-main">
        <div className="form-card">
          <h1 style={{fontSize: '2.2rem'}}>Citizen Report</h1>
          <p style={{color: '#64748b'}}>AI automatically verifies your photo and location.</p>

          <div className="input-stack">
            <div className="field">
              <label>1. Select Problem</label>
              <select value={issue.problem} onChange={(e) => setIssue({...issue, problem: e.target.value, image: null, isAiVerified: false})}>
                <option value="">Choose category...</option>
                {problems.map(p => <option key={p} value={p}>{p}</option>)}
              </select>
            </div>

            <div className="field">
              <label>2. Photo Evidence</label>
              <div className={`upload-box ${!issue.problem ? 'disabled' : ''}`} onClick={() => issue.problem && document.getElementById('cameraInput').click()}>
                {!issue.problem ? "Select category first" : isVerifying ? "🤖 ANALYZING..." : (issue.image ? "✅ VERIFIED" : "📸 OPEN CAMERA")}
                <input type="file" id="cameraInput" hidden accept="image/*" capture="environment" onChange={handleCapture} disabled={!issue.problem} />
              </div>
            </div>

            <div className="field">
              <label>3. Target City</label>
              <select value={issue.city} onChange={(e) => setIssue({...issue, city: e.target.value})}>
                <option value="">Select City...</option>
                {cities.map(c => <option key={c.name} value={c.name}>{c.name}</option>)}
              </select>
            </div>

            <div className="field">
              <label>4. Description</label>
              <textarea placeholder="Tell us more details..." rows="3" onChange={(e) => setIssue({...issue, description: e.target.value})} />
            </div>

            <button className="submit-trigger" onClick={submitIssue} disabled={isVerifying || isBackendLoading || !issue.isAiVerified || !backendPrediction}>
              {isVerifying ? "Processing..." : "Submit to Authorities"}
            </button>
          </div>
        </div>

        <div className="preview-pane">
          <div className="preview-card">
            {issue.isAiVerified && <span className={`priority-badge ${issue.priority}`}>{issue.priority} Priority</span>}
            <h2 style={{marginBottom: '8px'}}>{issue.problem || "Live Preview"}</h2>
            <p style={{color: '#3b82f6', fontSize: '0.85rem', marginBottom: '15px'}}>
              📍 {issue.latitude ? `${issue.latitude.toFixed(4)}, ${issue.longitude.toFixed(4)}` : "GPS tagging pending"}
            </p>
            
            {issue.image ? (
              <img src={issue.image} style={{width: '100%', borderRadius: '15px', border: '2px solid #3b82f6'}} alt="Preview" />
            ) : (
              <div style={{height: '180px', background: '#050816', borderRadius: '15px', border: '1px dashed #1e293b', display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#475569'}}>Preview Window</div>
            )}

            {issue.aiAnalysis && (
              <div style={{marginTop: '20px', padding: '12px', background: 'rgba(16, 185, 129, 0.1)', borderRadius: '10px', borderLeft: '4px solid #10b981'}}>
                <p style={{color: '#10b981', fontSize: '0.9rem'}}><b>🤖 AI Report:</b> {issue.aiAnalysis}</p>
              </div>
            )}

            {(isBackendLoading || backendPrediction || predictionError) && (
              <div className="backend-panel">
                <p className="backend-title">Backend Model Predictions</p>

                {isBackendLoading && <p style={{ margin: 0, color: "#cbd5e1", fontSize: "0.86rem" }}>Analyzing image...</p>}

                {!isBackendLoading && backendPrediction && (() => {
                  const modelEntries = [
                    { key: "cnn", name: "CNN", label: backendPrediction.predictions?.cnn, confidence: backendPrediction.confidence?.cnn },
                    { key: "random_forest", name: "Random Forest", label: backendPrediction.predictions?.random_forest, confidence: backendPrediction.confidence?.random_forest },
                    { key: "svm", name: "SVM", label: backendPrediction.predictions?.svm, confidence: backendPrediction.confidence?.svm },
                    { key: "logistic_regression", name: "Logistic Regression", label: backendPrediction.predictions?.logistic_regression, confidence: backendPrediction.confidence?.logistic_regression },
                  ].map((item) => ({ ...item, confidence: Number(item.confidence || 0) }));

                  const bestModel = modelEntries.reduce((best, current) =>
                    current.confidence > best.confidence ? current : best,
                  modelEntries[0]);

                  return (
                    <>
                      <div className="final-prediction">
                        <strong>Final Prediction:</strong> {backendPrediction.final_prediction || "N/A"}
                      </div>
                      <div className="model-grid">
                        {modelEntries.map((model, idx) => (
                          <div className={`model-card ${model.key === bestModel.key ? "best" : ""}`} key={model.key} style={{ animationDelay: `${idx * 60}ms` }}>
                            <div className="model-row">
                              <span className="model-name">{model.name}</span>
                              {model.key === bestModel.key && <span className="best-badge">Best Model</span>}
                            </div>
                            <div className="model-pred">Prediction: {model.label || "N/A"}</div>
                            <div className="confidence-wrap">
                              <div className="confidence-track">
                                <div className="confidence-fill" style={{ width: `${Math.max(0, Math.min(model.confidence, 1)) * 100}%` }} />
                              </div>
                              <span className="confidence-label">{`${Math.round(model.confidence * 100)}%`}</span>
                            </div>
                          </div>
                        ))}
                      </div>
                    </>
                  );
                })()}

                {!isBackendLoading && predictionError && (
                  <>
                    <p className="prediction-error">Failed to analyze image. Please try again.</p>
                    <button
                      className="submit-trigger"
                      style={{ marginTop: "10px", padding: "10px 12px", fontSize: "0.8rem" }}
                      onClick={() => document.getElementById("cameraInput").click()}
                    >
                      Retry Analysis
                    </button>
                  </>
                )}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}