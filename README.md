
# 💜 TaskPilot – AI-Powered Student Productivity Assistant

### Plan Smart. Study Better. Achieve More.

TaskPilot is an AI-powered student productivity assistant designed to help students organize their academic workload, manage assignments, create personalized study schedules, and track their productivity.

Built using **Python, Streamlit, SQLite, and Google Gemini AI**, TaskPilot provides a simple and interactive academic workspace that helps students stay organized and manage their time more effectively.

---

## ✨ Features

### 📊 1. Student Dashboard
- Personalized student dashboard.
- Overview of academic tasks and study activities.
- Quick access to productivity tools.
- Organized academic workspace.

### 📝 2. Task Management
- Create and manage academic tasks.
- Update and delete existing tasks.
- Track task completion.
- Organize assignments and deadlines.

### 🤖 3. AI Study Planner
- Generate personalized study schedules using Gemini AI.
- Create structured study plans.
- Save generated study schedules.
- Export study plans as PDF files.

### 💬 4. AI Study Assistant
- AI-powered academic assistance.
- Ask questions and get helpful explanations.
- Maintain conversation context during a session.
- Get support with study-related activities.

### 🎯 5. Smart Priorities
- Organize tasks based on urgency and deadlines.
- Identify important academic activities.
- Make better decisions about what to study first.

### 📈 6. Progress Tracker
- Monitor academic productivity.
- Visualize study progress.
- View task completion statistics.
- Track learning consistency.

### ⚙️ 7. Student Settings
- Manage student profile information.
- Access personal account settings.

### 🔐 8. Authentication
- Student registration.
- Secure sign-in.
- Individual student workspace.

---

## 🛠️ Technologies Used

| Technology | Purpose |
|---|---|
| Python | Core application development |
| Streamlit | User interface |
| SQLite | Database management |
| Google Gemini AI | AI-powered features |
| Pydantic | Data validation |
| Plotly | Data visualization |
| ReportLab | PDF generation |
| HTML & CSS | UI styling |

---

## 📂 Project Structure

```text
TaskPilot/
│
├── app.py
├── requirements.txt
├── README.md
├── .env.example
├── .gitignore
│
├── assets/
│   ├── logo_icon.jpg
│   └── mascot_hero.jpg
│
├── core/
│   ├── __init__.py
│   ├── db.py
│   ├── gemini_service.py
│   ├── models.py
│   └── pdf_export.py
│
├── views/
│   ├── __init__.py
│   ├── auth.py
│   ├── dashboard.py
│   ├── tasks.py
│   ├── planner.py
│   ├── assistant.py
│   ├── priorities.py
│   ├── progress.py
│   └── settings.py
│
└── data/
    └── Database created automatically
```

---

## 🚀 Getting Started

Follow these steps to run TaskPilot locally.

### Prerequisites

- Python 3.10 or newer
- Git
- Google Gemini API key

### 1. Clone the Repository

```bash
git clone https://github.com/YOUR-USERNAME/TaskPilot-AI-Student-Assistant.git
```

### 2. Navigate to the Project Folder

```bash
cd TaskPilot-AI-Student-Assistant
```

### 3. Create a Virtual Environment

**Windows:**

```powershell
py -m venv .venv
.venv\Scripts\activate
```

### 4. Install Dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure Environment Variables

Create a `.env` file using the example file.

```powershell
Copy-Item .env.example .env
```

Open `.env` and add your Gemini API key:

```env
GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=your_supported_gemini_model
```

Keep your API key private. Never upload your `.env` file to GitHub.

### 6. Run the Application

```bash
streamlit run app.py
```

The application will open in your browser.

---

## 🔑 AI Configuration

TaskPilot uses the Google Gemini API to power its AI-based features.

A valid Gemini API key and an active internet connection are required for AI functionality.

You can obtain an API key from:

[Google AI Studio](https://aistudio.google.com/)

---

## 🖼️ Application Screenshots

Add screenshots of your actual application here.

### Login & Registration
<!-- Add login screenshot here -->

### Student Dashboard
<!-- Add dashboard screenshot here -->

### AI Study Planner
<!-- Add study planner screenshot here -->

### AI Study Assistant
<!-- Add assistant screenshot here -->

### Progress Tracker
<!-- Add progress tracker screenshot here -->

---

## 🔒 Security & Data

- API credentials are stored in environment variables.
- `.env` files should never be committed to GitHub.
- SQLite is used for local data persistence.
- Do not upload private student information or real database files.

**Deployment note:** A local SQLite database is not automatically persistent on every cloud hosting platform. Configure durable storage before relying on it for long-term student data.

---

## 🎯 Project Objective

The main objective of TaskPilot is to simplify student productivity by combining task management, AI-powered study planning, academic assistance, and progress tracking into one unified platform.

It aims to help students plan effectively, stay organized, and make their academic journey more productive.

---

## 👩‍💻 Developer

**Developed as an academic project.**

**Project:** TaskPilot – AI-Powered Student Productivity Assistant

**Tagline:** Plan Smart. Study Better. Achieve More.

---

### 💜 Stay Organized. Study Smarter. Achieve More.
