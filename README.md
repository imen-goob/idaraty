# iDaraty — Chatbot Intelligent pour l'E-Administration Tunisienne

Projet de Fin d'Année — ISIMG Gabès 2025/2026
Réalisé par : Imen Gabtni & Eya Gabtni
Encadrante : Mme. Olfa Bouchaala

## Description
Chatbot bilingue (FR/AR) basé sur RAG + LangGraph + Gemini 2.5 Flash

## Stack Technique
- Backend : FastAPI + LangGraph + ChromaDB
- Frontend : React.js + Tailwind CSS
- LLM : Google Gemini 2.5 Flash
- Maps : OpenStreetMap + Overpass API

## Installation

### Backend
cd backend
python -m venv venv
venv\Scripts\activate      # Windows
pip install -r requirements.txt
cp .env.example .env       # puis remplir les valeurs
uvicorn main:app --reload

### Frontend
cd frontend
npm install
cp .env.example .env.local
npm run dev