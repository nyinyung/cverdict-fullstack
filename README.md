CVREDICT
CV Scanner & Candidate Ranking System

CVREDICT is a web-based CV screening and candidate ranking application that uses deterministic keyword matching and weighted scoring to evaluate candidate qualifications.

The application supports PDF, DOCX, and TXT documents and automatically generates candidate rankings based on configurable screening criteria.

CVREDICT does not use Artificial Intelligence, Machine Learning, Large Language Models, or external AI services.

1. Project Overview

CVREDICT allows users to:

Upload multiple CV documents.
Extract text from PDF, DOCX, and TXT files.
Create and manage screening keywords.
Configure keyword categories and weights.
Perform deterministic keyword matching.
Calculate weighted candidate scores.
Classify candidates automatically.
Generate candidate rankings.
Inspect candidate screening results.
Export candidate rankings to CSV.
Candidate Classification
Backend Classification	Display Label	Description
LULUS	PASSED	Meets passing requirements
DIPERTIMBANGKAN	CONSIDERED	Partially meets requirements
TIDAK_LULUS	REJECTED	Fails minimum requirements
2. Technology Stack
Backend
Python 3.11+
FastAPI
Uvicorn
Pydantic
Python Multipart
PyMuPDF
python-docx
Frontend
React
Vite
JavaScript
Tailwind CSS
React Router
Lucide React
Storage
Python In-Memory Store
No Database
Communication
REST API
JSON
3. Project Directory Structure
text
cverdict/
¦
+-- backend/
¦   +-- app/
¦   ¦   +-- api/
¦   ¦   +-- models/
¦   ¦   +-- schemas/
¦   ¦   +-- services/
¦   ¦   +-- storage/
¦   ¦   +-- utils/
¦   ¦   +-- main.py
¦   ¦   +-- config.py
¦   ¦
¦   +-- tests/
¦   +-- requirements.txt
¦   +-- .env.example
¦   +-- README.md
¦
+-- frontend/
¦   +-- public/
¦   +-- src/
¦   ¦   +-- api/
¦   ¦   +-- hooks/
¦   ¦   +-- utils/
¦   ¦   +-- App.jsx
¦   ¦   +-- main.jsx
¦   ¦   +-- index.css
¦   ¦
¦   +-- package.json
¦   +-- README.md
¦
+-- filetest/
¦   +-- Sample CV files for testing
¦
+-- .gitignore
+-- README.md

4. Requirements

Install the following software before running CVREDICT:

Python 3.11 or newer.
Node.js and npm.
Git.
5. Local Installation
Step 1: Clone Repository
bash
git clone https://github.com/USERNAME/cverdict.git

cd cverdict


Replace USERNAME with your GitHub username.

Step 2: Backend Installation

Navigate to the backend directory:

bash
cd backend


Create a virtual environment:

bash
python -m venv venv


Activate the environment on Windows:

bash
venv\Scripts\activate


Install dependencies:

bash
pip install -r requirements.txt


Start the backend:

bash
uvicorn app.main:app --reload


Backend URL:

text
http://localhost:8000


API Documentation:

text
http://localhost:8000/docs

Step 3: Frontend Installation

Open another terminal and navigate to the frontend directory:

bash
cd cverdict/frontend


Install dependencies:

bash
npm install


Start the frontend:

bash
npm run dev


Frontend URL:

text
http://localhost:5173

6. Core Features
CV Upload
Multiple file upload.
PDF support.
DOCX support.
TXT support.
Maximum file size of 10 MB per file.
Duplicate filename detection.
Empty file validation.
Text extraction status.
Scanned PDF detection.
Keyword Management

Supported categories:

MUST_HAVE
GOOD_TO_HAVE
NEGATIVE

Supported matching types:

EXACT
PARTIAL
Screening Engine
Deterministic keyword matching.
Weighted scoring.
Mandatory keyword validation.
Negative keyword penalties.
Candidate classification.
Candidate Ranking

Candidates are sorted using:

Highest score.
Highest MUST_HAVE match count.
Highest GOOD_TO_HAVE match count.
Alphabetical filename.
Result Management
Candidate detail inspection.
Matched keyword information.
Missing keyword information.
Scoring breakdown.
Extracted CV text.
Candidate deletion.
Session reset.
CSV export.
7. Default Screening Configuration
text
PASSING_SCORE       = 70.0
CONSIDERATION_SCORE = 40.0
MAX_SCORE           = 100.0


Scoring distribution:

text
MUST_HAVE    = 60%
GOOD_TO_HAVE = 40%
NEGATIVE     = Configurable penalty


Final scores are normalized between 0 and 100.

8. Testing

CVREDICT provides a dedicated folder for sample CV documents:

text
filetest/


Use this directory to organize dummy PDF, DOCX, and TXT files for testing.

Backend unit tests:

bash
cd backend

pytest


Test coverage includes:

File upload validation.
Text extraction.
Keyword matching.
Score calculation.
Candidate classification.
Candidate ranking.
API integration.

Do not commit real candidate CVs or confidential personal information to the repository.

9. API Endpoints
Method	Endpoint
GET	/api/health
POST	/api/upload
GET	/api/upload
DELETE	/api/upload/{cv_id}
GET	/api/keywords
POST	/api/keywords
PUT	/api/keywords/{keyword_id}
DELETE	/api/keywords/{keyword_id}
POST	/api/screening/run
POST	/api/screening/run-all
GET	/api/screening/config
PUT	/api/screening/config
GET	/api/screening/summary
GET	/api/candidates
GET	/api/candidates/{candidate_id}
DELETE	/api/candidates/{candidate_id}
GET	/api/export/csv
10. Deployment

CVREDICT supports separate frontend and backend hosting.

Frontend Deployment

Platform: Vercel

Root Directory:

text
frontend


Build Command:

bash
npm run build


Output Directory:

text
dist


Environment Variable:

env
VITE_API_BASE_URL=https://YOUR-BACKEND-URL/api

Backend Deployment

Platform: Render

Root Directory:

text
backend


Build Command:

bash
pip install -r requirements.txt


Start Command:

bash
uvicorn app.main:app --host 0.0.0.0 --port $PORT


Configure CORS to allow requests from the deployed Vercel frontend.

11. Important Notes
No database is required.
No AI or Machine Learning is used.
No LLM integration is used.
No external API keys are required for core functionality.
Uploaded binary files are not stored permanently.
Application records are stored in Python memory.
Restarting the backend clears session data.
Scanned PDFs requiring OCR are outside the MVP scope.

For public deployment, implement authentication and appropriate protection for candidate personal information.

12. Project Information

Project Name: CVREDICT

Project Description: CV Scanner & Candidate Ranking System

Version: 1.0.0

Application Type: Local Web-Based / Cloud-Deployable Application

Backend: Python + FastAPI

Frontend: React + Vite

Storage: In-Memory

License: To be determined.