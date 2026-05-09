import { initializeApp } from "firebase/app";
import { getAuth, GoogleAuthProvider } from "firebase/auth";
import { getFirestore, connectFirestoreEmulator } from "firebase/firestore";

const firebaseConfig = {
  apiKey: "AIzaSyCn51kkh15xrUhXrpcnUMdwzrZzu6sUWWw",
  authDomain: "urban-smart-city-project.firebaseapp.com",
  projectId: "urban-smart-city-project",
  storageBucket: "urban-smart-city-project.firebasestorage.app",
  messagingSenderId: "612588945384",
  appId: "1:612588945384:web:38a91a6c96486cd5682e5d",
  measurementId: "G-ECC97G6NHJ"
};

const app = initializeApp(firebaseConfig);

export const auth = getAuth(app);
export const provider = new GoogleAuthProvider();
provider.setCustomParameters({
  prompt: "select_account",
});

// Connect to Firestore emulator if in development
const useEmulator = import.meta.env.DEV && import.meta.env.VITE_USE_FIRESTORE_EMULATOR === 'true';

if (useEmulator) {
  try {
    connectFirestoreEmulator(getFirestore(app), "localhost", 8080);
    console.log("✅ Connected to Firestore emulator on localhost:8080");
  } catch (error) {
    console.log("❌ Firestore emulator connection failed:", error.message);
    console.log("Falling back to production Firestore");
  }
} else {
  console.log("Using production Firestore");
}

export const db = getFirestore(app);
