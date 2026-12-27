# Prompts

How this site is built, one step at a time. Each step is reviewed before it is pushed.

## The idea

> Make a website for chores in a shared home, to motivate people to do them. Make a schedule, let people upload photos as proof of what they cleaned and the result, and give them points they can redeem for rewards from someone else in the home, like a meal. Check in after each main step.

The prompts below split that into steps. Each one could be pasted on its own to build that step.

## 1. Schedule (built)

> Build a chore chart website with React + Vite and a FastAPI + SQLite backend. A chore has a name, points, the weekdays it repeats on, and a person (or anyone). Show today's chores and a Monday to Sunday grid. Let me add, edit and delete chores and people. It should look like a paper chart on a fridge door, with one magnet colour per person, and work on a phone. Add a starter week and backend tests. Use placeholder names in the code; real names stay in the local database.

Where to look: `backend/app/models.py` (what is stored), `backend/app/main.py` (the API), `src/App.jsx` (the page).

## 2. Photo proof (built)

> When I tap a chore that is due today, let me take or upload a "before" photo and an "after" photo, then send it in. Shrink photos on the phone and strip their location data before uploading. Mark the chore as waiting for approval on the chart. Save the before photo on its own, because the cleaning happens in between. Keep photos out of git.

Where to look: `src/ProofDialog.jsx` (the photo screen), `src/shrink.js` (makes photos small on the phone), `backend/app/photos.py` (saves them), and the "photo proof" part of `backend/app/main.py`.

## 3. Approval and points (built)

> Give each person a PIN. An approver sees the before and after photos side by side and approves them or sends them back with a note. Points are added only on approval, and nobody can approve their own chores. Show each balance and a history. Nothing on the site is visible without signing in, except the names on the sign-in page. Store PINs scrambled and lock a name after 5 wrong tries.

Where to look: `backend/app/auth.py` (PINs and signing in), the "approval" part of `backend/app/main.py`, `src/SignIn.jsx`, `src/ProofDialog.jsx` and `src/Points.jsx`. `backend/app/upgrade.py` adds the new columns to a database made in an earlier step.

## 4. Rewards (built)

> Let people offer rewards with a point price, such as buying a meal. Others can redeem one if they have enough points. The person offering it sees what they owe and marks it as given. Take the points when it is redeemed, and return them if the giver cancels. Nobody can redeem their own reward, and tapping twice must not spend twice. Show rewards in the points history.

Where to look: the "rewards" part of `backend/app/main.py`, `src/Rewards.jsx` (the coupons) and `src/OwedNotes.jsx` (who owes what).

## 4b. Prize ideas (built)

> Add a default list of prize ideas with prices that suit the starter week. Nobody owes an idea until they offer it, which turns it into their reward. Anyone can add, edit or delete ideas, clear the whole list, or bring the starter ideas back. Let each person clear all their own rewards too.

Where to look: `IDEAS` in `backend/app/seed.py` (the starter list), the "ideas" part of `backend/app/main.py`, and `src/Ideas.jsx`.

## 4c. Admins (built)

> Add an admin role. Only admins can give chores to other people, approve photos, and add, remove or promote people. Everyone else can add chores for themselves, but can't edit or delete a chore an admin gave them. There must always be at least one admin.

Where to look: `check_can_change` and `write_chore` in `backend/app/main.py`, and `backend/tests/test_admin.py`, which lists every rule.

## 4d. Simpler screens (built)

> Make the site as simple as possible to use. Split it into three screens. "My chores" shows only what I need to do today, with one clear button per chore. "This week" shows everyone's calendar, one block per person, even if they have no chores, and each block has its own "Add a chore for ..." button so it is always clear who gets it. "Rewards" separates what I can buy from what I give. Explain how it works to new people in four short steps.

Where to look: `src/App.jsx` (the three screens), `src/MyChores.jsx`, `src/WeekChart.jsx`, `src/Rewards.jsx`.

## 4e. One photo, admin-only chores (built)

> Drop the "before" photo. Finishing a chore takes one photo of the result, then "Send it in". Only admins can add, change or delete chores, including their own and other people's. Everyone still sees everyone's week.

Where to look: `src/ProofDialog.jsx`, the "chores" part of `backend/app/main.py`, and `backend/tests/test_admin.py`.

## 4f. Every 2 weeks and every month (built)

> Let chores repeat every 2 weeks or every month too, for bigger tasks. Pick the first date and it repeats from there. A monthly chore on the 31st uses the last day of shorter months. Weekly chores must be done on their day, but bigger ones stay on "My chores" for 6 more days, marked with the day they were due. On the calendar, say when a chore is next due if it isn't this week.

Where to look: `backend/app/schedule.py` (which days a chore is due), `backend/tests/test_schedule.py`, and `src/ChoreDialog.jsx` (the form).

## 5. Get ready to go online (built)

> Get the site ready to go online for free. Add a household code that must be entered once per device before any names are shown. Store the data and photos in a private Postgres database when online, and keep using the local file on this computer. Never put the code or any keys in git.

Where to look: `backend/app/household.py` (the code), `backend/app/db.py` (local file or Postgres), `backend/app/move_online.py` (copies your chart over), `Dockerfile` and `render.yaml` (hosting).

## 6. Go online (next)

> Walk me through creating the database and the hosting accounts, move my chart over, and check from a phone that it works and that strangers only see the household code page.
