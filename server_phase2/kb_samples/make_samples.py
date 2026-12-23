"""Makes SYNTHETIC sample PDFs for testing the pipeline. They are made up (not real car data) and every page says so.
Run:  python kb_samples/make_samples.py          -> writes kb_samples/*.pdf
Use your REAL manuals for the actual assignment; these exist so the tests and the first run work without any download."""
import random
import sys
import textwrap
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

W, H = A4
LEFT, RIGHT, TOP, BOTTOM = 56, W - 56, H - 84, 70

TOPICS = [
    ("ENGINE OIL", "Engine oil", "The engine needs clean oil of the correct grade to protect moving parts from wear and heat. Check the level on level ground when the engine has been off for at least five minutes, and top up only with the oil grade listed in the specification table."),
    ("COOLANT", "Coolant", "Coolant keeps the engine at a steady temperature and protects it from freezing and corrosion. The level must stay between the MIN and MAX marks on the reservoir when the engine is cold."),
    ("TYRES", "Tyre pressure and rotation", "Correct tyre pressure improves grip, fuel economy and tyre life. Check all four tyres and the spare once a month and before a long journey, when the tyres are cold."),
    ("BRAKES", "Brake fluid and pads", "The brake system uses hydraulic fluid that absorbs moisture over time. Have the fluid tested every two years and replaced when the workshop advises. Worn pads make a squealing noise and increase stopping distance."),
    ("BATTERY", "Battery care", "A weak battery is the most common reason a car will not start. Keep the terminals clean and tight, and have the battery tested before the cold season or after the vehicle has stood unused for several weeks."),
    ("WIPERS", "Wiper blades", "Wiper blades should clear the glass in one smooth pass. Replace blades that streak, chatter or leave unwiped areas, and keep the washer reservoir filled."),
    ("LIGHTS", "Lamps and bulbs", "All exterior lamps must work before driving. Check headlamps, indicators, brake lamps and the number plate lamp regularly, and replace a failed bulb with one of the same rating."),
    ("FUSES", "Fuses", "Each electrical circuit is protected by a fuse. A blown fuse has a broken wire inside. Never replace a fuse with a higher rated one, because the wiring could overheat."),
    ("AIR FILTER", "Air filter", "A clogged air filter reduces power and raises fuel use. Inspect it at every service and replace it when dirty. In dusty conditions replace it sooner than the schedule says."),
    ("CLUTCH", "Clutch and gearbox", "The clutch pedal should move smoothly and engage near the middle of its travel. A slipping or juddering clutch needs inspection by an authorised workshop."),
    ("JUMP START", "Jump starting", "If the battery is flat, the engine can be started from another vehicle's battery using jumper cables. Follow the order of connection exactly to avoid sparks near the battery."),
    ("SERVICE", "Service schedule", "Regular servicing keeps the vehicle safe and the warranty valid. The intervals below apply to normal use; severe use such as heavy traffic or dusty roads needs more frequent service."),
]
STEPS = {
    "ENGINE OIL": ["Park on level ground and switch the engine off.", "Wait five minutes, then pull out the dipstick and wipe it clean.", "Push the dipstick fully in, pull it out again and read the level.", "If the level is below the lower mark, add oil a little at a time through the filler cap.", "Recheck the level and refit the filler cap firmly."],
    "COOLANT": ["Make sure the engine is completely cold.", "Look at the coolant level in the reservoir against the MIN and MAX marks.", "If low, unscrew the reservoir cap slowly and add the specified coolant.", "Refit the cap until it clicks and check for leaks under the vehicle."],
    "TYRES": ["Remove the valve cap from the tyre.", "Press the pressure gauge firmly onto the valve and read the pressure.", "Compare it with the value on the tyre placard and the table below.", "Add or release air until the pressure matches, then refit the cap.", "Repeat for every tyre including the spare."],
}
WARNINGS = {
    "ENGINE OIL": "WARNING: Hot oil and engine parts can burn you. Never remove the filler cap while the engine is running.",
    "COOLANT": "WARNING: Never open the radiator or reservoir cap when the engine is hot. Scalding coolant can spray out under pressure.",
    "TYRES": "CAUTION: Do not exceed the maximum pressure printed on the tyre sidewall.",
    "BRAKES": "WARNING: Brake fluid damages paint and is harmful if swallowed. Wipe spills at once.",
    "BATTERY": "WARNING: Batteries give off explosive gas. Keep flames and sparks away.",
    "JUMP START": "WARNING: Connect the last negative clamp to bare metal on the engine, not to the flat battery.",
}
TABLES = {
    "ENGINE OIL": [("Engine oil grade", "0W-20"), ("Capacity with filter", "3.4 L"), ("Change interval", "10000 km"), ("Top-up between marks", "0.9 L")],
    "COOLANT": [("Coolant type", "Long life 50:50"), ("System capacity", "5.8 L"), ("Replace after", "40000 km")],
    "TYRES": [("Front pressure", "32 psi"), ("Rear pressure", "30 psi"), ("Spare pressure", "42 psi"), ("Rotation interval", "10000 km")],
    "BATTERY": [("Battery rating", "12 V 45 Ah"), ("Test interval", "6 months")],
    "FUSES": [("Fuse F1 horn", "10 A"), ("Fuse F2 wipers", "20 A"), ("Fuse F3 fuel pump", "15 A")],
    "SERVICE": [("First service", "1000 km"), ("Second service", "5000 km"), ("Regular service", "10000 km")],
}


class Writer:
    """A very small page layout engine so the PDFs have real running headers, footers, wrapped text and hyphenated line breaks."""

    def __init__(self, path: Path, title: str, label: str, hyphenate: bool = True):
        self.c = canvas.Canvas(str(path), pagesize=A4)
        self.title, self.label, self.hyphenate = title, label, hyphenate
        self.page, self.y = 0, 0
        self.new_page()

    def new_page(self):
        if self.page:
            self.footer()
            self.c.showPage()
        self.page += 1
        self.c.setFont("Helvetica", 8)
        self.c.drawString(LEFT, H - 40, f"{self.title}   |   {self.label}")
        self.c.line(LEFT, H - 46, RIGHT, H - 46)
        self.y = TOP

    def footer(self):
        self.c.setFont("Helvetica", 8)
        self.c.line(LEFT, 52, RIGHT, 52)
        self.c.drawString(LEFT, 40, "SYNTHETIC SAMPLE - not real data")
        self.c.drawRightString(RIGHT, 40, f"Page {self.page}")

    def need(self, h):
        if self.y - h < BOTTOM:
            self.new_page()

    def line(self, text, font="Helvetica", size=10, dx=0, gap=14):
        self.need(gap)
        self.c.setFont(font, size)
        self.c.drawString(LEFT + dx, self.y, text)
        self.y -= gap

    def para(self, text, dx=0, width=88):
        lines = textwrap.wrap(text, width=width - dx // 6)
        if self.hyphenate:
            lines = self._hyphenate(lines)
        for l in lines:
            self.line(l, dx=dx)
        self.y -= 4

    @staticmethod
    def _hyphenate(lines):
        """Break one long word per paragraph across two lines with a hyphen, the way real printed manuals do."""
        out = list(lines)
        for i in range(len(out) - 1):
            nxt = out[i + 1].split(" ", 1)
            if len(nxt[0]) >= 9 and nxt[0].isalpha() and len(out[i]) < 80:
                cut = len(nxt[0]) // 2
                out[i] = out[i] + " " + nxt[0][:cut] + "-"
                out[i + 1] = nxt[0][cut:] + (" " + nxt[1] if len(nxt) > 1 else "")
                break
        return out

    def heading(self, text, size=14):
        self.need(40)
        self.y -= 8
        self.line(text, "Helvetica-Bold", size, gap=20)

    def box(self, text):
        lines = textwrap.wrap(text, width=82)
        self.need(14 * len(lines) + 12)
        top = self.y + 8
        for l in lines:
            self.line(l, "Helvetica-Bold", 9, dx=8, gap=13)
        self.c.rect(LEFT, self.y + 4, RIGHT - LEFT, top - self.y, stroke=1, fill=0)
        self.y -= 8

    def table(self, rows):
        self.need(15 * len(rows) + 8)
        for a, b in rows:
            self.c.setFont("Helvetica", 10)
            self.c.drawString(LEFT + 6, self.y, a)
            self.c.drawString(LEFT + 260, self.y, b)
            self.y -= 15
        self.y -= 6

    def save(self):
        self.footer()
        self.c.save()


def owner_manual(path: Path, make="Sample", model="Demo Hatch", pages_target=0):
    w = Writer(path, f"{make} {model} Owner's Manual", "SYNTHETIC", hyphenate=True)
    rng = random.Random(7)
    n = 0
    while True:
        for caps, title, intro in TOPICS:
            n += 1
            w.heading(f"{n} {caps}", 16) if n <= len(TOPICS) else w.heading(f"{(n - 1) % len(TOPICS) + 1} {caps} (continued {n // len(TOPICS)})", 16)
            w.heading(f"{(n - 1) % len(TOPICS) + 1}.1 {title}", 12)
            w.para(intro)
            if caps in STEPS:
                w.para("Follow these steps:")
                for i, s in enumerate(STEPS[caps], 1):
                    w.para(f"{i}. {s}", dx=12)
                    if caps in WARNINGS and i == 2:
                        w.box(WARNINGS[caps])
            elif caps in WARNINGS:
                w.box(WARNINGS[caps])
            if caps in TABLES:
                w.heading(f"{(n - 1) % len(TOPICS) + 1}.2 Specifications", 12)
                w.table(TABLES[caps])
            w.para("If you are unsure about any of these checks, ask an authorised workshop to carry them out for you. " + rng.choice(["Keep records of every service.", "Genuine parts are recommended.", "Never work under a vehicle supported only by a jack."]))
        if w.page >= pages_target:
            break
    w.save()


def policy(path: Path, title: str, clauses: list[tuple[str, str]]):
    w = Writer(path, title, "SYNTHETIC - made up for testing")
    for i, (h, body) in enumerate(clauses, 1):
        w.heading(f"{i} {h.upper()}", 14)
        w.para(body)
        w.para(f"{i}.1 Applies to all branches unless the Owner says otherwise in writing.")
    w.save()


WARRANTY = [("Coverage", "This synthetic warranty covers defects in materials and workmanship on parts supplied and fitted by the garage for 12 months or 10000 km, whichever comes first."),
            ("Exclusions", "The warranty does not cover wear items such as brake pads and wiper blades, damage from accidents, or faults caused by parts the customer supplied."),
            ("How to claim", "The customer must bring the vehicle and the original invoice to the workshop. An advisor records the claim on the job card and a mechanic inspects the part."),
            ("Approval", "Claims above 5000 rupees must be approved by the Owner before any work starts.")]
INTERNAL = [("Discounts", "Advisors may give up to 5 percent discount on labour. Anything higher needs the Owner's approval and a note on the job card."),
            ("Parts pricing", "Parts are sold at the listed selling price. The purchase cost is confidential and must never be shared with customers."),
            ("Staff leave", "Mechanics must give one week's notice for planned leave. The Owner sets the roster each Friday."),
            ("Confidential salaries", "Salary bands are confidential to the Owner. Advisors and mechanics must not discuss or request them.")]

if __name__ == "__main__":
    out = Path(__file__).parent
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 24
    owner_manual(out / "synthetic_owner_manual.pdf", pages_target=n)
    owner_manual(out / "synthetic_service_manual.pdf", make="Sample", model="Demo Sedan", pages_target=n)
    policy(out / "synthetic_warranty_policy.pdf", "Garage Warranty Policy", WARRANTY)
    policy(out / "synthetic_internal_policy.pdf", "Garage Internal Policy", INTERNAL)
    print("Wrote 4 synthetic PDFs to", out)
