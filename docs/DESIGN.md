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
