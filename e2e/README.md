# Automated browser test (P15)

`demo.spec.js` runs the demo script in a real browser with Playwright: Owner creates a user, receives stock, raises and receives a purchase order and changes a permission; the new user is forced to change a temporary password; the Mechanic hits the 403 page and a "not enough stock" 409; the Advisor books an appointment, checks the car in and takes payment; a bad token and an expired session return to login (and back to the same page); the Phase 1 screens (New job, Job board, Customers) still work.

Start from fresh demo data, with the API and the web app already running:
```powershell
# terminal 1 (server_phase2, venv active):   python seed.py --reset ; uvicorn main:app --reload
# terminal 2 (web):                           npm run dev
# terminal 3:
cd e2e
npm install
npx playwright install chromium
npm test
```
`python seed.py --reset` empties the database, so only use it on your development database.

`knowledge.spec.js` (phase 3A) uploads a manual in the Knowledge base screen, watches the three stages finish, checks that a duplicate and a damaged PDF are rejected with a reason, opens the chunk inspector, re-chunks with other settings, and checks that Advisor and Mechanic cannot see the screen. It uses `server_phase2/kb_samples/synthetic_owner_manual.pdf` and can be run repeatedly. `npm test` runs both files.
