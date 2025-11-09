🖥️ Facial Attendance System

A Face Recognition–based Attendance Management System built using Python, OpenCV, dlib/face_recognition, and PostgreSQL.
This application captures live webcam feeds, recognizes registered faces, and automatically marks attendance in the database.

🚀 Features

🔥 Real-time face recognition using webcam

🗄️ Attendance stored in PostgreSQL database (instead of CSV)

⏱️ Time recorded in 12-hour AM/PM format

📂 Automatically saves attendance logs by date

🔄 Session-based deduplication (no duplicate entries per session)

📊 Simple Streamlit Dashboard for viewing and exporting attendance

⚡ Optimized for fast detection and reliable recognition

🛠️ Tech Stack

Python 3.10+

OpenCV (cv2) for video processing

dlib & face_recognition for face detection/encoding

PostgreSQL for database storage

SQLAlchemy for ORM and DB management

Streamlit (optional) for attendance dashboard

PyYAML for configuration handling

⚙️ Setup & Installation
# Clone the repo
git clone https://github.com/<your-username>/facial-attendance-system.git
cd facial-attendance-system

# Create virtual environment
python -m venv .venv
source .venv/Scripts/activate      # Windows
# or
source .venv/bin/activate          # Linux/Mac

# Install dependencies
pip install -r requirements.txt

▶️ How to Run
1. Start Face Recognition Attendance
python recognize_and_mark.py

2. (Optional) Open Attendance Dashboard
streamlit run app_streamlit.py

📊 Future Improvements

✅ Web-based UI (FastAPI/React)

✅ Email/SMS notifications for absentees

✅ Multi-camera support

✅ Cloud-based storage & analytics dashboard














