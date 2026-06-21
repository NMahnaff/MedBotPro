/**
 * Firebase Configuration for MedBotPro
 * Using environment variables for security.
 * Values are set in client/.env
 */

import { initializeApp } from "firebase/app";
import {
  getAuth,
  signInWithEmailAndPassword,
  createUserWithEmailAndPassword,
  signOut,
  GoogleAuthProvider,
  signInWithPopup,
  sendPasswordResetEmail,
  updateProfile,
  type UserCredential
} from "firebase/auth";

// Firebase config — use environment variables
const firebaseConfig = {
  apiKey: import.meta.env.VITE_FIREBASE_API_KEY,
  authDomain: import.meta.env.VITE_FIREBASE_AUTH_DOMAIN,
  projectId: import.meta.env.VITE_FIREBASE_PROJECT_ID,
  storageBucket: import.meta.env.VITE_FIREBASE_STORAGE_BUCKET,
  messagingSenderId: import.meta.env.VITE_FIREBASE_MESSAGING_SENDER_ID,
  appId: import.meta.env.VITE_FIREBASE_APP_ID,
};

// Initialize Firebase
const app = initializeApp(firebaseConfig);
export const auth = getAuth(app);
export const googleProvider = new GoogleAuthProvider();

// ── Auth Helpers ──────────────────────────────────────────────────────────────

export const firebaseSignIn = (email: string, password: string): Promise<UserCredential> =>
  signInWithEmailAndPassword(auth, email, password);

export const firebaseSignUp = async (email: string, password: string, name: string): Promise<UserCredential> => {
  const userCred = await createUserWithEmailAndPassword(auth, email, password);
  // Set display name
  await updateProfile(userCred.user, { displayName: name });
  return userCred;
};

export const firebaseGoogleSignIn = (): Promise<UserCredential> =>
  signInWithPopup(auth, googleProvider);

export const firebaseSignOut = (): Promise<void> =>
  signOut(auth);

export const firebaseSendPasswordReset = (email: string): Promise<void> =>
  sendPasswordResetEmail(auth, email);

export default app;
