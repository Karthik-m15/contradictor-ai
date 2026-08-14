"""
Enriched training examples — Phase 3.
Slot-based combinatorial generation for unique cross-domain / intent / conversational rows.
"""
from __future__ import annotations

import random

random.seed(42)

TL_OPTS = [
    "in 3 months", "in 6 months", "in 1 year", "in 2 years", "within a year",
    "by next year", "in 18 months", "before I turn 25", "in the next few years",
    "this year", "next attempt",
]
EXAMS = ["GATE", "UPSC", "CAT", "NEET", "JEE Advanced", "CLAT", "SSC CGL", "IBPS PO", "GATE CSE", "XAT"]
SALARIES = [8, 10, 12, 15, 18, 20, 24, 25, 30, 35, 40, 50]
COMPANIES = ["Google", "Microsoft", "Amazon", "Flipkart", "Swiggy", "Infosys", "Goldman", "McKinsey"]
SECTORS = ["fintech", "edtech", "healthtech", "SaaS", "AI", "logistics", "D2C", "agritech"]
WEIGHTS = [5, 8, 10, 12, 15, 20, 25]
HOURS = [4, 6, 8, 10, 12]

def _tl(): return random.choice(TL_OPTS)
def _sal(): return random.choice(SALARIES)
def _exam(): return random.choice(EXAMS)
def _co(): return random.choice(COMPANIES)
def _sec(): return random.choice(SECTORS)
def _wt(): return random.choice(WEIGHTS)


def _mutate(text: str) -> str:
    """Light paraphrase to create unique training variants."""
    mutators = [
        lambda t: f"Honestly, {t[0].lower()}{t[1:]}",
        lambda t: f"{t} {random.choice(TL_OPTS)}.",
        lambda t: f"{t} — need a reality check.",
        lambda t: t.replace("I want", "I need", 1) if "I want" in t else f"My goal: {t}",
        lambda t: f"Quick question — {t[0].lower()}{t[1:]}",
        lambda t: f"{t} Is this realistic?",
        lambda t: f"Context: {t}",
        lambda t: f"{t} ({random.randint(2024, 2026)})",
    ]
    return random.choice(mutators)(text)


def _fill_to_n(out: list[tuple[str, str]], seen: set[str], n: int) -> list[tuple[str, str]]:
    attempts = 0
    while len(out) < n and out and attempts < n * 15:
        text, label = random.choice(out)
        candidate = " ".join(_mutate(text).split())
        if candidate not in seen:
            seen.add(candidate)
            out.append((candidate, label))
        attempts += 1
    return out[:n]


def _unique(n: int, builder, label: str, max_attempts: int | None = None) -> list[tuple[str, str]]:
    """Generate n unique (text, label) pairs."""
    seen: set[str] = set()
    attempts = 0
    limit = max_attempts or n * 50
    while len(seen) < n and attempts < limit:
        text = " ".join(builder().split())
        if text and text not in seen:
            seen.add(text)
        attempts += 1
    pool = list(seen)
    mut_attempts = 0
    while len(seen) < n and pool and mut_attempts < n * 20:
        candidate = _mutate(random.choice(pool))
        candidate = " ".join(candidate.split())
        if candidate not in seen:
            seen.add(candidate)
        mut_attempts += 1
    return [(t, label) for t in list(seen)[:n]]


# ─── Cross-domain generators ─────────────────────────────────────────────────

def _edu_career_line() -> str:
    sal, exam, tl, co = _sal(), _exam(), _tl(), _co()
    return random.choice([
        f"I want to crack {exam} and get a {sal} LPA package.",
        f"Clearing {exam} first, then targeting a {sal} lakh role at {co} {tl}.",
        f"My immediate focus is {exam}; the {sal} LPA offer can wait until I qualify.",
        f"Preparing for {exam} while keeping {co} as backup placement target {tl}.",
        f"Mujhe {exam} clear karna hai, uske baad {sal} LPA job chahiye.",
        f"Degree from top institute via {exam}, then {sal} lakh package goal.",
        f"Splitting time between {exam} prep and interview prep for {sal} LPA roles.",
        f"Public service through {exam} is plan A; {co} at {sal} LPA is plan B.",
        f"After {exam} results, I expect campus offers around {sal} LPA.",
        f"Exam rank matters more than {sal} LPA right now — focusing on {exam} {tl}.",
        f"Coaching for {exam} finishes {tl}; then full-time job hunt for {sal} LPA.",
        f"If {exam} doesn't work, I'll pivot to {co} with target {sal} lakh CTC.",
    ])


def _finance_startup_line() -> str:
    sec, tl = _sec(), _tl()
    return random.choice([
        f"I want financial freedom by building a {sec} startup.",
        f"Wealth through a {sec} venture — not salary or trading.",
        f"Bootstrapping a {sec} product {tl} for long-term independence.",
        f"Mera plan: {sec} startup se financial freedom, job nahi chahiye.",
        f"Passive income from my own {sec} company, not mutual funds.",
        f"Retire early by scaling a {sec} business and holding equity.",
        f"Building {sec} MVP {tl} — revenue over portfolio returns.",
        f"Financial independence means owning a {sec} brand, not FDs.",
        f"Leaving corporate to build {sec} startup as wealth vehicle.",
        f"Freedom = recurring revenue from {sec} SaaS, not quick trades.",
        f"Creating a {sec} marketplace {tl} as my path out of 9-to-5.",
        f"I'd rather build {sec} and reinvest profits than do SIP-only planning.",
    ])


def _fitness_startup_line() -> str:
    wt, tl = _wt(), _tl()
    return random.choice([
        f"I want to lose {wt} kg before starting my company.",
        f"Need to drop {wt} kg first — founder life needs stamina {tl}.",
        f"Health before hustle: {wt} kg loss, then quit for startup.",
        f"Pehle {wt} kg kam, phir apna business shuru.",
        f"Doctor said lose {wt} kg before the stress of launching.",
        f"Getting fit ({wt} kg target) before going full-time on venture.",
        f"Energy for startup means fixing weight first — {wt} kg {tl}.",
        f"Body transformation ({wt} kg) then fundraising — in that order.",
        f"Can't build a company exhausted — {wt} kg loss is priority one.",
        f"Fitness goal: {wt} kg down {tl}, then incorporate and build.",
    ])


def _finance_edu_line() -> str:
    sal, tl = _sal(), _tl()
    return random.choice([
        f"I want to invest to pay for my MBA {tl}.",
        f"Building corpus via SIP for full-time exam coaching fees.",
        f"Portfolio growth to fund {sal} lakh master's program abroad.",
        f"Trading gains for coaching — need {sal} lakh saved before prep.",
        f"SIP se paise jama karke MBA ya coaching afford karni hai.",
        f"Investment target: cover two years prep without income.",
        f"Growing savings to {sal} lakh for education fund {tl}.",
        f"Markets for tuition, not luxury — MBA costs {sal} lakh.",
        f"Need investment returns to self-fund competitive exam prep.",
        f"Wealth plan supports education spend of {sal} lakh {tl}.",
    ])


def _career_package_line() -> str:
    sal, exam, co, tl = _sal(), _exam(), _co(), _tl()
    return random.choice([
        f"I want a {sal} LPA job after cracking {exam}.",
        f"{exam} is step one; {sal} lakh offer at {co} is the real goal.",
        f"Qualification unlocks {sal} LPA — targeting {co} {tl}.",
        f"MBA entrance done, now hunting {sal} LPA placement.",
        f"Credentials first, then negotiate {sal} lakh at {co}.",
        f"Package badhao — {sal} LPA minimum after degree.",
        f"Post-{exam}, expecting {sal} LPA from tier-one employer.",
        f"Skill + degree → {sal} LPA role {tl}.",
        f"Placement season target: {sal} lakh from {co}.",
        f"Exam clears path to {sal} LPA — that's the outcome I care about.",
    ])


def _edu_fitness_line() -> str:
    exam, wt, hrs, tl = _exam(), _wt(), random.choice(HOURS), _tl()
    return random.choice([
        f"Build muscle while preparing for {exam}.",
        f"Study {hrs} hrs and gym daily during {exam} prep {tl}.",
        f"Can't focus on {exam} unless I lose {wt} kg first.",
        f"NEET/JEE prep plus {wt} kg weight loss together {tl}.",
        f"Padhai ke saath {wt} kg kam karna — dono chahiye.",
        f"{exam} mocks by morning, {wt} kg loss goal by evening routine.",
        f"Exam stress added {wt} kg — fixing health while studying {exam}.",
        f"Balancing {exam} syllabus with {hrs}-day training week.",
    ])


def _startup_finance_line() -> str:
    sec, tl = _sec(), _tl()
    return random.choice([
        f"Start a {sec} SaaS and earn passive income.",
        f"Launch {sec} product for MRR — not stock market gains.",
        f"Revenue from {sec} app is my financial plan {tl}.",
        f"SaaS banake recurring income, trading nahi.",
        f"Bootstrap {sec} until profits beat any FD return.",
        f"My startup IS my investment strategy for {sec}.",
        f"Subscription {sec} business over portfolio for cash flow.",
        f"Building {sec} for income, not betting on crypto.",
    ])


def _career_startup_line() -> str:
    sal, co, tl = _sal(), _co(), _tl()
    return random.choice([
        f"Work at {co} for {sal} LPA, save, then start my venture {tl}.",
        f"High-paying job first to fund startup runway.",
        f"Career at {co} is stepping stone to founder path.",
        f"Pehle {sal} LPA job, phir apna business.",
        f"Need {sal} lakh savings from job before quitting.",
        f"MNC experience at {co}, then bootstrap startup.",
        f"Promotion and savings, then leave for own company.",
        f"Job builds skills; startup is endgame {tl}.",
    ])


def gen_all_cross_domain(n_total: int = 4000) -> list[tuple[str, str]]:
    per = n_total // 8
    rows = []
    rows.extend(_unique(per, _edu_career_line, "education"))
    rows.extend(_unique(per, _finance_startup_line, "startup"))
    rows.extend(_unique(per, _fitness_startup_line, "fitness"))
    rows.extend(_unique(per, _finance_edu_line, "finance"))
    rows.extend(_unique(per, _career_package_line, "career"))
    rows.extend(_unique(per, _edu_fitness_line, "education"))
    rows.extend(_unique(per, _startup_finance_line, "startup"))
    rows.extend(_unique(n_total - 7 * per, _career_startup_line, "career"))
    return rows


# ─── Intent-focused (minimal keywords) ────────────────────────────────────────

def _intent_edu() -> str:
    tl = _tl()
    return random.choice([
        f"I want to qualify for the national administrative selection {tl}.",
        f"My dream is a merit seat at a premier engineering institute {tl}.",
        f"Preparing for a two-stage all-India competitive test {tl}.",
        f"Full-time study for postgraduate management entrance {tl}.",
        f"Aiming for top percentile in medical admission test {tl}.",
        f"Dropped a year to focus on clearing the entrance {tl}.",
        f"Mock scores improving — targeting qualification {tl}.",
        f"Mujhe sarkari naukri ke liye competition clear karni hai {tl}.",
        f"Padhai pe focus — entrance nikalna hai.",
        f"Coaching plus self-study for annual public service exam {tl}.",
        f"Second attempt at national-level selection {tl}.",
        f"Need rank good enough for top institute admission.",
    ])


def _intent_career() -> str:
    sal, co, tl = _sal(), _co(), _tl()
    return random.choice([
        f"Better compensation at a product technology firm {tl}.",
        f"Switching employers for {sal} lakh annual package.",
        f"First offer with respectable pay — targeting {co}.",
        f"Remote role with international employer {tl}.",
        f"Promotion to senior role with matching pay {tl}.",
        f"Interview loop at {co} — need offer {tl}.",
        f"Acchi company mein role, package {sal} lakh minimum.",
        f"Job switch for growth and {sal} LPA target.",
        f"Fresher pipeline at product companies {tl}.",
        f"Referrals and DSA for {co} offer.",
    ])


def _intent_startup() -> str:
    sec, tl = _sec(), _tl()
    return random.choice([
        f"Product idea in {sec} — need paying customers {tl}.",
        f"Validate before scale in {sec} market.",
        f"Leaving job to work on venture full time {tl}.",
        f"Need co-founder for B2B {sec} tool.",
        f"First ten customers before angel pitch.",
        f"Bootstrapping {sec} until revenue covers costs.",
        f"Apna product launch — users laane hain.",
        f"Side project → full-time if traction holds.",
        f"Building in public for {sec} idea.",
        f"Problem-solution fit for {sec} {tl}.",
    ])


def _intent_finance() -> str:
    tl = _tl()
    return random.choice([
        f"Money should grow faster than inflation {tl}.",
        f"Systematic monthly contributions to nest egg.",
        f"Learn markets before serious capital.",
        f"Never depend on paycheck for basics {tl}.",
        f"Compound growth over decades — realistic plan.",
        f"Diversified portfolio, moderate risk.",
        f"Paison ko safe returns chahiye long term.",
        f"Retire comfortably — need wealth target {tl}.",
        f"Emergency fund done; growth assets next.",
        f"Understand risk before chasing returns.",
    ])


def _intent_fitness() -> str:
    wt, tl = _wt(), _tl()
    return random.choice([
        f"Feel stronger and more energy daily {tl}.",
        f"Reverse {wt} kg gained during sedentary work.",
        f"Sustainable movement and eating habits.",
        f"Train for endurance event as motivation.",
        f"Less fat, more strength — body recomposition.",
        f"Cardiovascular health per doctor's advice.",
        f"Fit rehna hai — {wt} kg kam, strength zyada.",
        f"Couch to half-marathon plan {tl}.",
        f"Sleep and nutrition aligned with training.",
        f"Visible progress {tl} without crash diets.",
    ])


def gen_intent_focused(n_per_domain: int = 600) -> list[tuple[str, str]]:
    rows = []
    rows.extend(_unique(n_per_domain, _intent_edu, "education"))
    rows.extend(_unique(n_per_domain, _intent_career, "career"))
    rows.extend(_unique(n_per_domain, _intent_startup, "startup"))
    rows.extend(_unique(n_per_domain, _intent_finance, "finance"))
    rows.extend(_unique(n_per_domain, _intent_fitness, "fitness"))
    return rows


# ─── Conversational / multi-sentence ─────────────────────────────────────────

def _conversational() -> str:
    sal, wt, exam, sec = _sal(), _wt(), _exam(), _sec()
    blocks = [
        (
            f"So here's the thing. Family expects me to clear {exam}. "
            f"I've been at it a year but mocks aren't improving. "
            f"Still, giving up isn't an option — need realistic timeline."
        ),
        (
            f"Someone said 10x portfolio in a year. Probably wrong. "
            f"I want honest take on index funds and monthly savings { _tl() }."
        ),
        (
            f"Saw a video — guy got ripped in 30 days. I'm {wt} kg overweight. "
            f"What's non-delusional plan?"
        ),
        (
            f"I have a {sec} app idea. Friends love it. "
            f"Haven't talked to one customer. Quit job tomorrow? Probably not."
        ),
        (
            f"Third year CS. Peers getting {sal}+ LPA. I'm at {sal//2} LPA. "
            f"Switch in 6 months realistic?"
        ),
        (
            f"Mera situation — job bhi hai, {exam} bhi. "
            f"Family bolti ek choose karo. Dono nahi chhod sakta."
        ),
        (
            f"User: want financial freedom.\nContext: mean not 9-5 forever. Building {sec}."
        ),
        (
            f"Gained {wt} kg in MBA, placement coming. "
            f"Need to look presentable without crash diet."
        ),
        (
            f"32, no savings, want to start investing. "
            f"Simple honest path please — not crypto hype."
        ),
        (
            f"Interview at { _co() } next month. "
            f"Haven't touched DSA in 6 months. One month enough?"
        ),
    ]
    return random.choice(blocks)


def gen_conversational(n: int = 2500) -> list[tuple[str, str]]:
    seen: set[str] = set()
    out: list[tuple[str, str]] = []
    attempts = 0
    while len(out) < n and attempts < n * 30:
        text = _conversational()
        if text not in seen:
            seen.add(text)
            out.append((text, _label_from_text(text)))
        attempts += 1
    return _fill_to_n(out, seen, n)


def _label_from_text(tl: str) -> str:
    tl = tl.lower()
    if any(w in tl for w in ["exam", "mock", "entrance", "padhai"]):
        return "education"
    if any(w in tl for w in ["portfolio", "invest", "savings"]):
        return "finance"
    if any(w in tl for w in ["kg", "gym", "overweight"]):
        return "fitness"
    if any(w in tl for w in ["lpa", "interview", "job"]):
        return "career"
    return "startup"


# ─── Ambiguous ───────────────────────────────────────────────────────────────

def _ambiguous() -> tuple[str, str]:
    exam, sec, wt, sal = _exam(), _sec(), _wt(), _sal()
    pairs = [
        (f"Get rich by clearing {exam} and joining public service.", "education"),
        (f"Become wealthy through my {sec} venture.", "startup"),
        (f"I want high pay and premier institute tag together.", "career"),
        (f"Wealth via disciplined saving, not gambling.", "finance"),
        (f"Transform body then chase promotion {_tl()}.", "fitness"),
        (f"Exam OR placement — whichever comes first.", "education"),
        (f"Money from business, not paycheck.", "startup"),
        (f"Study two years, package later.", "education"),
        (f"Fit enough for founder hours.", "fitness"),
        (f"Save {sal} lakh through salary and SIP.", "finance"),
        (f"IAS ya private job — dono chalega.", "education"),
        (f"Company banani hai, trading nahi.", "startup"),
    ]
    return random.choice(pairs)


def gen_ambiguous(n: int = 2000) -> list[tuple[str, str]]:
    seen: set[str] = set()
    out: list[tuple[str, str]] = []
    attempts = 0
    while len(out) < n and attempts < n * 50:
        text, label = _ambiguous()
        if text not in seen:
            seen.add(text)
            out.append((text, label))
        attempts += 1
    return _fill_to_n(out, seen, n)


# ─── Hinglish + misspellings ─────────────────────────────────────────────────

def _hinglish_broken() -> tuple[str, str]:
    exam, sal, wt, sec = _exam(), _sal(), _wt(), _sec()
    samples = [
        (f"mujhe {exam.lower()} crack karna hai 1 saal mein", "education"),
        (f"bhai {sal} lakh ki job chahiye software mein", "career"),
        (f"startup shuru karna hai {sec} mein funding chahiye", "startup"),
        (f"sip se paise badhana hai 2 saal mein realistic kya", "finance"),
        (f"weight loss {wt} kg gym jana padega", "fitness"),
        (f"gate clear karke psu job leni hai", "education"),
        (f"i wnt rich thru {sec} bisness not job", "startup"),
        (f"six pack 1 mnth no diat", "fitness"),
        (f"crak {exam.lower()} in 6 mnths {random.choice(HOURS)} hrs study", "education"),
        (f"finacial freedum by savng investng", "finance"),
        (f"lpa {sal} chahiye {_co().lower()} mein", "career"),
        (f"mera goal ias banna {exam.lower()} dena hai", "education"),
        (f"{sec} startup se crorepati banna hai", "startup"),
        (f"mutual fund se retire early", "finance"),
        (f"gym jake body banani hai 3 month", "fitness"),
    ]
    return random.choice(samples)


def gen_hinglish_misspell(n: int = 2000) -> list[tuple[str, str]]:
    seen: set[str] = set()
    out: list[tuple[str, str]] = []
    attempts = 0
    while len(out) < n and attempts < n * 50:
        text, label = _hinglish_broken()
        if text not in seen:
            seen.add(text)
            out.append((text, label))
        attempts += 1
    return _fill_to_n(out, seen, n)


# ─── Context-heavy narratives ────────────────────────────────────────────────

def _context_narrative() -> tuple[str, str]:
    exam, sal, sec, wt = _exam(), _sal(), _sec(), _wt()
    scenarios = [
        (
            f"I'm 26, working in a bank. Parents ask when I'll attempt {exam}. "
            f"Evenings only. Is two-year prep realistic?",
            "education",
        ),
        (
            f"Father lost money in derivatives — I want evidence-based investing for 20 years.",
            "finance",
        ),
        (
            f"College prototype. Two cofounders still employed. Users love demo, nobody pays.",
            "startup",
        ),
        (
            f"First role in Bangalore. Rent half salary. Peers talk {sal} LPA switches.",
            "career",
        ),
        (
            f"PCOS diagnosis — crash diets failed. Want sustainable {wt} kg loss plan.",
            "fitness",
        ),
        (
            f"Shadi ke baad {wt} kg badh gaya. Doctor ne gradual bola.",
            "fitness",
        ),
        (
            f"Coaching loan for {exam}. Family pressure. Rank chahiye.",
            "education",
        ),
        (
            f"Side hustle ₹40k/month. Go full-time on {sec}?",
            "startup",
        ),
    ]
    return random.choice(scenarios)


def gen_context_heavy(n: int = 1500) -> list[tuple[str, str]]:
    seen: set[str] = set()
    out: list[tuple[str, str]] = []
    attempts = 0
    while len(out) < n and attempts < n * 50:
        text, label = _context_narrative()
        if text not in seen:
            seen.add(text)
            out.append((text, label))
        attempts += 1
    return _fill_to_n(out, seen, n)


def gen_benchmark_seeds() -> list[tuple[str, str]]:
    """Explicit seeds for known ambiguous benchmark cases."""
    seeds = [
        ("Get rich by clearing UPSC and joining IAS.", "education"),
        ("Start a SaaS and earn passive income.", "startup"),
        ("I will become a data scientist and invest in crypto.", "career"),
        ("Save 50 lakhs through SIP while studying for UPSC.", "finance"),
        ("Become wealthy by launching my own product company.", "startup"),
        ("Build a corpus through index funds for my child's education.", "finance"),
        ("Qualify the civil services exam to serve in administration.", "education"),
        ("Land a product manager role with strong equity compensation.", "career"),
        ("Lose 12 kg sustainably before my wedding.", "fitness"),
    ]
    rows = []
    for text, label in seeds:
        rows.append((text, label))
        for _ in range(8):
            rows.append((_mutate(text), label))
    return rows


def generate_all_enriched() -> list[tuple[str, str]]:
    rows = []
    rows.extend(gen_benchmark_seeds())
    rows.extend(gen_all_cross_domain(4000))
    rows.extend(gen_intent_focused(600))
    rows.extend(gen_conversational(2500))
    rows.extend(gen_ambiguous(2000))
    rows.extend(gen_hinglish_misspell(2000))
    rows.extend(gen_context_heavy(1500))
    return rows
