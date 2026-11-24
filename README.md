# MedBotPro

Welcome to the MedBotPro repository! This is a comprehensive full-stack application integrating an AI-powered medical assistant.

## Overview

MedBotPro is designed to assist with medical-related queries using advanced AI models like Google Gemini and OpenAI. The project consists of a React/Vite frontend (Client) and a Python/Flask backend (Server).

## Features
- AI-Powered Chatbot Assistant
- Secure User Authentication (via Firebase)
- Medical Lab Analyzer (OCR using Vision API/EasyOCR)
- Email Notifications (SendGrid / Gmail)
- MongoDB integration for data storage

## Tech Stack
- **Frontend**: React, Vite, Tailwind CSS, Firebase Auth
- **Backend**: Python, Flask, MongoDB, SQLite (local testing)
- **AI Integration**: Google Gemini API, OpenAI API

## Architecture
The application is split into two main directories:
- `/client`: Contains the frontend user interface code.
- `/server`: Contains the backend API, AI logic, and database connections.

---

## Installation & Environment Setup

This project uses secure `.env` files to store private API keys and database URLs. These files are deliberately ignored from GitHub to keep them secure.

Follow these steps to set up the project locally.

### 1. Server (Backend) Setup

1. **Navigate to the server folder:**
   ```bash
   cd server
   ```

2. **Create your environment variables:**
   Copy the example file to create your own secure configuration.
   ```bash
   cp .env.example .env
   ```
   *(On Windows Command Prompt, use `copy .env.example .env`)*

3. **Configure your `.env`:**
   Open the newly created `server/.env` file and replace the placeholder text with your actual API keys. 
   **IMPORTANT:** Do not commit the `.env` file to GitHub!

4. **Install Python dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

5. **Run the server:**
   ```bash
   python app.py
   ```

### 2. Client (Frontend) Setup

1. **Navigate to the client folder:**
   ```bash
   cd client
   ```

2. **Create your environment variables:**
   Copy the example configuration file:
   ```bash
   cp .env.example .env
   ```
   *(On Windows Command Prompt, use `copy .env.example .env`)*

3. **Configure your `.env`:**
   Open `client/.env` and fill in your Firebase configuration keys.

4. **Install Node modules:**
   ```bash
   npm install
   ```

5. **Run the frontend:**
   ```bash
   npm run dev
   ```

---

## Folder Structure

```text
MedBotPro/
├── client/                 # Frontend React Application
│   ├── src/                # UI Components and pages
│   ├── .env.example        # Safe template for frontend keys
│   └── package.json        # Frontend dependencies
├── server/                 # Backend Python Application
│   ├── app.py              # Main Flask server entry point
│   ├── .env.example        # Safe template for backend keys
│   └── requirements.txt    # Backend dependencies
├── .gitignore              # Rules for files to keep private
└── README.md               # This documentation file
```

## Troubleshooting
- **Missing API Keys Error**: Ensure that you have created both `.env` files (in `/client` and `/server`) and populated them with real values.
- **Port Conflicts**: The backend runs on port 5000 by default. If this port is in use, change the `PORT` variable in your `server/.env`.

## Future Improvements
- Migration from SQLite to fully scalable MongoDB setup.
- Advanced automated testing coverage.
- CI/CD pipelines for automatic deployment.

## License
All rights reserved.

## Contact
For questions or support, please contact the repository owner.



<a href="https://deepwiki.com/NMahnaff/MedBotPro"><img src="https://deepwiki.com/badge.svg" alt="Ask DeepWiki"></a>
