# GarageDesk: Design Document

## 1. Quick research
**Status:** the three pain points below come from the project brief and are hypotheses until confirmed with a real person. Interview one car owner or garage worker (10 minutes) and fill the log.

| # | Pain point (hypothesis) | Who feels it | What the design does about it |
|---|---|---|---|
| P1 | "Is my car ready?" calls interrupt the advisor, who has to hunt for status | Meera, customers | Board search by registration/name/phone; status chip, due date and late badge on every card |
| P2 | Paper job cards get greasy or lost; no way to flag a part shortage | Imran | Phone-sized "My jobs" list with large buttons; "Flag part shortage" chip visible to everyone |
| P3 | The owner cannot see idle work, overdue jobs or unpaid bills | Ravi | Dashboard counts that link to filtered boards; overdue list sorted by days late |

**Interview questions:** What did you last wait for at a garage? How do you find out a car is ready? What gets lost? What would you change first?

| Interviewee (role) | Their words | Pain point | Changed in design? |
|---|---|---|---|
| | | | |

## 2. Personas
**Meera, service advisor (primary).** Works at a desk with a phone ringing. Goal: register a car in under a minute, give an estimate, bill. Frustrations: retyping customer details, hunting for status. Needs: one form, fast search, clear totals.

**Imran, mechanic.** Works on a phone with dirty hands. Goal: know which jobs are his and update progress in two taps. Frustrations: lost paper cards, no way to flag parts. Needs: big tap targets, only his jobs, no prices.

**Ravi, owner.** Glances at the day between tasks. Goal: spot problems early. Frustrations: no view of overdue jobs or unpaid bills. Needs: counts, an overdue list, and drill-down.

## 3. User flows
**Flow A: register a car and raise a job**
```mermaid
flowchart LR
A[Customer arrives] --> B[Customers: search phone or reg]
B -->|Found| C[New job form]
B -->|Not found| C
C --> D{Valid?}
D -->|No| E[Inline errors, focus first error] --> C
D -->|Yes| F[Success banner with job number]
F --> G[Job in Received on board]
G --> H[Open job, assign mechanic]
```
**Flow B: bill and close a job**
```mermaid
flowchart LR
A[Job in progress] --> B[Add service and part lines]
B --> C[Totals update live: subtotal, 18% GST, total]
C --> D[Move to Ready]
D --> E[Invoice: choose cash, UPI or card]
E --> F[Confirm payment] --> G[Job read-only, PAID stamp]
G --> H[Print invoice] --> I[Hand over to customer: Delivered]
```

## 4. Wireframes (low fidelity)
**Dashboard**
```
+--------+-----------------------------------------------+
| GD     | Today in the garage            Thursday 26 Nov |
| Dash   | [  6  Cars in garage ][2 Recv][3 Prog][2 Rdy]  |
| Board  | [1 Delivered][ 2 Unpaid ]                       |
| New    | Overdue jobs                                    |
| Cust   |  [KA01..] GD-1003 Sameer  In progress  Late 1d  |
| View as|  [KA03..] GD-1005 Arjun   In progress  Late 2d  |
+--------+-----------------------------------------------+
```
**Job board**
```
| Job board                                   [New job] |
| Search [____________] Status [v] Priority [v]         |
| Received     | In progress | Ready      | Delivered   |
| [plate][Urg] | [plate]     | [plate]    | [plate]     |
| GD-1001 ...  | GD-1003 ... | GD-1006 .. | GD-1007 ..  |
| [Start work] | [Back][Mark ready] | [Hand over] |     |
```
**New job**
```
| New job                                               |
| Name [______]   Mobile [______]                       |
| Registration [KA 01 AB 1234]   Year [____]            |
| Make [____]  Model [____]                             |
| Complaint [________________________]                  |
| Priority [Normal v]  Promised date [__/__/__]         |
| [Save job]                                            |
```
**Job detail + invoice**
```
| <- Job board  GD-1003 Nexon        [Back][Move to Ready] |
| [plate] [status] [priority] [late]  | Invoice     [PAID] |
| Customer, vehicle, complaint, due   | Subtotal   1,800   |
| Mechanic [v]  [Flag part shortage]  | GST 18%      324   |
| Estimate table  [Remove]            | Total      2,124   |
| Add [catalogue v] Qty [1] [Add line]| Method [v] [Record]|
|                                     | [Print invoice]    |
```
Phone (job detail): one column; estimate first, invoice below; mechanics see no invoice.

## 5. Style tokens (src/styles/tokens.css)
- **Colour:** ink #17212B, paper #F2F3F1, plate yellow #F5C518, ok #17694A, warn #7A4E00, late #A8211A, focus #1D4ED8.
- **Type:** Barlow Condensed (headings, plates, numbers) and IBM Plex Sans (body). Scale: 0.875, 1, 1.25, 1.75, 2.5 rem.
- **Spacing:** 8-pt scale (8, 16, 24, 32, 48). Radius 6 px.
- **Components:** Button (default, primary, danger, small), Field (label, input/select/textarea, hint, error), Plate, StatusChip, PriorityChip, LateBadge, Empty, ConfirmDialog.
- **Why a number plate?** Garage staff identify cars by registration, so the plate is the anchor of every card, row and heading.

## 6. State inventory
| Screen | Empty | Error | Success |
|---|---|---|---|
| Dashboard | "Nothing is overdue" | Unknown route: "Page not found" with link | Counts update after any action |
| New job | Blank form with hints | Banner plus inline messages; first invalid field gets focus | Banner with job number and link |
| Job board | Per-column "No jobs here" with next action; "No jobs match" for search | n/a (no network) | Card moves column instantly |
| Job detail | "No service or part lines yet"; "Nothing to bill yet" | "This job does not exist" with back link | "Paid, so this job is read-only"; PAID stamp |
| Customers | "No customer found" with link to raise a job | n/a | n/a |
| My jobs | "No jobs assigned to you" | n/a | n/a |

Destructive actions (remove line, reset data, record payment) use a confirmation dialog.

## 7. Accessibility pass
Contrast ratios computed from the token values (WCAG 2.x formula):

| Item | Colours | Ratio | Result |
|---|---|---|---|
| Body text | #17212B on #F2F3F1 | 14.6:1 | Pass (needs 4.5:1) |
| Body text on card | #17212B on #FFFFFF | 16.3:1 | Pass (needs 4.5:1) |
| Muted text on card | #505C68 on #FFFFFF | 6.8:1 | Pass (needs 4.5:1) |
| Muted text on page | #505C68 on #F2F3F1 | 6.1:1 | Pass (needs 4.5:1) |
| Muted text on board column | #505C68 on #E7EAEC | 5.7:1 | Pass (needs 4.5:1) |
| White on ink (sidebar, primary button) | #FFFFFF on #17212B | 16.3:1 | Pass (needs 4.5:1) |
| Sidebar link on ink | #E6EAEE on #17212B | 13.5:1 | Pass (needs 4.5:1) |
| Ink on plate yellow (active nav) | #17212B on #F5C518 | 10.0:1 | Pass (needs 4.5:1) |
| Late text on late tint | #A8211A on #FCE6E4 | 6.1:1 | Pass (needs 4.5:1) |
| Late text on white | #A8211A on #FFFFFF | 7.2:1 | Pass (needs 4.5:1) |
| OK text on OK tint | #17694A on #E3F3EB | 5.8:1 | Pass (needs 4.5:1) |
| Warn text on warn tint | #7A4E00 on #FFF1CC | 6.4:1 | Pass (needs 4.5:1) |
| Input border on white (non-text) | #6B7885 on #FFFFFF | 4.5:1 | Pass (needs 3.0:1) |
| Focus ring on white (non-text) | #1D4ED8 on #FFFFFF | 6.7:1 | Pass (needs 3.0:1) |

Other checks built into the code: every input has a visible `<label>`; errors are linked with `aria-describedby` and `aria-invalid`; visible 3 px focus ring; skip link; native `<dialog>` for focus trapping and Esc; status is never colour-only (text label plus ○ ◐ ● ✓ glyph, priority has a text chip); reduced-motion respected; tap targets 44 px on phones.
**Still to do by hand:** tab through each screen once and confirm order; zoom to 200%.

## 8. Quick usability test
**Setup:** one colleague, laptop, demo data freshly reset. Ask them to think aloud. Do not help.
- **Task A:** "A new customer, Anil (phone 9800000001), arrives with a Hyundai Creta KA 02 CD 5678 and a flat battery. Raise a job."
- **Task B:** "The Nexon job GD-1003 is finished. Bill it and record a UPI payment, then hand the car over."

| Task | Completed? | Time | Where they hesitated or erred | What I changed |
|---|---|---|---|---|
| A | | | | |
| B | | | | |

**Candidate decision to challenge at check-in:** "Hand over" is blocked until payment is recorded. Test whether advisors find this helpful or blocking (for example, credit customers).

## 9. Design decisions log
1. Job board is the hub; every job opens into detail plus invoice (matches the brief's screen map).
2. Invoice is derived (job plus lines) and totals live in selectors, so figures cannot drift.
3. Hand over requires payment, which targets the owner's unpaid-bills pain.
4. Mechanics see only their jobs and no prices, because their goal is progress, not billing.
5. Plain CSS tokens instead of Tailwind: one fewer build step in a four-day timebox. Native `<dialog>` instead of Radix.

## 10. Demo script (10 minutes)
1. Dashboard: counts and overdue list (30 s). 2. New job for a new customer and car (2 min). 3. Board: open the job, assign a mechanic (1 min). 4. Add service lines, watch GST and total (1.5 min). 5. Move to Ready, show Hand over is blocked, record payment, print (2 min). 6. Hand over; switch to Mechanic view (1 min). 7. Two minutes on one decision you changed after test feedback.


## 11. Vehicle diagnosis map and dark theme
**Vehicle diagnosis map.** A top-down car with 12 tappable spots (four tyres, engine, battery, brakes, cabin and AC, headlights, tail lights, exhaust, suspension). The advisor flags a part and picks the issue from a short list; the flags are stored on the job as `issues` and show as chips on the board card and in the mechanic's job detail. Why: it removes typing, avoids "front or rear?" mistakes, and tells the mechanic where to look (pain point P2). Each spot is keyboard-operable, has an aria-label stating its state, and the flagged state is shown by "!" plus a list entry, never colour alone.

**Dark theme.** A `data-theme="dark"` token block swaps colour variables only; no component changes. Contrast (computed):

| Item | Colours | Ratio | Result |
|---|---|---|---|
| Text on page | #E9EDF1 on #0E141A | 15.7:1 | Pass (needs 4.5:1) |
| Text on card | #E9EDF1 on #17212A | 13.9:1 | Pass (needs 4.5:1) |
| Muted text on card | #A9B4BF on #17212A | 7.7:1 | Pass (needs 4.5:1) |
| Muted text on board column | #A9B4BF on #121B23 | 8.3:1 | Pass (needs 4.5:1) |
| Primary button text | #17212B on #F5C518 | 10.0:1 | Pass (needs 4.5:1) |
| Late text on late tint | #FF9B93 on #3A1A18 | 7.7:1 | Pass (needs 4.5:1) |
| OK text on OK tint | #6FD6A4 on #12301F | 8.1:1 | Pass (needs 4.5:1) |
| Warn text on warn tint | #F2C45A on #3A2B08 | 8.4:1 | Pass (needs 4.5:1) |
| Input border on card (non-text) | #6B7885 on #17212A | 3.6:1 | Pass (needs 3.0:1) |
| Focus ring on card (non-text) | #8AB0FF on #17212A | 7.6:1 | Pass (needs 3.0:1) |
| Car outline on card (non-text) | #A9B4BF on #17212A | 7.7:1 | Pass (needs 3.0:1) |

**3D car (decorative layer with a 2D equivalent).** The diagnosis map has a 3D view built from primitive shapes (no model files) with react-three-fiber. It is lazy-loaded with `React.lazy`, so it adds no weight to the first load, renders on demand rather than continuously, caps pixel ratio at 1.5, and is wrapped in an error boundary that falls back to the flat SVG car. The canvas is `aria-hidden`; the same actions are available through a labelled button group and the issue list, so keyboard and screen-reader users lose nothing. The 3D layer only reads and writes the `issues` object, so swapping the data source for a backend later does not touch it. Justification for the extra dependency (three, @react-three/fiber, @react-three/drei): it makes the vehicle problem map spatial, and it is isolated in one file.

## 12. Polish pass
Dashboard: hero count with a segmented status bar (labels and counts beside it, so colour is never the only cue), KPI cards for Overdue, Unpaid (with rupee amount outstanding), Waiting for parts and Collected today, an overdue list, and a mechanic workload panel that shows who is idle. Job detail: a four-step progress stepper (done steps show a tick, current step is bold and marked `aria-current`). Toasts confirm moves, added and removed lines, payments and resets (`role="status"`, polite). Nav items have icons plus text; cards have soft shadows and 16 px radius. Motion is limited to short fades and respects `prefers-reduced-motion`.

## 13. Motion and transitions
Screen changes use the browser View Transitions API (a short fade-and-rise), and a job card morphs into the header of its detail page (shared `view-transition-name`). Moving a job between board columns animates the card to its new column. The theme switch reveals from the clicked button as an expanding circle. Dashboard numbers count up, the status bar grows, cards rise in with a short stagger, the PAID stamp slams in, and the current stepper step pulses. All motion is skipped when the user has reduced motion on, and browsers without View Transitions simply navigate instantly.

## 14. Command-centre dashboard
Top banner: cars in the garage (animated count), a segmented status bar with labelled legend, and three progress rings (bay utilisation, on-time jobs, billed amount collected). Below: KPI cards (overdue, unpaid with rupee amount, waiting for parts, collected today), then a **Service floor** of six bays, then the overdue list, a due-this-week chart and mechanic workload. **Note for reviewers:** bay assignment is a display derived from jobs in the In progress status (they fill bays 1 to 6 in order); real bay allocation and double-booking prevention is the Tier 3 feature F9 and is not built. Every chart value also appears as text (counts, labels, `aria-label`s), so nothing relies on colour or shape alone.

## 15. Decluttering the dashboard
Feedback during review: the dashboard showed too much at once. Change: the top of the page now holds only the banner (one big number, status bar, one plain-language "start with this job" line, a decorative scanning car) and four KPI cards. Detail moved behind three tabs: **Service floor** (default), **Overdue** (with a count badge), and **Insights** (rates, due-this-week chart, mechanic workload). Spacing was increased and each tab shows one idea. The tabs follow the ARIA tabs pattern (arrow keys move between tabs, selected state is announced).

## 16. Workshop scene (dashboard hero)
Feedback during review: a race-track animation had nothing to do with a garage, so it was replaced. The hero is now a workshop scene: a car on a hydraulic lift that gently rises and lowers, a wrench tightening a wheel nut with sparks, spinning gears, a pegboard of tools and a swinging work lamp. The car is the job in progress that is furthest behind schedule, and each problem flagged on that job (see the vehicle problem map) appears as a pulsing red marker on the car, with a caption listing the plate, job number and flagged parts in text. With no car in progress it shows "Lift free". It is plain SVG and CSS (no libraries or images). With reduced motion on, everything stops and the scene is static.

## 17. Real bays, drag and drop, undo and the invoice
- **Bay allocation.** Each job in progress holds one bay (1 to 6). Starting work assigns the first free bay, the job detail can move it to another free bay, and the reducer refuses to put two cars in one bay (no double-booking). Leaving In progress frees the bay. The Service floor now shows the real allocation, plus a "Waiting for a bay" queue with a Start work button.
- **Drag and drop.** Cards can be dragged between board columns; buttons remain for keyboard and touch users. The same rules apply to both: a car cannot be handed over until it is paid, only the advisor can hand over, and no job can start when all six bays are busy.
- **Undo and celebration.** Every move shows a toast with Undo (6 seconds). Handing a car over triggers a short confetti burst (skipped for reduced motion).
- **Invoice.** A letterhead, invoice number, bill-to and vehicle blocks, a line table and totals; printing shows only the invoice.
- **Empty states** have an illustration and a next action. **Phone layout:** a bottom tab bar replaces the sidebar, with role, theme and reset in a top strip. **Shortcuts:** `/` focuses search, `N` opens New job.
- **Tests:** `npm test` runs unit tests for GST and totals, overdue logic, bay allocation, customer reuse and payment.
**Not built (Tier 3):** parts stock with low-stock badges, the appointments day view, and the revenue chart.

## 18. The dashboard experience
Final pass on the dashboard. **Live feel:** a ticking clock with a pulsing Live dot. **Workshop scene:** previous and next buttons switch which in-progress car is on the lift (the most delayed first), the next car drives in, the lamp flickers on at load, and the scene tilts slightly with the mouse (off for reduced motion). **Floor plan:** each bay is a painted bay with a top-down car whose body colour shows priority (priority also appears as a text chip), yellow lines for busy bays, red for late, dashed for free. **Cards and tabs:** KPI cards carry icons and a cursor spotlight, and the tab selector slides between sections. All animation respects reduced motion, and every visual value has a text equivalent.

## 19. Phase 2: the API (supersedes the earlier "front end only" notes)
The brief grew a Python API, so GarageDesk is now `web/` (React) and `server/` (FastAPI). Earlier sections of this document describe the front-end-only version; its screens, states and design decisions still apply, but data now comes from the server.

**Architecture:** React (screens, forms, loading and error states) -> `fetch /api/*` -> FastAPI (routes, validation, totals, simulated delay) -> `store.py` (the only file that touches the in-memory lists, loaded from `seed.py`). No database, no files, one Uvicorn worker. Vite proxies `/api`, so there is no CORS setup.

**Endpoint contract**
| Method and path | Purpose | Codes |
|---|---|---|
| GET /api/jobs | List jobs with customer, vehicle, mechanic, lines and totals; `status` and `q` filters | 200, 422 |
| POST /api/jobs | Create a job with customer and vehicle inline; reuses a customer by phone and a vehicle by registration | 201, 422 |
| GET /api/jobs/:id | Job detail | 200, 404 |
| PATCH /api/jobs/:id | Change status, mechanic, priority, promised date (plus bay, partsWaiting, issues) | 200, 404, 409, 422 |
| POST /api/jobs/:id/lines | Add a catalogue line (price comes from the server catalogue) | 201, 404, 409, 422 |
| DELETE /api/jobs/:id/lines/:lineId | Remove a line | 200, 404, 409 |
| POST /api/jobs/:id/pay | Record payment; refused if already paid | 200, 409, 422 |
| GET /api/mechanics, /api/services | Lookups | 200 |
| GET /api/dashboard | Counts, overdue and unpaid jobs, outstanding, collected today, rates, due-by-day, workload | 200 |
| POST /api/reset | Restore the seed | 200 |
**Additions beyond the brief's list:** `GET /api/customers` (needed by the Customers screen, F8) and the extra PATCH fields `bay`, `partsWaiting` and `issues` (bay allocation, part shortage flag, vehicle problem map).

**Error shape:** every error is `{ "error": { "message": "...", "fields": { "registration": "..." } } }`. The New job form shows each field message inline, so server errors look the same as client-side ones.

**Rules enforced by the server (409):** no hand over before payment; no double payment; paid jobs are read-only (except moving status); a bay can hold one car; starting work needs a free bay.

**Totals on the server:** `totals.py` computes subtotal, 18% GST, total, days late, overdue and unpaid on every response. The front end only formats them.

**New states (loading, error, retry):** every screen that reads data shows a skeleton while loading and an error panel with **Try again** on failure. Buttons show "Saving..." or are disabled while a request runs, and server messages (for example "Record payment before handing the car over.") appear as toasts. A middleware adds 300 to 600 ms to every response and `FAIL_RATE=0.3` makes 30% of requests fail, so these states can be demonstrated for real.

**Tests:** `pytest` in `server/` runs 13 API tests (totals, validation shape, 404, 409 rules, bays, reset).

**Updated demo script addition:** restart the server to show that the data resets.

## 20. Backend concepts added in phase 2b
The brief says to keep the backend thin, so every addition stays inside its rules: no database, routes only call `store.py`, one process. Each concept has tests (`pytest`, 26 tests).

| Concept | What it does | Where |
|---|---|---|
| **Typed responses** | Every route declares a Pydantic `response_model`, so `/docs` shows the real shapes and every response is validated | `schemas.py`, routers |
| **Role-based access** | The client sends `X-Role`; the server returns **403** when a role may not do something (Owner is read-only, Mechanic cannot take payment or hand over). There is still no login, so this shows the idea, not real security | `deps.py` |
| **Optimistic concurrency** | Each job has a `version`. A write sends `If-Match: <version>`; if someone else changed the job first, the server returns **409** and the screen refetches | `store.py`, `api/client.js` |
| **Idempotency keys** | `Idempotency-Key` on create and pay: a retry returns the first result instead of creating a second job or refusing a second payment | `store.idempotent` |
| **Audit log** | Every change is recorded (who, what, when). `GET /api/jobs/:id/history` and `GET /api/activity` feed the Activity timeline and the dashboard feed | `store._log` |
| **Parts stock** | Part lines reduce stock; removing a line restocks; too many returns **409**; the dashboard shows Low and Out of stock badges | `store.add_line`, `/api/parts` |
| **Reports** | `GET /api/reports/revenue?days=7` feeds the revenue chart | `store.revenue` |
| **Paging, sorting, filters** | `/api/jobs` accepts `limit`, `offset`, `sort`, `order`, `priority`, `mechanicId`, `overdue`, `unpaid` and returns `X-Total-Count` | `routers/jobs.py` |
| **Tracing and health** | Every response has `X-Request-ID` and `X-Process-Time-Ms`; each request is logged; `GET /api/health` reports status | `main.py` |
| **Thread safety** | Requests run in threads, so every change to the data happens under one lock (a test creates 30 jobs at once and checks the numbers are unique) | `store.locked` |

**Added endpoints:** `/api/parts`, `/api/activity`, `/api/reports/revenue`, `/api/jobs/:id/history`, `/api/health`. The seed now has 10 jobs (two older paid jobs feed the revenue chart) and a parts stock table.

**What I would say if asked "why so much for a thin backend?":** the core contract from the brief is unchanged and passes its tests; the extras show the next layer of API design (permissions, concurrency, retries, observability) without breaking the no-database rule, and they are isolated enough to remove.

## 21. Accounts (checkpoint)
Login and signup with PBKDF2-hashed passwords, an httpOnly session cookie (nothing in browser storage), sessions held in server memory, lockout after 5 wrong passwords in 5 minutes, one message for wrong email and wrong password, an invite code for staff signup (Owner accounts cannot be self-registered), and 401/403 handled by the app (a session that ends returns you to login with a message). Roles now come from the account: Mechanics cannot see money screens (403) and the Owner is read-only. This stands in until the Phase 2 database and JWT version replaces it.

## 22. Phase 2: accounts, roles, inventory (UX decisions)

**Permission patterns (one rule everywhere).**
- *Hidden*: a control or menu item the role can never use (Mechanic never sees Users, Audit log, Add part, payment).
- *Disabled with a reason*: a control that is normally available but blocked right now or for this record ("You cannot deactivate your own account", "Only an advisor or owner can assign a mechanic").
- *403 page*: someone opens a URL they may not use. It names the missing permission and says who can grant it. It is never a blank page. The server also returns 403 for every one of these, so hiding is never the only check.
- *401*: the token is missing, expired or the account was switched off. The app clears the token, remembers the page, shows "Your session ended. Please log in again." and returns the person to that page after login.

**Navigation** is built from permission codes (`App.jsx` `NAV`), not role names. Owner: Dashboard, Job board, New job, Customers, Inventory, Users, Audit log. Advisor: the same without Users and Audit log. Mechanic: My jobs and Inventory (read only).

**Session flows.** Login shows one message for every failure ("Incorrect email or password."), so it never reveals whether an email exists. Five failures lock that email for five minutes. A temporary password (set by the Owner) forces a "Choose a new password" screen before anything else; the server enforces it too.

**Risky actions.** Deactivating a user and adjusting stock both go through a confirmation that states the result ("Battery will go from 5 to 4 pcs. Reason: …"). Adjustments need a reason and cannot go below zero. Deactivate and reactivate are the only removal; nobody is deleted.

**Inventory clarity.** Stock is always shown with its unit. The low-stock badge reads "Low · 2 pcs left, reorder at 3" and carries a ▼ glyph, "Out of stock" carries ✕, so neither relies on colour. Movement history shows signed change (+4, −1), the running balance, who and why, and uses words for the type (Received, Used on job GD-1006, Returned from job, Adjusted).

**State inventory additions.** 401 (session ended), 403 (no permission), 409 (not enough stock: "Only 2 pcs in stock for Battery 55Ah", shown under the quantity field and as a toast), plus loading, empty and error on every new list.

**Accessibility for the new screens.** Dialogs use the native `<dialog>`: focus moves into it and returns to the button that opened it. Tables have captions and `scope` headers. Tabs follow the ARIA tab pattern with arrow keys. Each form focuses its first invalid field. Password rules say "(met)" or "(not met)" in text. After login the focus lands on the page content (skip link available).

**Still to do by a person** (not something code can supply): the wireframe sketches for these screens, the two-person usability test (Owner creates a user and receives stock; Mechanic adds a part to a job), and a manual keyboard and screen-reader pass.

## 23. Phase 2 extras: orders, permissions, appointments, reports

**Purchase orders.** Draft → Ordered → Received (or Cancelled). A draft is raised from the Reorder list with the suggested quantities, one order per supplier. Receiving is per line and can be partial; each receipt goes through the same single stock function as every other change, so history and totals stay exact. A received or part-received order cannot be cancelled. Lines show "Ordered / Received" with a ✓ when complete (not colour alone).

**Editable permissions.** One matrix (permissions down, roles across) with a Save button per role. The change applies on the person's next request because permissions are read from the database on every request. The Owner role cannot lose "Manage users", so nobody can lock themselves out. Every change is written to the audit log as `+code` / `-code`.

**Appointments.** Day view with Book, Move, No-show, Cancel and Check in. At most six bookings can start in the same hour (one per bay); the server enforces it under a lock so two people booking the last slot cannot both succeed. Checking in creates the job card from the booking and links them; doing it twice is refused.

**Reports.** Paid jobs for the last 7, 30 or 90 days: revenue (with GST), average turnaround, top items and revenue by mechanic. Each table has a text value beside its bar, so the bar is never the only signal.

**Sorting and paging.** Parts, users, movements, audit and orders page on the server. Parts and users sort by clicking a column header (`aria-sort` says which column and which way); the job board has a Sort by control.

**Session return.** If a request gets a 401 (or the saved token is rejected on load), the app remembers the page, shows "Your session ended. Please log in again." and returns there after login. This is covered by the browser test.


## 24. Phase 3A: knowledge base, ingestion and chunking
**Tables.** `documents` (one uploaded PDF: metadata, `allowed_roles`, `sha256`, status, soft-delete `deleted_at`), `ingestion_jobs` (one row per stage per run: parse, clean, chunk, with status, error text and numbers in JSONB) and `chunks` (text, page range, section path, token count, the strategy, size and overlap that made it, and an empty `vector(1024)` column for week 2). A partial unique index on `sha256 WHERE deleted_at IS NULL` rejects a duplicate even when two uploads race, and still lets a deleted file come back.

**Pipeline.** Upload saves the file to `KB_STORAGE_DIR` while hashing it (PDF header check, size limit enforced while reading, nothing left behind on rejection), registers the document and its three pending jobs, and starts a background task. Each stage is committed as it starts and ends, so the screen can poll and show live progress. A bad file is a failed job with a readable error and the later stages "skipped"; the task never raises into the API. A new run (different parser, strategy, size or overlap) makes a new set of jobs and replaces the chunks, so the history of runs stays in `ingestion_jobs`.

**Cleaning.** Running headers and footers are found by looking at the first and last three lines of every page, ignoring digits, and removing lines that repeat on at least 40% of the pages (and 3 or more pages). Bare page numbers are removed. A hyphen at the end of a line is joined with the next line only when the next piece starts in lower case. Wrapped lines inside a paragraph are joined back into one line.

**Chunkers.** All three take the same cleaned pages and return chunks with page range, section path and token count.
- *Fixed:* a sliding window of N tokens, stepping N minus the overlap.
- *Recursive:* cut on blank line, then line, then sentence, then word until each piece fits, then pack pieces up to N tokens; the overlap repeats the end of the previous chunk, cut at a sentence or line break.
- *Structure-aware:* find headings, then group text into units (heading, steps, warning, table, text). A warning or table is glued to the procedure before it, a heading to its first paragraph, "Follow these steps:" to the steps. Groups are packed up to N tokens and a new section closes a chunk that is already half full. A group bigger than N is cut with the recursive splitter.

**What I know is weak.** Headings are found by rules on plain text, so unusual manuals need the rules tuned. Token counts are approximate. Tables stay as text lines. Scanned pages fail with a message. These are listed in `docs/phase3a/README.md` so they can be explained at the review.
