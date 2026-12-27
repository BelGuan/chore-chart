# Chore chart

A chore chart for a shared home: a schedule that repeats every week, every 2 weeks or every month, a photo of the result as proof, points once an admin says yes, and rewards to spend them on. See [PROMPTS.md](PROMPTS.md) for how it is built and what comes next.

React + Vite in `src/`, FastAPI in `backend/`. Data is kept in SQLite on your computer, or Postgres online.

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

Only admins can add, change or delete chores, approve photos and manage who is on the chart. The second person on the starter list is the first admin.

## Your data stays private

The code only has placeholder names (Person 1, Person 2). Use **Edit people** in the app to set real ones. Names and chores are saved in `backend/chores.db`, which git ignores, so they stay on your computer. Photos are kept there too, with their location data removed.

## Put it online

The site runs on [Render](https://render.com) and its data lives in a [Supabase](https://supabase.com) Postgres database. Both have free plans.

1. In Supabase, make a project. Choose a database password with only letters and numbers.
2. Press **Connect** and copy the **Session pooler** address. Render can't reach the direct one. Put your password where it says `[YOUR-PASSWORD]`.
3. To bring your chart along, run `npm run move-online` and paste the address. Do this before step 4, because the online database has to be empty.
4. In Render, choose **New > Blueprint** and pick this repository. It asks for two values: `DATABASE_URL` (the address) and `HOUSEHOLD_CODE` (at least 10 characters).

Everyone types the household code once on each device before they see any names. Capitals and spaces don't matter. To lock every device out, for example after someone moves out, change the code in Render.

Never put the address or the code in a file in this repository.

To run the tests on Postgres, set `TEST_DATABASE_URL` to an empty database. The tests delete everything in it.
