# MedBotPro: Intelligent LLM-Powered Virtual Health Assistant

## Overview
**MedBotPro** is an AI-powered healthcare companion designed to democratize health literacy. It bridges the gap between complex medical data and patient understanding by leveraging a "Hybrid AI" architecture. The system interprets lab reports, translates illegible handwritten prescriptions, and provides safe, context-aware symptom analysis.

## Problem Statement
Patients often face three critical issues:
1. **Data Literacy Gap**: Lab reports contain complex jargon (e.g., "High Lymphocytes") that laypeople cannot interpret.
2. **Handwriting Barrier**: Illegible doctors' prescriptions lead to medication errors and confusion.
3. **AI Hallucination**: Standard AI chatbots invent unverified medical facts, making them unsafe for health guidance.

## Architecture (Hybrid AI)
MedBotPro relies on a specialized multi-model approach to ensure accuracy and safety:
- **Google Gemini Pro**: Handles medical reasoning, conversational symptom analysis, and text summarization.
- **GPT-4o Vision**: Specifically employed to decipher difficult handwritten prescriptions where traditional OCR fails.
- **RAG (Retrieval-Augmented Generation)**: Grounded on clinical guidelines using **LangChain** and a **FAISS** vector database to eliminate hallucinations.

## Key Features
1. **Patient Dashboard**: A central command center featuring a real-time 'Health Score', visual vital trackers, and an Emergency SOS display.
2. **Symptom Chatbot**: A secure conversational interface powered by RAG, distinctly marking verified clinical knowledge for the user.
3. **Lab Report Analyzer**: A drag-and-drop tool that extracts data from PDF reports using Tesseract OCR and summarizes the results in plain English.
4. **Prescription Reader**: Converts photos of handwritten notes into digitized medication names, dosages, and automated reminders.

## Technology Stack
The application is built using a modern, production-grade cloud architecture:
- **Frontend**: React.js, TypeScript, Tailwind CSS, Framer Motion (Glassmorphic UI).
- **Backend**: Python Flask (API Orchestrator).
- **Database**: MongoDB Atlas (NoSQL for unstructured chat/report data).
- **Authentication**: Firebase (Secure Google Login).
- **AI/ML**: Google Gemini API, OpenAI GPT-4o API, LangChain, FAISS, PyMuPDF OCR.
- **DevOps**: Docker Containerization, GitHub Actions (CI/CD), DigitalOcean Deployment.

## Project Structure
```text
MedBotPro/
├── client/                 # React Frontend
│   ├── public/             # Static Assets
│   ├── src/
│   │   ├── components/     # UI Primitives & Sidebar
│   │   ├── layouts/        # Layout Wrappers
│   │   ├── pages/          # Dashboard, Chat, LabAnalyzer, Prescription, Profile
│   │   ├── App.tsx         # Main Routing
│   │   └── index.css       # Tailwind & Glassmorphism Global Styles
│   ├── package.json
│   ├── tailwind.config.js  # Color Palette & Theme Configuration
│   └── vite.config.ts      
├── server/                 # Python Flask Backend (In Progress)
│   ├── app.py              # Main Application Entry Point
│   ├── config.py           # Environment Configurations
│   ├── routes/             # API Endpoints
│   └── services/           # AI Logic (RAG, OCR, Prompts)
└── project.md              # Project Documentation
```

## Getting Started (Local Development)

### 1. Frontend Setup
```bash
cd client
npm install
npm run dev
```
The frontend will be available at `http://localhost:5173`.

### 2. Backend Setup (Placeholder)
```bash
cd server
python -m venv venv
source venv/Scripts/activate  # On Windows
pip install -r requirements.txt
flask run
```
The backend API will run on `http://localhost:5000`.

## Future Scope
- Implementation of Multi-Language Support (Sinhala/Tamil) for broader accessibility.
- Integration of a Drug Interaction Checker to automatically warn users of medication conflicts.
- Speech-to-Text capabilities for easier symptom logging for elderly patients.
