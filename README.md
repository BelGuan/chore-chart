# Chore chart

A chore chart for a shared home: a weekly schedule, before and after photos as proof, points once an admin says yes, and rewards to spend them on. See [PROMPTS.md](PROMPTS.md) for how it is built and what comes next.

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

Pick your name and choose a PIN the first time. An admin can reset someone's PIN under **Edit people**. If the only admin forgets theirs, run `npm run reset-pin -- "Name"` on the computer that runs the site.

## Admins

Admins give chores to other people, approve photos and manage who is on the chart. Everyone else can only add chores for themselves, and can't change ones an admin gave them. The second person on the starter list is the first admin.

## Your data stays private

The code only has placeholder names (Person 1, Person 2). Use **Edit people** in the app to set real ones. Names and chores are saved in `backend/chores.db`, which git ignores, so they stay on your computer. Photos are saved in `backend/uploads`, also ignored by git, with their location data removed.
