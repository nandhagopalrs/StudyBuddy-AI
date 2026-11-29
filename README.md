StudyBuddy AI

An AI study assistant for college students. Upload your notes (PDF or pasted text) and get a summary, flashcards, a quiz and presentation slides. Ask the AI chat your doubts, download the results as PDF or PowerPoint, and track your study time and quiz scores.

Built with Python, Flask, MySQL, HTML, CSS and JavaScript as a BCA capstone project at Asian School of Business, Trivandrum (CUSAT).

Screenshots
Home page	Summary
Home page	Summary
Flashcards	Quiz
Flashcards	Quiz
Slides (PowerPoint download)	AI chat
Slides	AI chat
Study timer and progress	Admin dashboard
Study	Admin

The screenshots use sample data. The site works on laptop and mobile screens in a dark theme.

Features
Study material from your notes: summary with key points and exam questions, flashcards that flip, a multiple-choice quiz with instant feedback, and slides with a preview.
Downloads: summary, flashcards and quiz as PDF; slides as an editable PowerPoint (.pptx) file.
AI chat: answers study questions and can use a selected note as context.
Student accounts: sign up and log in, private My Notes. Guests can use the site too.
Study tools: focus and break timer, day streak, seven-day chart and quiz scores.
Admin area (owner only): statistics, charts, student list with block/unblock, note and chat overview, note deletion.
Daily AI limits: separate limits for guests and logged-in students. Saved results are reused, so the AI is called only once per item.
Tech stack
Part	Technology
Backend	Python 3, Flask
Database	MySQL (mysql-connector-python)
Frontend	HTML (Jinja2), CSS, JavaScript
AI	Any OpenAI-compatible API (Google Gemini by default)
Files	pypdf (read PDFs), ReportLab (PDF), python-pptx (PowerPoint)
Getting started (Windows, VS Code)
Install Python 3 and MySQL Community Server, then clone this repository and open the folder in VS Code.
Open a terminal (use Command Prompt) and create a virtual environment:
python -m venv venv
venv\Scripts\activate
Install the packages:
pip install -r requirements.txt
Create your settings file:
copy .env.example .env

Open .env and fill in your MySQL password, admin username and password, a secret key and your AI key. 5. Start the app:

python app.py

The database and tables are created automatically on the first run. 6. Open http://127.0.0.1:5000 in your browser. The admin page is at http://127.0.0.1:5000/admin.

Configuration (.env)
Setting	Purpose
DB_HOST, DB_PORT, DB_USER, DB_PASSWORD, DB_NAME	MySQL connection
SECRET_KEY	Secret used for sessions (use long random text)
ADMIN_USERNAME, ADMIN_PASSWORD	Login for the admin area
AI_API_KEY, AI_BASE_URL, AI_MODEL	AI service settings
LIMIT_AI_PER_DAY_GUEST, LIMIT_AI_PER_DAY_USER	Daily AI limits (defaults: 10 and 40)

AI key: get a free key from Google AI Studio. AI_MODEL must be a model name that is currently available to you, so check the provider's model list. The value in .env.example comes from a documentation example; if you see a 404 error, change it. Any OpenAI-compatible service also works by changing AI_BASE_URL, AI_MODEL and AI_API_KEY.

Project structure
studybuddy/
├── app.py                  Starts the app
├── config.py               Reads settings from .env
├── requirements.txt        Python packages
├── .env.example            Template for your settings
├── database/
│   ├── db.py               MySQL helpers and automatic setup
│   └── schema.sql          Table definitions
├── routes/
│   ├── main.py             Pages, upload, My Notes, Study, downloads
│   ├── auth.py             Sign up, login, logout
│   ├── api.py              AI endpoints, study time, quiz scores
│   ├── helpers.py          CSRF, note access, daily AI limits
│   └── admin.py            Admin login, dashboard, block users
├── services/
│   ├── pdf_service.py      Reads text from PDFs
│   ├── ai_service.py       Talks to the AI service
│   ├── export_service.py   Creates PDF and PowerPoint files
│   └── progress_service.py Study time, streak and quiz numbers
├── templates/              HTML pages
└── static/                 CSS and JavaScript
Security notes
Passwords are stored as hashes. Forms use CSRF tokens and SQL queries are parameterised.
A logged-in student's notes are private. A guest's note can be opened by anyone who has its random link.
Never upload your .env file. It is listed in .gitignore.
The AI limit counts guests by IP address. Behind a proxy, set it up so the real IP is passed on.
Limitations
Scanned (image-only) PDFs are not supported because there is no OCR.
AI answers can be wrong. Check important facts with your textbook.
PDF downloads use a standard font, so letters outside the English and European range (for example Malayalam) appear as ?.
No email verification or password reset yet.
python app.py uses Flask's development server. Use a production server and HTTPS before hosting publicly.
Future work

OCR for scanned PDFs, Malayalam and other languages in downloads, email verification and password reset, sharing notes with friends, spaced-repetition flashcards, and hosting with HTTPS.
