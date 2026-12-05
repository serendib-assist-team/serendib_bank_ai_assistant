# Serendib Assist — React frontend

The frontend is a React + TypeScript single-page application built with Vite. It is kept separate from the Python backend in the repository root.

## Requirements

- Node.js 20.19 or newer
- npm 10 or newer
- FastAPI backend (for live API features; frontend screens can be explored without it)

## Setup

From the repository root:

```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```

Open the local URL printed by Vite (normally http://127.0.0.1:5173).

## Environment

Set `VITE_API_BASE_URL` in `frontend/.env` to the FastAPI base URL. The default is `http://127.0.0.1:8000`.

**Never put API keys, passwords, or other secrets in frontend environment variables.** Vite variables are included in browser code and are public.

## Available scripts

- `npm run dev` — start the development server
- `npm run typecheck` — run TypeScript checks
- `npm run build` — type-check and build production assets
- `npm run preview` — preview the production build

## Current integration status

The UI foundation includes workspace navigation, overview, assistant, documents, knowledge graph, agent activity, evaluation and settings screens. The API client currently expects:

- `GET /health`
- `POST /api/chat`

These are frontend integration contracts only. They must be implemented and tested in FastAPI before the corresponding live features are considered complete. Other screens intentionally show pending states rather than fabricated documents, graph data, agent traces or evaluation metrics.

## Technology

React, TypeScript, Vite, Tailwind CSS v4, React Router, TanStack Query, Recharts, React Flow, Motion, Lucide React, class-variance-authority, clsx and tailwind-merge. The graph and chart packages are included for upcoming data-backed screens; no fake graph or evaluation dataset is rendered.
