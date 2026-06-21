# MedBotPro — Prototype Demonstration Preparation Guide
### Full Analysis · Demo Script · Viva Q&A · File Structure Explanation

---

## PART 1 — PROJECT OVERVIEW

### What Is This Project?

**MedBotPro** is an AI-powered medical assistance web application built for Sri Lankan patients and healthcare users. It helps users:

- Chat with an AI doctor assistant about their symptoms
- Upload and analyze lab reports (blood tests, etc.) using OCR and AI
- Digitize and understand handwritten/printed prescriptions
- Track their health vitals (heart rate, blood pressure, temperature)
- View their personal health score and dashboard
- Contact support and manage their profile

The project is a **full-stack web application** with:
- A **React + TypeScript frontend** (what users see in the browser)
- A **Python Flask backend** (the server that handles all logic)
- A **MongoDB database** (stores all user data) with **SQLite as fallback**
- **Google Gemini AI** as the primary AI engine
- **Firebase** for Google Sign-In (social login)
- **Email OTP** for two-factor authentication

---

## PART 2 — WORKING FEATURES (Safe to Demonstrate)

> These features have been confirmed as implemented and functional in the codebase.

### ✅ Feature 1 — User Registration & Login with 2FA (OTP)
**Status: Fully Working**

- Users can register with name, email, and password
- Before account creation, an OTP (One-Time Password) is sent to the user's email
- Login also triggers an OTP — this is **Two-Factor Authentication (2FA)**
- Google Sign-In via Firebase is also available
- Session is stored in `localStorage` so users stay logged in after refresh
- Forgot password + OTP-based password reset also works

### ✅ Feature 2 — AI Medical Chatbot
**Status: Fully Working**

- Users can type any health question or symptom
- The system uses Google Gemini AI (gemini-2.5-flash) to generate a medical response
- If Gemini fails (quota exceeded), it falls back to OpenAI, and then to a rich built-in medical knowledge database
- The chatbot understands medical spelling mistakes (e.g., "hedache" → "headache")
- Conversations are grouped into sessions (like separate chat rooms)
- Chat history is saved to MongoDB and shown in a sidebar
- Users can attach images (e.g., a photo of a rash) and the AI will analyze them

### ✅ Feature 3 — Lab Report Analyzer
**Status: Fully Working**

- Users upload a lab report PDF or image
- The system extracts text using OCR (PaddleOCR + PyMuPDF)
- Gemini AI then analyzes the extracted text and produces:
  - A summary of the results
  - Individual test results with status (Normal/High/Low/Critical)
  - A health score (0–100)
  - Recommendations and urgent flags
- Results are saved to MongoDB for future reference

### ✅ Feature 4 — Prescription Digitizer
**Status: Fully Working**

- Users upload a photo or scan of a handwritten or printed prescription
- The system uses Gemini Vision API to read the handwriting
- It extracts medication names, dosages, frequencies, and durations
- Outputs a structured list of medications with icons and instructions
- Warns about important notes and identifies doctor/patient names
- Results are saved to the database

### ✅ Feature 5 — Health Dashboard with Vitals & Health Score
**Status: Fully Working**

- After login, users see a personalized dashboard
- Users can enter their heart rate, blood pressure (systolic/diastolic), and body temperature
- The system calculates a real health score (0–100) based on medical standards:
  - Heart rate: 60–100 bpm = Normal
  - Blood pressure: <120/80 = Normal
  - Temperature: 97–99°F = Normal
- The dashboard shows a visual score circle, color-coded vitals, recent chat activity
- There is an Emergency SOS button that shows Sri Lankan emergency numbers

### ✅ Feature 6 — User Profile Management
**Status: Fully Working**

- Users can update their name, age, blood type, allergies, medical conditions, current medications
- Password can be changed (old password verified before update)
- Notification and preference settings are available
- Profile data is stored in MongoDB

### ✅ Feature 7 — Admin Panel
**Status: Fully Working**

- Accessible at `/admin-login` with admin credentials
- Shows total users, total chats, support tickets
- Admin can view all registered users
- Admin can view and reply to support tickets
- Admin can resolve or close support tickets
- Shows database connection status (MongoDB vs SQLite)

### ✅ Feature 8 — Support Ticket System
**Status: Fully Working**

- Users can submit a support message with name, email, subject, and description
- Messages are stored in MongoDB
- Admins can view, reply to, and resolve tickets from the admin panel

---

## PART 3 — WHAT IS STILL PENDING (Do NOT Demo These)

| Feature | Status |
|---|---|
| Full mobile responsiveness (some pages) | Partially done |
| SMS 2FA via Twilio | Not fully connected (email OTP works) |
| Full PDF prescription OCR pipeline | Basic support only |
| Appointment booking system | Not implemented |
| Medication reminder push notifications | Not implemented |
| Doctor consultation booking | Not implemented |
| Real-time chat (WebSocket) | Not implemented |

---

## PART 4 — FILE STRUCTURE EXPLAINED

### Top-Level Structure
```
Final Year Project - 2/
├── client/          ← Frontend (React + TypeScript + Vite + TailwindCSS)
├── server/          ← Backend (Python + Flask)
├── package.json     ← Root-level package (just for convenience scripts)
└── project.md       ← Project notes
```

### Frontend: `client/`

| File / Folder | What It Does |
|---|---|
| `client/src/main.tsx` | Entry point — renders the React app into the browser |
| `client/src/App.tsx` | Sets up all page routes (Login, Dashboard, Chat, etc.) and protects them |
| `client/src/index.css` | Global styles — fonts, dark mode, animations |
| `client/src/firebase.ts` | Firebase configuration — enables Google Sign-In |
| `client/vite.config.ts` | Vite build tool configuration — sets up proxy to backend port 5000 |
| `client/tailwind.config.js` | TailwindCSS configuration — custom colors and animations |
| `client/tsconfig.json` | TypeScript configuration |
| `client/src/context/AuthContext.tsx` | Global login state — stores logged-in user data, saves to localStorage |
| `client/src/context/ThemeContext.tsx` | Dark/light mode toggling |
| `client/src/layouts/Layout.tsx` | Wraps all pages with the sidebar navigation |
| `client/src/components/Sidebar.tsx` | Left navigation sidebar with links to all pages |
| `client/src/components/MarkdownRenderer.tsx` | Renders AI chat responses with proper formatting (bold, lists, etc.) |
| `client/src/components/SupportModal.tsx` | The support contact form popup |
| `client/src/services/api.ts` | Axios HTTP client — all API calls to the backend go through here |

### Frontend Pages

| Page File | Route | Feature |
|---|---|---|
| `client/src/pages/Login.tsx` | `/login` | Registration, Login, OTP verification, Google Sign-In |
| `client/src/pages/Dashboard.tsx` | `/` | Health score, vitals, recent activity, emergency SOS |
| `client/src/pages/Chat.tsx` | `/chat` | AI medical chatbot with session history |
| `client/src/pages/LabAnalyzer.tsx` | `/analyzer` | Lab report upload and AI analysis |
| `client/src/pages/Prescription.tsx` | `/prescription` | Prescription upload and digitization |
| `client/src/pages/Profile.tsx` | `/profile` | User profile management |
| `client/src/pages/Admin.tsx` | `/admin` | Admin panel for user/support management |
| `client/src/pages/AdminLogin.tsx` | `/admin-login` | Admin login page |

### Backend: `server/`

| File | What It Does |
|---|---|
| `server/app.py` | Main Flask application — creates the app, connects the database, registers all routes |
| `server/config.py` | Reads all environment variables (API keys, ports, email) from the `.env` file |
| `server/database_setup.py` | Connects to MongoDB first; if MongoDB is offline, falls back to SQLite automatically |
| `server/.env` | Secret keys and credentials (Gemini API key, Firebase, email, etc.) |
| `server/requirements.txt` | Python package dependencies list |

### Backend Route Files (API Endpoints)

| File | URL Prefix | What It Handles |
|---|---|---|
| `server/routes/auth_routes.py` | `/api/auth/` | Register, Login, OTP, 2FA, Firebase login, password reset |
| `server/routes/chat_routes.py` | `/api/chat/` | AI chat messages, session history, delete chats |
| `server/routes/lab_routes.py` | `/api/lab/` | Lab report upload, OCR extraction, AI analysis, history |
| `server/routes/prescription_routes.py` | `/api/prescription/` | Prescription upload, handwriting extraction, structuring |
| `server/routes/dashboard_routes.py` | `/api/dashboard/` | Dashboard data, vitals, health score, recent activity |
| `server/routes/health_routes.py` | `/api/health/` | Save/get vitals, calculate health score |
| `server/routes/profile_routes.py` | `/api/profile/` | Get profile, update profile, change password |
| `server/routes/support_routes.py` | `/api/support/` | Submit support ticket, view messages |
| `server/routes/admin_routes.py` | `/api/admin/` | Admin dashboard stats, users, support tickets |

### Backend Service Files (Business Logic)

| File | What It Does |
|---|---|
| `server/services/gemini_service.py` | The core AI engine — calls Google Gemini API, handles fallback to OpenAI, built-in medical responses; also has medical spelling correction |
| `server/services/enhanced_ocr_service.py` | Multi-layer OCR pipeline for lab reports — PyMuPDF for digital PDFs, PaddleOCR for scanned images |
| `server/services/vision_service.py` | Prescription image reading using Gemini Vision API |
| `server/services/email_service.py` | OTP generation and email sending using Gmail SMTP |
| `server/services/ocr_service.py` | Basic OCR service (older version kept for compatibility) |

---

## PART 5 — DATABASE EXPLAINED

### Database Strategy
The system has a **dual-database strategy**:
1. **Primary**: Local MongoDB (`mongodb://localhost:27017/medbotpro`)
2. **Fallback**: SQLite file (`medbotpro_local.db`) — automatically used if MongoDB is not running

### Collections (Tables)

| Collection | What Is Stored |
|---|---|
| `users` | All registered users — name, email, hashed password, patient ID, blood type, age, allergies, conditions, medications, preferences |
| `chats` | All AI chat messages — user message, AI response, session ID, timestamp, user email |
| `lab_reports` | Lab report analyses — original filename, extracted text, AI analysis JSON, health score, timestamp |
| `prescriptions` | Prescription analyses — filename, extracted text, structured medication list, timestamp |
| `support_requests` | Support tickets — name, email, subject, message, status, admin reply |
| `vitals` | User vitals — heart rate, blood pressure, temperature, last updated |

### How Backend Connects to Frontend
- The frontend (React) runs on **http://localhost:5173**
- The backend (Flask) runs on **http://localhost:5000**
- Every API call from the frontend goes to `/api/...` which Vite proxies to port 5000
- This is configured in `client/vite.config.ts`

### Data Flow Example (Chat)
```
User types message
→ frontend (Chat.tsx) sends POST to /api/chat/
→ backend (chat_routes.py) receives it
→ calls GeminiService → Gemini AI API
→ gets response
→ saves to MongoDB (chats collection)
→ sends response back to frontend
→ Chat.tsx displays it
```

---

## PART 6 — FULL 20-MINUTE DEMO SCRIPT

> **Important:** Practice reading this aloud before the evaluation. Speak slowly and confidently.

---

### SECTION A — 2-Minute Project Introduction

*[Turn on camera. Sit straight. Look at the camera, not the screen.]*

---

**"Good evening, evaluators. My name is [Your Full Name], and my BIT student registration number is [Your Index Number].**

**Today, I am presenting the prototype demonstration of my final year project — MedBotPro.**

MedBotPro is an AI-powered medical assistance web application designed to help everyday people in Sri Lanka manage their health more effectively. The problem it solves is clear — not everyone has immediate access to a doctor, and many people do not know how to interpret their lab reports or prescriptions.

MedBotPro addresses this by providing:
- An AI chatbot that gives intelligent, medically accurate health guidance
- A lab report analyzer that reads and explains blood test results
- A prescription digitizer that converts handwritten prescriptions into structured medication lists
- A personal health dashboard with vitals tracking and a health score

The system is built using React and TypeScript on the frontend, Python Flask on the backend, Google Gemini AI as the intelligence engine, and MongoDB as the primary database.

I have successfully implemented and am ready to demonstrate the core working features of this system today.

Thank you. Let me now begin the demonstration."**

---

### SECTION B — 12-Minute Demonstration

*[Open the browser. Have the application already running. Start at the login page.]*

---

#### ⏱ Minute 1–2: Registration & Login with 2FA

**"Let me begin with the authentication system. I will first show the login page."**

*[Show the login page at http://localhost:5173/login]*

**"This is the login page of MedBotPro. The system supports two login methods.**

First, a patient can register with their name, email, and a password. When they click 'Create Account', the system sends an OTP — a One-Time Password — to their email for verification. This is the email verification step before the account is created.

Second, when logging in, the system verifies the password, and then sends another OTP to the email for two-factor authentication. This ensures that even if someone steals your password, they cannot log in without also accessing your email.

The system also supports Google Sign-In using Firebase, which you can see here."**

*[Point to the Google Sign-In button]*

**"I will now log in with my test account."**

*[Log in with your account, complete OTP, and land on Dashboard]*

---

#### ⏱ Minute 3–4: Health Dashboard

**"After a successful login, the user is taken to the Dashboard."**

*[Show the Dashboard page]*

**"This is the personal health dashboard. It shows:**

- The user's health score — which is calculated based on their vitals
- Their heart rate, blood pressure, and body temperature cards
- Recent chat activity
- An Emergency SOS button that displays Sri Lankan emergency contact numbers

Let me demonstrate the vitals feature. I will click 'Add Vitals Now' or the vital card to open the update form."**

*[Click the vitals card, enter sample values: heart rate 75, BP 120/80, temp 98.6]*

**"I have entered my heart rate, blood pressure, and temperature. Let me save this.**

*[Click Save Vitals]*

**"You can see the health score has been calculated. The system uses clinical standards — for example, a normal heart rate is 60 to 100 beats per minute, and normal blood pressure is below 120 over 80. Based on these readings, the system has given a score and a label like 'Excellent' or 'Good'."**

---

#### ⏱ Minute 5–6: AI Medical Chatbot

**"Next, let me show the core feature — the AI Medical Chatbot."**

*[Navigate to /chat]*

**"This is the chat interface. On the left, you can see the session history — each conversation is saved as a separate session. I can start a new conversation by clicking 'New Chat'."**

*[Click New Chat]*

**"Let me type a health question to demonstrate the AI."**

*[Type: "I have a headache and slight fever since yesterday, what should I do?"]*

**"I have sent this message. The system is now calling the Google Gemini AI API in the background."**

*[Wait for response]*

**"As you can see, the AI has provided a structured medical response. It tells me the possible causes, home care steps with medication recommendations like Paracetamol, warning signs to watch for, and an AI disclaimer. This is powered by Google Gemini 2.5 Flash."**

*[Now type a message with a spelling mistake: "I have a hedache and dizzines"]*

**"I will now demonstrate the medical spelling correction feature. I will intentionally type with mistakes."**

*[Show the response still understands correctly]*

**"Even with spelling errors, the system correctly identifies the symptoms. This is because I built a medical spell-correction engine into the system — it corrects common medical misspellings before sending the query to the AI."**

---

#### ⏱ Minute 7–8: Lab Report Analyzer

**"Now let me show the Lab Report Analyzer."**

*[Navigate to /analyzer]*

**"This page allows a patient to upload their lab report — either as a PDF or an image. The system will extract the text using OCR and then analyze it with Gemini AI."**

*[Have a sample lab report PDF or image ready]*

**"I will upload this sample lab report."**

*[Upload the file]*

**"The system is now processing the file. It first uses PyMuPDF to extract text from the PDF — this is called OCR, which stands for Optical Character Recognition. If the text extraction finds enough content, it sends it to Gemini AI."**

*[Wait for results]*

**"As you can see, the results show:**
- A summary of the overall lab report
- Individual test results like hemoglobin, blood glucose, WBC count — each with the actual value, the reference range, and a status like 'Normal', 'High', or 'Low'
- A health score for the report
- Recommendations from the AI

This is extremely useful for patients who receive lab reports but do not know how to interpret the values."**

---

#### ⏱ Minute 9–10: Prescription Digitizer

**"Now let me show the Prescription Digitizer."**

*[Navigate to /prescription]*

**"Doctors in Sri Lanka often write prescriptions by hand, which can be difficult for patients to read or remember. This feature solves that problem."**

*[Have a sample prescription image ready — either a photo of a handwritten prescription or a printed one]*

**"I will upload a prescription image here."**

*[Upload the file]*

**"The system uses Google Gemini Vision to read the handwriting or printed text. It then structures the information into a clean list of medications."**

*[Show results]*

**"As you can see, each medication is listed with its name, dosage, how often to take it, and the duration. The system has also identified the doctor's name and any warnings. This helps patients follow their prescriptions correctly."**

---

#### ⏱ Minute 11–12: User Profile + Admin Panel

**"Finally, let me briefly show the User Profile and the Admin Panel."**

*[Navigate to /profile]*

**"In the Profile section, patients can update their personal medical information — blood type, age, known allergies, existing medical conditions, and current medications. They can also change their password. This information feeds into the health score calculation."**

*[Navigate to /admin-login]*

**"The Admin Panel is a separate management interface. Let me log in with the admin credentials."**

*[Log in with: `admin@medbotpro.com` / `MedAdmin@2026`]*

**"This is the admin dashboard. It shows the total number of registered users, total chat messages, and support tickets. Admins can view all registered users, read and reply to support tickets, and monitor the system's database connection status. This is how the system is managed from the back end."**

*[Show the support ticket section briefly]*

**"That concludes my demonstration of the five main working features of MedBotPro — authentication with 2FA, the AI chatbot, the lab analyzer, the prescription digitizer, and the health dashboard. I also showed the admin panel and profile management as additional features."**

---

### SECTION C — 6-Minute Q&A Preparation

Below are the most likely questions from evaluators with your exact answers.

---

**Q1: "How does the system work overall?"**

> "MedBotPro is a full-stack web application. The frontend is built with React and TypeScript, and it runs in the browser. When a user performs an action — like asking a health question or uploading a lab report — the frontend sends an HTTP request to the Flask backend server. The backend processes the request, communicates with the Gemini AI API, and stores or retrieves data from MongoDB. The result is then sent back to the frontend and displayed to the user."

---

**Q2: "How is the database structured?"**

> "The database is MongoDB, which stores data in collections similar to tables in SQL. We have six main collections: users — which stores all registered patient accounts with hashed passwords; chats — which stores all AI chat conversations; lab_reports — which stores uploaded lab report analyses; prescriptions — which stores prescription analyses; vitals — which stores patient health readings; and support_requests — which stores support tickets. If MongoDB is unavailable, the system automatically falls back to SQLite, which is a lightweight file-based database."

---

**Q3: "How does the AI work?"**

> "The AI is powered by Google Gemini, specifically the gemini-2.5-flash model. When a user types a message, it is sent to the Gemini API along with a detailed system prompt that instructs it to behave as a professional medical assistant. If Gemini's quota is exceeded, the system falls back to OpenAI. If both fail, there is a built-in fallback database with detailed responses for over 20 common symptoms like fever, headache, dizziness, and chest pain. There is also a medical spelling correction engine that fixes typos before the message is sent to the AI."

---

**Q4: "How is the system secure?"**

> "The system implements several security measures. First, passwords are never stored in plain text — they are hashed using bcrypt before being saved to the database. Second, login uses two-factor authentication — after entering the password, an OTP is sent to the user's email, and they must enter it to complete login. Third, the backend adds security HTTP headers to every response — including X-Content-Type-Options, X-Frame-Options, and a Content Security Policy. Fourth, all user inputs are sanitized to prevent XSS attacks. Fifth, rate limiting is applied to prevent too many requests from the same IP address. Admin endpoints require a special admin key header."

---

**Q5: "How does the frontend connect to the backend?"**

> "The frontend is a React application running on port 5173. The backend Flask server runs on port 5000. The frontend uses Axios — a JavaScript library — to send HTTP requests to the backend. In the Vite configuration file — vite.config.ts — there is a proxy setting that forwards any request starting with '/api' to the backend at localhost:5000. This means the frontend never needs to hardcode the full backend URL; it just uses '/api/chat/', '/api/lab/', and so on."

---

**Q6: "Is the project fully finished?"**

> "The core features that address the main problem — medical assistance through AI — are fully implemented and working. These include user authentication with 2FA, the AI chatbot, lab report analysis, prescription digitization, and the health dashboard. Some extended features like appointment booking, SMS notifications, and real-time chat are planned for future development. For a prototype demonstration, the current implementation shows a complete and functional system that solves the core problem stated in the project proposal."

---

**Q7: "Did you build this yourself or use AI tools?"**

> "I used AI coding tools to assist in development, similar to how a professional developer would use GitHub Copilot or other AI assistants. These tools help write boilerplate code faster, but all the architectural decisions, feature design, database structure, API design, and integration logic were planned and directed by me. I understand how every part of the system works, which is why I can explain the code, the database structure, and the flow of data through the system. Using AI tools in software development is a standard industry practice."

---

**Q8: "What database did you use and why?"**

> "I used MongoDB as the primary database because it is a NoSQL document database that works well with JSON data, which is what the REST API returns. Medical records like prescriptions and lab report analyses are complex nested objects that fit naturally into MongoDB's document structure. I also implemented SQLite as an automatic fallback, so the system continues to work even if MongoDB is not running. This makes the system more reliable."

---

**Q9: "Can you show me where in the code [feature X] is implemented?"**

> Use this table:

| Feature | Frontend File | Backend File |
|---|---|---|
| Login/Register | `client/src/pages/Login.tsx` | `server/routes/auth_routes.py` |
| Chat with AI | `client/src/pages/Chat.tsx` | `server/routes/chat_routes.py` + `services/gemini_service.py` |
| Lab Analyzer | `client/src/pages/LabAnalyzer.tsx` | `server/routes/lab_routes.py` + `services/enhanced_ocr_service.py` |
| Prescription | `client/src/pages/Prescription.tsx` | `server/routes/prescription_routes.py` + `services/vision_service.py` |
| Dashboard | `client/src/pages/Dashboard.tsx` | `server/routes/dashboard_routes.py` + `health_routes.py` |
| Profile | `client/src/pages/Profile.tsx` | `server/routes/profile_routes.py` |
| Admin Panel | `client/src/pages/Admin.tsx` | `server/routes/admin_routes.py` |
| Database | — | `server/database_setup.py` |
| AI Engine | — | `server/services/gemini_service.py` |

---

**Q10: "What is the ERD of this system?"**

> "The system has six main entities: User, Chat, LabReport, Prescription, Vitals, and SupportRequest. The User entity has a one-to-many relationship with Chat — one user can have many chat sessions. Similarly, one User can have many LabReports, many Prescriptions, and many SupportRequests. Each User has one Vitals record. The User entity stores the patient ID as a unique identifier. In MongoDB, these are separate collections linked by the userEmail field, which acts as the foreign key equivalent."

---

**Q11: "How does the 2FA work technically?"**

> "When a user logs in with the correct email and password, the backend generates a 6-digit random OTP using Python's secrets module, stores it temporarily in memory with a 10-minute expiry, and sends it to the user's email using the Gmail SMTP service. The frontend then shows an OTP input screen. When the user enters the OTP, the frontend sends it to the backend, which verifies it against the stored OTP. If it matches and has not expired, the login is completed and the user session token is returned. This means even if a password is compromised, the account is still safe."

---

### CLOSING STATEMENT

*[After Q&A, when told the time is up or when questions are done]*

**"Thank you very much for this opportunity. I have demonstrated the core working features of MedBotPro — authentication with two-factor security, the AI-powered medical chatbot, lab report analysis, prescription digitization, the health dashboard with vitals tracking, and the admin management panel.**

**I believe MedBotPro addresses a real healthcare problem faced by patients in Sri Lanka, and I look forward to completing the remaining planned features in the next development phase.**

**Thank you for your time and evaluation."**

---

## PART 7 — QUICK REFERENCE CARD (Print or Keep Open)

### Passwords to Remember
| Account | Email | Password |
|---|---|---|
| Admin | `admin@medbotpro.com` | `MedAdmin@2026` |
| Your test user | [Your email] | [Your password] |

### How to Start the Application
1. **Start Backend**: Open terminal in `server/` → `python app.py`
2. **Start Frontend**: Open terminal in `client/` → `npm run dev`
3. **Browser**: Go to `http://localhost:5173`

### Key Numbers to Know
- Frontend port: **5173**
- Backend port: **5000**
- Database: **MongoDB** (localhost:27017/medbotpro) or **SQLite** (fallback)
- AI: **Google Gemini 2.5 Flash** (primary), OpenAI (secondary), built-in (tertiary)
- Authentication: **2FA via email OTP** + **Google Firebase Sign-In**

### What Each Technology Does
| Technology | Role |
|---|---|
| React + TypeScript | User interface (frontend) |
| Vite | Build tool for React |
| TailwindCSS | Styling/design system |
| Python Flask | Web server (backend) |
| MongoDB | Primary database |
| SQLite | Fallback database |
| Google Gemini AI | AI responses (chat, lab, prescription) |
| Firebase | Google Sign-In |
| bcrypt | Password hashing (security) |
| PyMuPDF | PDF text extraction |
| PaddleOCR | Image text extraction |
| Axios | HTTP requests from frontend to backend |

---

*This document was prepared based on a full analysis of the MedBotPro project codebase.*
*Last analyzed: May 17, 2026*
