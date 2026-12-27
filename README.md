# Chore chart

A chore chart for a shared home: a weekly schedule now, then photo proof, points and rewards. See [PROMPTS.md](PROMPTS.md) for how it is built and what comes next.

React + Vite in `src/`, FastAPI + SQLite in `backend/`.

## Run it (Windows)

    npm install
    cd backend
    py -3.11 -m venv .venv
    .venv\Scripts\python.exe -m pip install -r requirements.txt
    cd ..
    npm run dev

Open http://localhost:5190. Run the backend tests with `npm run test:api`.

## Your data stays private

The code only has placeholder names (Person 1, Person 2). Use **Edit people** in the app to set real ones. Names and chores are saved in `backend/chores.db`, which git ignores, so they stay on your computer.
