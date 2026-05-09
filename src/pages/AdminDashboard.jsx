import React, { useState, useEffect } from "react";
import Navbar from "../components/Navbar";
import { cities } from "../data/cities";
// --- FIREBASE IMPORTS ---
import { db, auth } from "../firebase";
import { collection, onSnapshot, doc, updateDoc, deleteDoc, query, orderBy } from "firebase/firestore";
import { signInAnonymously, onAuthStateChanged } from "firebase/auth";
// --- API IMPORTS ---
import { verifyAdminToken } from "../services/api";

export default function AdminDashboard() {
  const [issues, setIssues] = useState([]);
  const [selectedCity, setSelectedCity] = useState("All");
  const [selectedStatus, setSelectedStatus] = useState("All"); // New Status Filter
  const [selectedCategory, setSelectedCategory] = useState("All"); // New Category Filter
  const [viewingIssue, setViewingIssue] = useState(null);

  useEffect(() => {
    const verifyAndLoadData = async () => {
      const admin = JSON.parse(localStorage.getItem("adminUser") || "null");
      if (!admin?.token) {
        window.location.href = "/admin-login";
        return;
      }

      // Verify admin token with backend
      try {
        const tokenVerification = await verifyAdminToken(admin.token);
        if (!tokenVerification.valid) {
          alert("Admin session expired. Please login again.");
          localStorage.removeItem("adminUser");
          window.location.href = "/admin-login";
          return;
        }
      } catch (error) {
        console.error("Token verification failed:", error);
        alert("Admin session expired. Please login again.");
        localStorage.removeItem("adminUser");
        window.location.href = "/admin-login";
        return;
      }

      // Skip Firebase authentication when using emulator
      const isUsingEmulator = window.location.hostname === 'localhost';
      if (!isUsingEmulator) {
        try {
          console.log("Attempting Firebase anonymous authentication...");
          await signInAnonymously(auth);
          console.log("✅ Firebase authentication successful");
        } catch (error) {
          console.log("⚠️ Firebase authentication failed:", error.message);
          // Continue anyway since emulator allows operations without auth
        }
      } else {
        console.log("Using Firestore emulator - skipping authentication");
      }

      console.log("Setting up Firestore listeners...");

      // --- REAL-TIME CLOUD SYNC ---
      const q = query(collection(db, "reports"), orderBy("createdAt", "desc"));
      
      console.log("Setting up Firestore snapshot listener...");
      const unsubscribe = onSnapshot(q, (snapshot) => {
        console.log(`Received ${snapshot.docs.length} reports from Firestore`);
        const data = snapshot.docs.map(doc => ({
          id: doc.id,
          ...doc.data()
        }));
        setIssues(data);
      }, (error) => {
        console.error("Firestore listener error:", error);
      });

      return () => {
        console.log("Cleaning up Firestore listener");
        unsubscribe();
      };
    };

    verifyAndLoadData();
  }, []);

  const normalizeCategory = (issue) => {
    const rawCategory = String(issue?.aiCategory || issue?.problem || issue?.category || "").toLowerCase();
    if (rawCategory.includes("road") || rawCategory.includes("pothole") || rawCategory.includes("crack")) return "Road Issues";
    if (rawCategory.includes("garbage") || rawCategory.includes("waste") || rawCategory.includes("trash")) return "Garbage Issues";
    if (rawCategory.includes("water") || rawCategory.includes("flood") || rawCategory.includes("leak") || rawCategory.includes("drain")) return "Water Issues";
    if (rawCategory.includes("electric") || rawCategory.includes("light")) return "Electricity Issues";
    return "Other";
  };

  const analytics = issues.reduce(
    (acc, issue) => {
      acc.total += 1;
      const normalizedCategory = normalizeCategory(issue);
      if (normalizedCategory in acc.categories) {
        acc.categories[normalizedCategory] += 1;
      }
      return acc;
    },
    {
      total: 0,
      categories: {
        "Road Issues": 0,
        "Garbage Issues": 0,
        "Water Issues": 0,
        "Electricity Issues": 0,
      },
    }
  );

  const safeAnalytics =
    analytics.total > 0
      ? analytics
      : {
          total: 0,
          categories: {
            "Road Issues": 0,
            "Garbage Issues": 0,
            "Water Issues": 0,
            "Electricity Issues": 0,
          },
        };

  // MASTER FILTERING (Handles City, Category, and Status)
  const filteredIssues = issues.filter((i) => {
    const cityMatch = selectedCity === "All" || i.city === selectedCity;
    const statusMatch = selectedStatus === "All" || i.status === selectedStatus;
    const categoryMatch = selectedCategory === "All" || (i.problem === selectedCategory || i.category === selectedCategory);
    return cityMatch && statusMatch && categoryMatch;
  });

  // Statistics Calculation
  const stats = {
    total: filteredIssues.length,
    pending: filteredIssues.filter(i => i.status === "Pending").length,
    resolved: filteredIssues.filter(i => i.status === "Resolved").length,
    critical: filteredIssues.filter(i => i.priority === "Emergency").length
  };

  const updateStatus = async (docId, newStatus) => {
    // Verify admin token before operation
    const admin = JSON.parse(localStorage.getItem("adminUser") || "null");
    if (!admin?.token) {
      alert("Admin session expired. Please login again.");
      window.location.href = "/admin-login";
      return;
    }

    try {
      console.log("🔄 Updating status for document:", docId, "to:", newStatus);
      const reportRef = doc(db, "reports", docId);
      await updateDoc(reportRef, { status: newStatus });
      console.log("✅ Status updated successfully");
      alert(`✅ Status updated to ${newStatus}`);
      setViewingIssue(null);
    } catch (error) {
      console.error("❌ Error updating document:", error);
      if (error.code === 'permission-denied') {
        alert("❌ Permission denied. Check Firebase configuration.");
      } else if (error.code === 'unavailable') {
        alert("❌ Firestore unavailable. Check emulator connection.");
      } else {
        alert(`❌ Error updating issue: ${error.message || "Unknown error"}`);
      }
    }
  };

  const deleteReport = async (docId) => {
    // Verify admin token before operation
    const admin = JSON.parse(localStorage.getItem("adminUser") || "null");
    if (!admin?.token) {
      alert("Admin session expired. Please login again.");
      window.location.href = "/admin-login";
      return;
    }

    if(window.confirm("Are you sure you want to permanently DELETE this report?")) {
        try {
            console.log("🗑️ Deleting document:", docId);
            await deleteDoc(doc(db, "reports", docId));
            console.log("✅ Report deleted successfully");
            alert("🗑️ Report permanently removed.");
        } catch (error) {
            console.error("❌ Error deleting document:", error);
            if (error.code === 'permission-denied') {
              alert("❌ Permission denied. Check Firebase configuration.");
            } else if (error.code === 'unavailable') {
              alert("❌ Firestore unavailable. Check emulator connection.");
            } else {
              alert(`❌ Error deleting report: ${error.message || "Unknown error"}`);
            }
        }
    }
  };

  return (
    <div className="admin-page-wrapper">
      <style>{`
        .admin-page-wrapper { background: #020617; min-height: 100vh; color: #f8fafc; font-family: 'Inter', sans-serif; }
        .admin-container { max-width: 1400px; margin: 0 auto; padding: 40px 20px; }
        .analytics-section { margin-bottom: 28px; }
        .analytics-heading { margin: 0 0 14px; font-size: 1.2rem; font-weight: 700; color: #dbeafe; }
        .analytics-grid {
          display: grid;
          grid-template-columns: 1.2fr repeat(4, minmax(160px, 1fr));
          gap: 14px;
        }
        .analytics-card {
          background: rgba(255, 255, 255, 0.03);
          border: 1px solid rgba(148, 163, 184, 0.25);
          border-radius: 16px;
          padding: 16px;
          display: flex;
          flex-direction: column;
          justify-content: center;
          min-height: 100px;
        }
        .analytics-card.total {
          border-color: rgba(59, 130, 246, 0.45);
          background: linear-gradient(140deg, rgba(59, 130, 246, 0.2), rgba(15, 23, 42, 0.5));
        }
        .analytics-label { font-size: 0.78rem; color: #93c5fd; text-transform: uppercase; letter-spacing: 0.7px; font-weight: 700; }
        .analytics-value { margin-top: 8px; font-size: 1.9rem; font-weight: 800; color: #f8fafc; }
        .analytics-subvalue { margin-top: 6px; font-size: 1.25rem; font-weight: 700; color: #e2e8f0; }
        
        .admin-header {
          display: flex; justify-content: space-between; align-items: center;
          margin-bottom: 30px; border-bottom: 1px solid rgba(255,255,255,0.05); padding-bottom: 20px;
        }

        .header-title h1 {
          font-size: 2.2rem; background: linear-gradient(to right, #fff, #3b82f6);
          -webkit-background-clip: text; -webkit-text-fill-color: transparent; font-weight: 800;
        }

        .selectors-row { display: flex; gap: 10px; flex-wrap: wrap; }
        .admin-select {
          background: #0f172a; color: white; border: 1px solid #3b82f6;
          padding: 10px 15px; border-radius: 10px; outline: none; cursor: pointer;
        }

        .stats-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 20px; margin-bottom: 40px; }
        .stat-card { background: rgba(255, 255, 255, 0.03); border: 1px solid rgba(255, 255, 255, 0.08); padding: 25px; border-radius: 20px; text-align: center; }
        .stat-card h2 { font-size: 2.5rem; margin-top: 10px; }
        .border-blue { border-left: 5px solid #3b82f6; } .border-orange { border-left: 5px solid #f59e0b; }
        .border-green { border-left: 5px solid #10b981; } .border-red { border-left: 5px solid #ef4444; }

        /* SCROLLABLE TABLE AREA FOR 1000+ REPORTS */
        .table-section {
          background: rgba(255, 255, 255, 0.02); border-radius: 24px; border: 1px solid rgba(255,255,255,0.05);
          overflow: hidden; backdrop-filter: blur(10px);
        }
        .table-scroll { max-height: 600px; overflow-y: auto; }
        .admin-table { width: 100%; border-collapse: collapse; text-align: left; }
        .admin-table th { background: rgba(255,255,255,0.05); padding: 20px; font-size: 0.75rem; color: #64748b; text-transform: uppercase; position: sticky; top: 0; }
        .admin-table td { padding: 20px; border-bottom: 1px solid rgba(255,255,255,0.03); }

        .citizen-tag b { color: white; display: block; }
        .citizen-tag span { font-size: 0.8rem; color: #64748b; }
        .priority-pill { font-size: 0.7rem; font-weight: 800; padding: 4px 10px; border-radius: 6px; }
        .Emergency { background: #ef4444; } .High { background: #f97316; } .Normal { background: #3b82f6; }
        .status-dot { font-size: 0.85rem; font-weight: 600; }
        .Pending { color: #f59e0b; } .Resolved { color: #10b981; } .In-Progress { color: #3b82f6; }

        .action-btn { background: rgba(59, 130, 246, 0.1); border: 1px solid #3b82f6; color: #3b82f6; padding: 8px 16px; border-radius: 8px; cursor: pointer; font-weight: 600; margin-right: 5px; }
        .delete-btn { background: rgba(239, 68, 68, 0.1); border: 1px solid #ef4444; color: #ef4444; padding: 8px; border-radius: 8px; cursor: pointer; }

        /* MODAL STYLES */
        .modal-overlay { position: fixed; inset: 0; background: rgba(0,0,0,0.85); backdrop-filter: blur(8px); display: flex; align-items: center; justify-content: center; z-index: 2000; padding: 20px; }
        .modal-card { background: #0f172a; width: 100%; max-width: 800px; max-height: 90vh; overflow-y: auto; padding: 40px; border-radius: 30px; border: 1px solid rgba(255,255,255,0.1); position: relative; }
        .investigation-img { width: 100%; border-radius: 20px; border: 1px solid #3b82f6; object-fit: cover; height: 250px; }
        .btn-resolve { background: #10b981; color: white; border: none; padding: 12px 25px; border-radius: 10px; cursor: pointer; font-weight: 700; }
        .btn-progress { background: #3b82f6; color: white; border: none; padding: 12px 25px; border-radius: 10px; cursor: pointer; font-weight: 700; margin-left: 10px; }
        .btn-close { position: absolute; top: 25px; right: 25px; background: #1e293b; border: none; color: white; width: 35px; height: 35px; border-radius: 50%; cursor: pointer; }
        @media (max-width: 1100px) {
          .analytics-grid { grid-template-columns: repeat(2, minmax(180px, 1fr)); }
        }
        @media (max-width: 650px) {
          .analytics-grid { grid-template-columns: 1fr; }
        }
      `}</style>

      <Navbar />

      <div className="admin-container">
        <section className="analytics-section">
          <h2 className="analytics-heading">Issue Analytics Overview</h2>
          <div className="analytics-grid">
            <div className="analytics-card total">
              <span className="analytics-label">Total Reports</span>
              <span className="analytics-value">{safeAnalytics.total}</span>
            </div>
            <div className="analytics-card">
              <span className="analytics-label">Road Issues</span>
              <span className="analytics-subvalue">{safeAnalytics.categories["Road Issues"]}</span>
            </div>
            <div className="analytics-card">
              <span className="analytics-label">Garbage Issues</span>
              <span className="analytics-subvalue">{safeAnalytics.categories["Garbage Issues"]}</span>
            </div>
            <div className="analytics-card">
              <span className="analytics-label">Water Issues</span>
              <span className="analytics-subvalue">{safeAnalytics.categories["Water Issues"]}</span>
            </div>
            <div className="analytics-card">
              <span className="analytics-label">Electricity Issues</span>
              <span className="analytics-subvalue">{safeAnalytics.categories["Electricity Issues"]}</span>
            </div>
          </div>
        </section>

        <header className="admin-header">
          <div className="header-title">
            <h1>Command Center</h1>
            <p>Review and verify AI-reported urban issues.</p>
          </div>
          <div className="selectors-row">
            <select className="admin-select" onChange={(e) => setSelectedCity(e.target.value)}>
              <option value="All">All Cities</option>
              {cities.map((c) => <option key={c.name} value={c.name}>{c.name}</option>)}
            </select>
            <select className="admin-select" onChange={(e) => setSelectedCategory(e.target.value)}>
              <option value="All">All Categories</option>
              <option value="Road Damage">Roads</option>
              <option value="Garbage">Garbage</option>
              <option value="Water Supply">Water</option>
            </select>
            <select className="admin-select" onChange={(e) => setSelectedStatus(e.target.value)}>
              <option value="All">All Status</option>
              <option value="Pending">Pending</option>
              <option value="In-Progress">In-Progress</option>
              <option value="Resolved">Resolved</option>
            </select>
          </div>
        </header>

        <div className="stats-grid">
          <div className="stat-card border-blue"><span>Total</span><h2>{stats.total}</h2></div>
          <div className="stat-card border-orange"><span>Pending</span><h2>{stats.pending}</h2></div>
          <div className="stat-card border-red"><span>Emergency</span><h2>{stats.critical}</h2></div>
          <div className="stat-card border-green"><span>Resolved</span><h2>{stats.resolved}</h2></div>
        </div>

        <div className="table-section">
          <div className="table-scroll">
            <table className="admin-table">
              <thead>
                <tr>
                  <th>Citizen</th>
                  <th>Category</th>
                  <th>Area</th>
                  <th>Priority</th>
                  <th>Status</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {filteredIssues.map((i) => (
                  <tr key={i.id}>
                    <td><div className="citizen-tag"><b>{i.citizenName}</b><span>{i.email}</span></div></td>
                    <td style={{color: '#60a5fa', fontWeight: 'bold'}}>{i.problem || i.category}</td>
                    <td>{i.city}</td>
                    <td><span className={`priority-pill ${i.priority}`}>{i.priority}</span></td>
                    <td><span className={`status-dot ${i.status}`}>● {i.status}</span></td>
                    <td>
                      <button className="action-btn" onClick={() => setViewingIssue(i)}>View</button>
                      <button className="delete-btn" onClick={() => deleteReport(i.id)}>🗑️</button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      {viewingIssue && (
        <div className="modal-overlay">
          <div className="modal-card">
            <button className="btn-close" onClick={() => setViewingIssue(null)}>×</button>
            <h2>{viewingIssue.problem || viewingIssue.category}</h2>
            <div style={{display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '20px', marginTop: '20px'}}>
              <div>
                {viewingIssue.image && <img src={viewingIssue.image} className="investigation-img" />}
                <p style={{marginTop: '10px', fontSize: '0.8rem'}}>Location: {viewingIssue.latitude}, {viewingIssue.longitude}</p>
              </div>
              <div>
                <h4>Citizen Statement</h4>
                <p>{viewingIssue.description || "No details."}</p>
                <div style={{marginTop: '30px'}}>
                  <button className="btn-resolve" onClick={() => updateStatus(viewingIssue.id, "Resolved")}>Mark Resolved</button>
                  <button className="btn-progress" onClick={() => updateStatus(viewingIssue.id, "In-Progress")}>Deploy Team</button>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}