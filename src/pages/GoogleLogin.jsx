import React, { useEffect, useState } from "react";
import { signInWithPopup, signInWithRedirect, getRedirectResult } from "firebase/auth";
import { auth, provider, db } from "../firebase";
import { doc, getDoc } from "firebase/firestore";
import Navbar from "../components/Navbar";
import googleLogo from "../assets/googlelogo.jpg";

export default function GoogleLogin() {
  const [isLoading, setIsLoading] = useState(false);
  const [loginError, setLoginError] = useState("");
  const [useDevMode, setUseDevMode] = useState(false);

  const buildCitizen = (user) => ({
    name: user.displayName,
    email: user.email,
    photo: user.photoURL,
    phone: user.phoneNumber || "",
    city: "",
    address: "",
    uid: user.uid,
  });

  const saveCitizenSession = async (user) => {
    try {
      const profileRef = doc(db, "citizens", user.uid);
      const profileSnap = await getDoc(profileRef);

      if (profileSnap.exists()) {
        const firebaseProfile = profileSnap.data();
        console.log("Found existing profile in Firebase:", firebaseProfile);

        const completeCitizen = {
          ...buildCitizen(user),
          ...firebaseProfile,
          isProfileComplete: true,
        };

        localStorage.setItem("citizen", JSON.stringify(completeCitizen));
        window.location.href = "/citizen";
        return;
      }
    } catch (error) {
      console.error("Error checking existing profile:", error);
      // Continue with normal flow if Firebase check fails
    }

    const citizen = buildCitizen(user);
    localStorage.setItem("citizen", JSON.stringify(citizen));
    window.location.href = "/profile-setup";
  };

  const loginDevMode = () => {
    const mockUser = {
      uid: "dev-user-" + Date.now(),
      displayName: "Development User",
      email: "dev@example.com",
      photoURL: "",
      phoneNumber: "",
    };

    saveCitizenSession(mockUser);
  };

  const getFirebaseErrorMessage = (error) => {
    const code = error?.code || "";

    if (code === "auth/popup-blocked") {
      return "Popup was blocked by the browser. We are switching to redirect login.";
    }

    if (code === "auth/popup-closed-by-user") {
      return "Google sign-in popup was closed before login completed.";
    }

    if (code === "auth/cancelled-popup-request") {
      return "Another login popup is already open. Please finish that one first.";
    }

    if (code === "auth/unauthorized-domain") {
      return `This domain is not authorized in Firebase. Add ${window.location.hostname} under Firebase Authentication > Settings > Authorized domains.`;
    }

    if (code === "auth/operation-not-allowed") {
      return "Google sign-in is not enabled in Firebase Authentication for this project.";
    }

    if (code === "auth/network-request-failed") {
      return "Network error while contacting Firebase. Please check your internet connection.";
    }

    return error?.message || "Citizen login failed. Please try again.";
  };

  useEffect(() => {
    const savedCitizen = localStorage.getItem("citizen");
    if (savedCitizen) {
      window.location.href = "/citizen";
      return;
    }

    getRedirectResult(auth)
      .then(async (result) => {
        if (result?.user) {
          await saveCitizenSession(result.user);
        }
      })
      .catch((error) => {
        console.error("Redirect Login Error:", error);
        setLoginError(getFirebaseErrorMessage(error));
        setIsLoading(false);
      });
  }, []);

  const loginGoogle = async () => {
    setIsLoading(true);
    setLoginError("");

    try {
      const result = await signInWithPopup(auth, provider);
      await saveCitizenSession(result.user);
    } catch (error) {
      console.error("Login Error:", error);

      if (error?.code === "auth/popup-blocked" || error?.code === "auth/cancelled-popup-request") {
        setLoginError("Popup sign-in was interrupted. Redirecting to Google sign-in...");
        await signInWithRedirect(auth, provider);
        return;
      }

      setLoginError(getFirebaseErrorMessage(error));
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="login-container">
      <style>{`
        .login-container {
          margin: 0;
          padding: 0;
          min-height: 100vh;
          background-color: #050816;
          font-family: 'Inter', -apple-system, sans-serif;
          color: white;
          display: flex;
          flex-direction: column;
        }

        .login-content {
          flex: 1;
          display: flex;
          align-items: center;
          justify-content: center;
          position: relative;
          overflow: hidden;
        }

        .bg-glow {
          position: absolute;
          width: 400px;
          height: 400px;
          background: rgba(37, 99, 235, 0.15);
          filter: blur(100px);
          border-radius: 50%;
          z-index: 0;
        }

        .login-card {
          position: relative;
          z-index: 1;
          background: rgba(255, 255, 255, 0.03);
          backdrop-filter: blur(12px);
          -webkit-backdrop-filter: blur(12px);
          border: 1px solid rgba(255, 255, 255, 0.1);
          padding: 40px;
          border-radius: 24px;
          width: 100%;
          max-width: 400px;
          text-align: center;
          box-shadow: 0 20px 40px rgba(0, 0, 0, 0.4);
        }

        .login-card h2 {
          font-size: 2rem;
          margin-bottom: 8px;
          font-weight: 700;
          letter-spacing: -0.5px;
        }

        .login-card p {
          color: #94a3b8;
          margin-bottom: 32px;
          font-size: 0.95rem;
        }

        .google-btn {
          display: flex;
          align-items: center;
          justify-content: center;
          gap: 12px;
          width: 100%;
          background: white;
          color: #1e293b;
          border: none;
          padding: 14px;
          border-radius: 12px;
          font-size: 1rem;
          font-weight: 600;
          cursor: pointer;
          transition: all 0.3s ease;
        }

        .google-btn:hover {
          background: #f8fafc;
          transform: translateY(-2px);
          box-shadow: 0 4px 12px rgba(255, 255, 255, 0.1);
        }

        .google-btn:disabled {
          opacity: 0.7;
          cursor: not-allowed;
          transform: none;
        }

        .google-btn img {
          width: 20px;
          height: 20px;
        }

        .footer-text {
          margin-top: 24px;
          font-size: 0.8rem;
          color: #64748b;
        }
      `}</style>

      <Navbar />

      <div className="login-content">
        <div className="bg-glow"></div>

        <div className="login-card">
          <h2>Citizen Login</h2>
          <p>Sign in to report and track urban issues in your city.</p>

          {loginError && (
            <p style={{ color: "#fca5a5", marginBottom: "16px" }}>
              {loginError}
            </p>
          )}

          <button className="google-btn" onClick={loginGoogle} disabled={isLoading}>
            <img
              src={googleLogo}
              alt="Google logo"
              style={{ width: "20px", height: "20px", marginRight: "10px" }}
            />
            {isLoading ? "Signing in..." : "Continue with Google"}
          </button>

          <div style={{ margin: "16px 0", textAlign: "center" }}>
            <button
              onClick={() => setUseDevMode(!useDevMode)}
              style={{
                background: "transparent",
                border: "1px solid #666",
                color: "#ccc",
                padding: "8px 16px",
                borderRadius: "4px",
                cursor: "pointer",
                fontSize: "12px"
              }}
            >
              {useDevMode ? "Hide" : "Show"} Development Options
            </button>
          </div>

          {useDevMode && (
            <div style={{ marginBottom: "16px" }}>
              <button
                className="google-btn"
                onClick={loginDevMode}
                style={{ background: "#2d5a2d", border: "1px solid #4ade80" }}
              >
                🚀 Development Login (No Firebase Required)
              </button>
              <p style={{ fontSize: "12px", color: "#888", marginTop: "8px" }}>
                Use this for testing when Firebase is not configured
              </p>
            </div>
          )}

          <div className="footer-text">
            Secure login powered by Firebase AI
          </div>
        </div>
      </div>
    </div>
  );
}
