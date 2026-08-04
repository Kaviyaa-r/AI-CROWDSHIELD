# 🛡️ AI CrowdShield

**Advanced Crowd Analytics & Anomaly Detection System**

![Status](https://img.shields.io/badge/Status-Operational-success)
![Python](https://img.shields.io/badge/Python-3.9+-blue)
![Docker](https://img.shields.io/badge/Docker-Ready-blue)
![YOLOv8](https://img.shields.io/badge/AI-YOLOv8-magenta)

## 📖 Project Overview
AI CrowdShield is a full-stack security operations platform designed to monitor crowd density and behavior in real-time. It uses **Deep Learning (YOLOv8)** to detect people from video feeds and calculates risk levels (Stampede Risk, High Density) instantly.

### 🌟 Key Features
-   **Real-Time Surveillance**: Connects to webcams or video files.
-   **AI Anomaly Detection**: Automated risk assessment (Low/Medium/High).
-   **Security Ops Dashboard**: Premium Dark Mode UI for monitoring.
-   **Incidents Log**: Database-backed history of all critical events.
-   **Smart Alerts**: Visual and audio alerts for high-risk situations.

---

## 🚀 How to Run (Recommended)

The easiest way to run the full system (App + API + Database) is using Docker.

### Prerequisites
-   Docker Desktop installed.

### Steps
1.  Open a terminal in this folder.
2.  Run the composition:
    ```bash
    docker-compose up --build
    ```
3.  Access the application:
    -   **Dashboard**: [http://localhost:8501](http://localhost:8501)
    -   **API Docs**: [http://localhost:8000/docs](http://localhost:8000/docs)
4. View the deployed application:
    -   https://ai-crowdshield.onrender.com/
---

## 💻 Manual Setup (No Docker)

If you prefer running it directly with Python:

1.  **Install Dependencies**:
    ```bash
    pip install -r requirements.txt
    ```

2.  **Start the API Server** (Terminal 1):
    ```bash
    uvicorn api.main:app --host 0.0.0.0 --port 8000
    ```

3.  **Start the Dashboard** (Terminal 2):
    ```bash
    streamlit run app.py
    ```

---

## 📂 Project Structure
-   `app.py`: Main Streamlit Dashboard entry point.
-   `api/`: FastAPI backend for specialized inference.
-   `modules/`: Core logic (Database, Auth, Crowd Detection).
-   `styles.css`: Custom CSS for the "Security Ops" theme.
-   `docker-compose.yml`: Container orchestration config.

## 👥 Authors
*   **Kaviyaa R** - Lead Developer
