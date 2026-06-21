# MedBotPro — Prototype Demonstration Preparation Guide
**Student:** E2245467 | **Date:** May 2026 | **Duration:** 20 minutes total

---

## 🗂️ PART 1 — PROJECT OVERVIEW (What You Built)

### System Name: **MedBotPro — AI-Powered Healthcare Assistant**

MedBotPro is a web-based medical assistance platform that uses Artificial Intelligence to help patients monitor their health, analyze medical reports, consult a symptom chatbot, and manage their prescriptions — all from a single interface.

**Technology Stack:**
| Layer | Technology |
|---|---|
| Frontend | React (TypeScript), Vite, TailwindCSS |
| Backend | Python Flask (REST API) |
| Database | Local MongoDB (primary), SQLite (fallback) |
| AI Engine | Google Gemini API + OpenAI (ChatAnywhere proxy) |
| OCR Engine | PaddleOCR + PyMuPDF + OpenCV |
| Auth | Email/Password + OTP email verification |

---

## ✅ PART 2 — WORKING FEATURES (Safe to Demonstrate)

### Feature 1 ✅ — User Registration & Login (FULLY WORKING)
**What it does:** Users can create a new account with name, email, password. Password is hashed with bcrypt before storage. On login, the system validates credentials and returns a user session.

**What to show:**
- Go to `localhost:5173` → shows Login page
- Click "Sign Up" → fill in name, email, password → register
- Login with those credentials → see the Dashboard

**Technical talking points:**
- Passwords stored as bcrypt hashes (not plain text)
- Input sanitization and rate limiting implemented
- Supports both MongoDB storage and in-memory fallback

---

### Feature 2 ✅ — Dashboard with Health Score (FULLY WORKING)
**What it does:** After login, the user sees a personalized dashboard showing:
- AI-calculated Health Score (0–100) based on vitals
- Real-time health status label (Excellent / Good / Borderline / Poor)
- Health factors and improvement tips
- Recent chat activity timeline
- Quick links to all features

**What to show:**
1. Login → Dashboard loads automatically
2. Click "Update Vitals" → enter Heart Rate (e.g. 75), BP (e.g. 120/80), Temperature (e.g. 98.6°F)
3. Save → Health Score updates instantly on screen
4. Show the color-coded score and the tips/factors list

**Technical talking points:**
- Health Score algorithm considers heart rate, blood pressure, temperature, age
- Scoring deducts points for abnormal ranges following clinical guidelines
- Data persists to MongoDB `vitals` collection
- Dashboard pulls recent chat history from `chats` collection in real-time

---

### Feature 3 ✅ — Symptom Chat / AI Chatbot (FULLY WORKING)
**What it does:** A full conversational AI chatbot for medical queries. Users can describe symptoms, ask about medicines, or ask general health questions. The chatbot:
- Understands misspelled words (e.g. "stomck pain" → understands "stomach pain")
- Uses Google Gemini AI as primary, OpenAI as fallback
- Groups conversations into sessions (like ChatGPT)
- Saves full chat history to MongoDB
- Shows past conversations in a sidebar

**What to show:**
1. Click "Symptom Chat" in the sidebar
2. Type: *"I have a headache and fever for 2 days"* → send
3. Show the AI giving a detailed medical response
4. Type: *"what medicines can i take?"* → follow-up question (same session)
5. Click "New Conversation" → start fresh
6. Show past sessions in the left sidebar → click one to reload

**Technical talking points:**
- 3-tier AI pipeline: Gemini 2.5-flash → Gemini 2.0-flash → OpenAI GPT-4o → keyword fallback
- Medical spell-correction engine with 200+ typo mappings + fuzzy matching
- Session grouping: multiple messages stored under one `session_id` in MongoDB
- `chats` collection stores: `user_message`, `ai_response`, `session_id`, `userEmail`, `timestamp`

---

### Feature 4 ✅ — Lab Report Analyzer (WORKING WITH LOCAL OCR)
**What it does:** Users upload a medical lab report (PDF or image). The system:
1. Extracts text using PaddleOCR (fully local, no internet required for OCR)
2. Analyzes results with AI (Gemini/OpenAI)
3. Shows structured insights: test name, value, reference range, status (Normal/High/Low/Critical)
4. Gives recommendations
5. Allows follow-up in Chat

**What to show:**
1. Click "Lab Analyzer"
2. Upload a PDF or image of a lab report
3. Click "Analyze Report"
4. Show the results panel: summary, key insights with color-coded status badges
5. Show "Ask follow-up questions in Chat" button → navigates to Chat with context
6. Show past reports in left sidebar

> **DEMO TIP:** Have a sample lab report PDF ready before the demo. Use the synthetic test or a printed CBC report saved as PDF.

**Technical talking points:**
- OCR Pipeline: PyMuPDF (digital PDF) → PaddleOCR + OpenCV (scanned PDF/images) → Gemini Vision (if OCR sparse)
- All test values extracted with reference ranges and status classification
- Results saved to MongoDB `lab_reports` collection with `userEmail`, `filename`, `health_score`, `analyzed_at`

---

### Feature 5 ✅ — User Profile Management (FULLY WORKING)
**What it does:** Users can view and update their personal health profile:
- Name, email, date of birth, blood group
- Medical history, allergies list
- Emergency contact information
- Profile completeness percentage indicator

**What to show:**
1. Click "Profile" in the sidebar
2. Show the profile form with existing data
3. Update a field (e.g., blood group → B+)
4. Save → shows success confirmation
5. Navigate away and come back → data persists

**Technical talking points:**
- Profile stored in MongoDB `users` collection
- Allergies stored as an array field in the user document
- Profile completeness calculated dynamically on the frontend

---

### Feature 6 ✅ — Prescription Digitizer (WORKING)
**What it does:** Users upload a handwritten or printed prescription image/PDF. The system:
- Extracts medication names, dosages, and instructions
- Structures them into a clean digital format
- Saves to prescription history

**What to show:**
1. Click "Prescription" in the sidebar
2. Upload a prescription image
3. Show the digitized result with medication list

---

## ⚠️ PART 3 — FEATURES WITH LIMITATIONS (Mention carefully)

| Feature | Status | What to Say |
|---|---|---|
| Lab Analyzer (image scan) | Works via PaddleOCR (local). First run downloads model. | "OCR uses PaddleOCR locally — no cloud dependency for extraction" |
| Email OTP verification | Works if SendGrid API key is configured | "Email notifications are implemented — active with SendGrid integration" |
| Admin Panel | Built and functional | Can show if asked |

---

## 🗄️ PART 4 — DATABASE EXPLANATION (If Evaluators Ask)

### Database: **Local MongoDB** (`medbotpro` database)

**Collections (Tables):**

| Collection | What it stores |
|---|---|
| `users` | Registered user accounts, hashed passwords, profile data, allergies, blood group |
| `chats` | All chatbot conversations — each row = one user message + AI response, linked by `session_id` |
| `lab_reports` | Uploaded lab report files, extracted text, AI analysis JSON, health score |
| `prescriptions` | Digitized prescription data, medications, dosages |
| `vitals` | Heart rate, blood pressure, temperature per user |

**How to explain the ERD:**
> *"The central entity is the User. Each user has a unique email (primary key). Lab reports, prescriptions, vitals, and chat sessions are all linked to the user via the `userEmail` field. One user can have many chat sessions, each session can have many messages. One user can have many lab reports and prescriptions."*

**ER Relationships:**
- `User` 1 → Many `Chat` (linked by `userEmail` + `session_id`)
- `User` 1 → Many `LabReport` (linked by `userEmail`)
- `User` 1 → Many `Prescription` (linked by `userEmail`)
- `User` 1 → 1 `Vitals` (current vitals)

---

## 🔌 PART 5 — BACKEND EXPLANATION (If Evaluators Ask)

### How the backend works:

**Flask REST API** running on `http://localhost:5000`

| API Endpoint | Method | What it does |
|---|---|---|
| `/api/auth/register` | POST | Create new user account |
| `/api/auth/login` | POST | Authenticate user, return session |
| `/api/chat/` | POST | Send message to AI chatbot |
| `/api/chat/sessions` | GET | Get user's chat session list |
| `/api/chat/history` | GET | Get messages for a session |
| `/api/lab/analyze` | POST | Upload and analyze lab report |
| `/api/lab/history` | GET | Get user's past reports |
| `/api/health/vitals` | POST | Save user vitals |
| `/api/dashboard/` | GET | Get dashboard data |
| `/api/profile/` | GET/PUT | Get/update user profile |
| `/api/prescription/digitize` | POST | Upload and digitize prescription |

**How frontend connects to backend:**
> *"The React frontend sends HTTP requests to the Flask backend using Axios. The backend processes the request, interacts with MongoDB, and returns a JSON response. CORS is configured to allow requests from localhost:5173 (the Vite dev server port)."*

---

## 📋 PART 6 — 12-MINUTE DEMO SCRIPT

### ⏱️ Minute 0:00 – 2:00 — Quick Intro (2 min)
Say: *"MedBotPro is an AI-powered healthcare assistant that allows patients to monitor their health, chat with an AI symptom advisor, analyze medical lab reports, and digitize prescriptions — all in one secure platform. It is built with React on the frontend, Python Flask on the backend, MongoDB as the database, and Google Gemini AI for intelligent responses."*

---

### ⏱️ Minute 2:00 – 3:30 — Login & Registration (1.5 min)
1. Open browser → `localhost:5173`
2. Show Login page — point out the clean UI
3. Log in with your existing account (have credentials ready)
4. Say: *"User authentication uses bcrypt password hashing and input validation for security."*

---

### ⏱️ Minute 3:30 – 5:30 — Dashboard + Vitals (2 min)
1. Dashboard loads — say: *"This is the personalized health dashboard."*
2. Point to Health Score → say: *"This score is calculated from the user's vitals using a clinical algorithm."*
3. Click "Update Vitals" → enter: HR=75, BP=120/80, Temp=98.6
4. Save → Health Score updates
5. Point to Recent Activity section

---

### ⏱️ Minute 5:30 – 8:30 — Symptom Chat (3 min)
1. Click "Symptom Chat"
2. Type: *"I have a headache and mild fever for the past 2 days"* → send
3. While waiting, say: *"The system sends this to Google Gemini AI with a medical system prompt. If Gemini is unavailable, it automatically falls back to OpenAI."*
4. Show the response — point out the detailed medical advice
5. Type a follow-up: *"What paracetamol dose is safe?"* → show it continues the same session
6. Show the left sidebar with past conversations
7. Say: *"Sessions are saved to MongoDB. Users can return to any past conversation."*

---

### ⏱️ Minute 8:30 – 11:00 — Lab Report Analyzer (2.5 min)
1. Click "Lab Analyzer"
2. Drag & drop or click to upload a lab report PDF
3. Click "Analyze Report"
4. While processing, say: *"The system extracts text using PaddleOCR — a fully local OCR engine. No internet is required for the extraction step."*
5. Show results: summary, key insights with colored badges (Normal/High/Low)
6. Point to reference ranges and recommendations
7. Click "Ask follow-up questions in Chat" → show it navigates to chat with context

---

### ⏱️ Minute 11:00 – 12:00 — Profile & Wrap-up (1 min)
1. Click "Profile" → show profile management
2. Say: *"Users can manage their medical profile, blood group, allergies, and emergency contacts. This data is stored securely in MongoDB."*
3. Wrap up: *"That covers the main working features of the prototype. The system is functional end-to-end from authentication through AI-powered medical analysis."*

---

## ❓ PART 7 — VIVA Q&A PREPARATION

### Q1: "What is the main purpose of MedBotPro?"
**Answer:** *"MedBotPro is an AI-powered web-based healthcare assistant that helps patients monitor their health status, consult a symptom-based AI chatbot, analyze lab reports using OCR and AI, and digitize prescriptions. It aims to make basic healthcare information accessible and understandable to regular users."*

---

### Q2: "What database are you using and why?"
**Answer:** *"We use local MongoDB as the primary database. MongoDB was chosen because our data is document-oriented — for example, a chat session contains an array of messages, and a lab report contains nested JSON analysis results. MongoDB handles this naturally without complex joins. We also implemented SQLite as an automatic fallback if MongoDB is unavailable."*

---

### Q3: "How is user data secured?"
**Answer:** *"Passwords are hashed using bcrypt with a salt factor, so plain-text passwords are never stored. Input sanitization is applied to all form fields to prevent injection attacks. Rate limiting is implemented on API endpoints to prevent brute-force attacks. CORS is configured to only allow requests from the frontend origin."*

---

### Q4: "How does the AI chatbot work?"
**Answer:** *"The chatbot uses a 3-tier AI pipeline. First, it tries Google Gemini 2.5-flash. If that fails due to rate limits, it falls back to Gemini 2.0-flash, then to OpenAI GPT-4o through a proxy, and finally to a local keyword-based medical fallback. We also implemented a spell-correction engine with over 200 medical typo mappings so the system understands misspelled symptoms like 'stomck pain' as 'stomach pain'."*

---

### Q5: "How are chat sessions stored?"
**Answer:** *"Each message exchange is stored as a document in MongoDB's `chats` collection. Every document contains the `user_message`, `ai_response`, `session_id`, `userEmail`, and `timestamp`. Messages in the same conversation share the same `session_id`. The frontend generates this session ID and persists it in localStorage so conversations survive page refreshes, just like ChatGPT."*

---

### Q6: "How does the Lab Report Analyzer work?"
**Answer:** *"The Lab Analyzer uses a multi-layer pipeline. For digital PDFs, PyMuPDF extracts the text directly. For scanned PDFs or images, the system rasterizes each page, preprocesses it with OpenCV (grayscale, denoising, sharpening), then runs PaddleOCR to extract text. The extracted text is then sent to Gemini AI with a clinical analyst prompt, which returns a structured JSON with test names, values, reference ranges, and status classifications."*

---

### Q7: "What features are still pending?"
**Answer:** *"The core features are working. A few enhancements are still in progress: full Google/social login integration, SMS-based two-factor authentication, and the appointment booking module which was planned for the final phase. The currently demonstrated features — authentication, dashboard, symptom chat, lab analysis, and prescription digitization — are all fully implemented."*

---

### Q8: "Is this project AI-generated or original?"
**Answer:** *"The project concept, system design, and architecture decisions are my own. I used AI tools as development assistants — similar to how developers use Stack Overflow or documentation — to help write and debug code. I understand all components of the system: the API endpoints, the database schema, the AI service architecture, and the frontend components."*

---

### Q9: "How does the frontend connect to the backend?"
**Answer:** *"The React frontend uses Axios to make HTTP requests to the Flask backend. The backend runs on port 5000 and the frontend on port 5173. CORS is configured on Flask to allow requests from the frontend origin. All API responses are in JSON format. For example, when the user sends a chat message, the frontend POSTs to `/api/chat/` with the message and session_id, and the backend returns the AI response as JSON."*

---

### Q10: "Can you explain the ERD or database structure?"
**Answer:** *"The central entity is User. A user is identified by their email address. Related to User: one user has one Vitals record (current measurements), one user has many Chat records linked by session_id, one user has many Lab Report records, and one user has many Prescriptions. All collections use `userEmail` as the foreign key to link to the User. MongoDB doesn't enforce foreign key constraints, but our application layer ensures all queries filter by the authenticated user's email."*

---

### Q11: "How do you calculate the Health Score?"
**Answer:** *"The Health Score starts at 100 and deducts points for abnormal readings. For heart rate: 60–100 bpm is normal (no deduction), slightly elevated costs 10 points, severely abnormal costs 25 points. For blood pressure: Stage 1 hypertension deducts 15 points, Stage 2 deducts 25 points. Temperature outside 97–99°F is also penalized. The final score maps to labels: 90+ is Excellent, 75+ Good, 60+ Borderline, below 60 is Poor."*

---

### Q12: "What happens if the internet is down?"
**Answer:** *"The system is designed with fallbacks. For the database, MongoDB is local so it works offline. For the AI chatbot, we have a local keyword-based fallback that provides medical responses for common symptoms without any internet. For OCR, PaddleOCR runs completely locally. The only feature that requires internet is the Gemini/OpenAI AI calls for chat analysis."*

---

## 📌 PART 8 — PRE-DEMO CHECKLIST

**The night before:**
- [ ] Test login with your demo account credentials
- [ ] Enter vitals in the Dashboard (HR=72, BP=118/76, Temp=98.4)
- [ ] Have 1–2 test messages already in Symptom Chat (shows history working)
- [ ] Have a sample lab report PDF ready on your Desktop
- [ ] Test the lab upload at least once to ensure PaddleOCR model is downloaded
- [ ] Close all unnecessary browser tabs
- [ ] Charge your laptop / ensure stable power
- [ ] Test your internet and microphone

**During the demo:**
- [ ] Keep both terminals open (Flask server + Vite dev server)
- [ ] Have the browser at `localhost:5173` pre-loaded
- [ ] Be logged in already when the demo starts
- [ ] Speak clearly and explain WHAT you are doing before you DO it
- [ ] Do not rush — 12 minutes is enough for 5 features if you practice once

---

## 🚀 PART 9 — HOW TO START THE PROJECT

Open **two separate terminals:**

**Terminal 1 (Backend):**
```
cd "G:\Final Year Project - 2\server"
.\venv\Scripts\python.exe app.py
```
Wait for: `Running on http://127.0.0.1:5000`

**Terminal 2 (Frontend):**
```
cd "G:\Final Year Project - 2\client"
npm run dev
```
Wait for: `Local: http://localhost:5173/`

Then open `http://localhost:5173` in Chrome/Edge.

---

## 📊 PART 10 — WHAT IS WORKING vs PENDING

### ✅ WORKING (Show these)
1. User Registration & Login (with bcrypt security)
2. Dashboard with Health Score (vitals-based calculation)
3. Symptom Chat with AI (session history, sidebar, spell-correction)
4. Lab Report Analyzer (PaddleOCR + AI analysis)
5. User Profile Management
6. Prescription Digitizer

### 🔲 PENDING / PARTIAL (Mention but don't demo)
1. Social login (Google OAuth) — UI built, not fully connected
2. SMS 2FA — planned, not implemented yet
3. Appointment Booking — planned for final phase
4. Full Admin Panel — backend built, UI exists

---

*Good luck with your prototype demonstration! You've built a complete, functional medical AI system. Be confident — you understand what each part does.*
