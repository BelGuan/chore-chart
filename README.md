# Chore chart

A chore chart for a shared home: a weekly schedule, before and after photos as proof, points once an approver says yes, and rewards to spend them on. See [PROMPTS.md](PROMPTS.md) for how it is built and what comes next.

React + Vite in `src/`, FastAPI + SQLite in `backend/`.

## Run it (Windows)

    npm install
    cd backend
    py -3.11 -m venv .venv
    .venv\Scripts\python.exe -m pip install -r requirements.txt
    cd ..
    npm run dev

Open http://localhost:5190. After changing backend code, stop it with Ctrl+C and run it again. Run the backend tests with `npm run test:api`.

## Signing in

Pick your name and choose a PIN the first time. An approver can reset someone's PIN under **Edit people**. If the only approver forgets theirs, run `npm run reset-pin -- "Name"` on the computer that runs the site.

## Your data stays private

The code only has placeholder names (Person 1, Person 2). Use **Edit people** in the app to set real ones. Names and chores are saved in `backend/chores.db`, which git ignores, so they stay on your computer. Photos are saved in `backend/uploads`, also ignored by git, with their location data removed.
