"""
generate_training_data.py — v4 (Production 20,000+)
Combines:
  • Single-domain templates (10 styles × 5 domains) — reduced keyword density via intent pool
  • Enriched cross-domain, ambiguous, conversational, Hinglish, context-heavy examples

Run: python data/generate_training_data.py
Output: data/training_data.csv
"""

import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

import csv, random
from pathlib import Path

random.seed(42)
OUTPUT = Path(__file__).parent / "training_data.csv"

# ─── Shared slot pools ────────────────────────────────────────────────────────

TIMELINES = [
    "in 3 months", "in 6 months", "in 1 year", "in 2 years", "in 90 days",
    "within a year", "by next year", "in 18 months", "in 30 days",
    "within 6 months", "by the end of this year", "in 4 months",
    "within 2 years", "in 5 years", "next month",
]
SHORT_TL = ["in 30 days", "in 2 months", "next month", "very soon", "quickly", "asap"]

def t():  return random.choice(TIMELINES)
def st(): return random.choice(SHORT_TL)

# ─────────────────────────────────────────────────────────────────────────────
# CAREER
# ─────────────────────────────────────────────────────────────────────────────

COMPANIES  = ["Google","Microsoft","Amazon","Meta","Apple","Flipkart","Swiggy","Zomato",
               "Paytm","CRED","PhonePe","Razorpay","Infosys","TCS","Wipro","HCL",
               "Byju's","Ola","Samsung","Meesho","Groww","Zepto","Dunzo","Nykaa"]
ROLES      = ["software engineer","data scientist","product manager","backend developer",
               "ML engineer","full stack developer","SDE","business analyst",
               "DevOps engineer","iOS developer","frontend engineer","SDE-2","SDE-3"]
SALARIES_N = [10,12,14,15,18,20,24,25,30,35,40,45,50]
def co():  return random.choice(COMPANIES)
def ro():  return random.choice(ROLES)
def sal(): return random.choice(SALARIES_N)

def career_formal():
    templates = [
        f"I aim to secure a {ro()} position at {co()} with {sal()} LPA package {t()}.",
        f"My goal is to land a {ro()} role at {co()} earning {sal()} lakhs per annum {t()}.",
        f"I intend to get placed at {co()} as a {ro()} with a CTC of {sal()} LPA {t()}.",
        f"I plan to transition into a {ro()} role at a top product company with {sal()} LPA {t()}.",
        f"I am determined to secure an offer from {co()} as {ro()} earning {sal()} LPA {t()}.",
        f"My career objective is to join {co()} as a {ro()} with a package of {sal()} LPA.",
        f"I aspire to become a {ro()} at {co()} earning {sal()} lakhs per annum {t()}.",
        f"I aim to clear {co()}'s hiring process and join as {ro()} at {sal()} LPA.",
        f"I have set a goal to obtain a {ro()} offer letter from {co()} at {sal()} LPA {t()}.",
        f"My target is to negotiate a salary of {sal()} LPA as a {ro()} at {co()} {t()}.",
    ]
    return random.choice(templates)

def career_casual():
    templates = [
        f"wanna get a {sal()} lakh job at {co()} asap",
        f"trying to land a job at {co()} with like {sal()} lpa",
        f"just want a decent job paying {sal()} lakhs you know",
        f"need a {ro()} job {sal()} lpa or more",
        f"looking for {sal()} lpa job, {co()} would be amazing",
        f"gotta get placed at {co()} {t()}",
        f"want a {ro()} job paying atleast {sal()} lakhs",
        f"aiming for {co()} job with good pay like {sal()} lpa",
        f"need to get a software job {sal()} lpa soon",
        f"bro i just want {sal()} lpa job at a good company",
    ]
    return random.choice(templates)

def career_hinglish():
    templates = [
        f"mujhe {sal()} lakh ki job chahiye {co()} mein {t()}",
        f"main {co()} mein {ro()} ban'na chahta hoon {sal()} lpa ke saath",
        f"mera sapna hai {co()} join karna as {ro()} with {sal()} lpa salary",
        f"job chahiye yaar, {sal()} lakh se kam nahi chalega",
        f"main {t()} tak {sal()} lpa ki job pakad'na chahta hoon",
        f"{co()} mein job milni chahiye {ro()} post pe {sal()} lakh salary",
        f"mujhe acchi job chahiye, {sal()} lpa minimum, {co()} jaise company mein",
        f"bhai {sal()} lpa job chahiye software field mein",
        f"main apna career banana chahta hoon {co()} ya {co()} jaise company mein",
        f"placement chahiye mujhe, {sal()} lakh package {t()}",
    ]
    return random.choice(templates)

def career_broken():
    templates = [
        f"i want achive {sal()} lakh salary job {t()}",
        f"i ned job in {co()} as {ro()} wit {sal()} lpa",
        f"wnat to get job {sal()} lakhs paing company",
        f"i want {sal()} lak job in sofware field",
        f"job get me {co()} {sal()} lpa {t()} i will work hard",
        f"pleas help i want {ro()} job {sal()} lkah sallary",
        f"my gaol is get job paing {sal()} lpa {co()} company",
        f"i wan job good sallary {sal()} laks in {t()}",
        f"get job {sal()} lac annum software enginr",
        f"i want to become {ro()} earn {sal()} lakhs",
    ]
    return random.choice(templates)

def career_numeric():
    n = sal()
    templates = [
        f"₹{n}L {ro()} at {co()} {t()}",
        f"{n} LPA {ro()} offer {co()} {t()}",
        f"₹{n} lakh job {co()} {t()}",
        f"{n}L package {co()} as {ro()}",
        f"CTC ₹{n}L at {co()} {t()}",
        f"₹{n} LPA {ro()} role {t()}",
        f"{n} lac per annum job at {co()}",
        f"₹{n}L offer from {co()} {t()}",
        f"{n}LPA {co()} {ro()} {t()}",
        f"salary {n} lakh {ro()} {co()}",
    ]
    return random.choice(templates)

def career_direct():
    templates = [
        f"Get {co()} job {sal()} LPA {t()}",
        f"Land {ro()} role {co()} immediately",
        f"{co()} offer {sal()} lakh",
        f"Crack {co()} interview {ro()} position",
        f"Job at {co()} {sal()} LPA",
        f"Placement {co()} {sal()} lpa {t()}",
        f"Hired at {co()} as {ro()} {sal()} LPA",
        f"Software job {sal()} lakh {t()}",
        f"Offer letter {co()} {sal()} lpa",
        f"{ro()} at {co()}, {sal()} LPA",
    ]
    return random.choice(templates)

def career_realistic():
    templates = [
        f"I have {random.randint(1,5)} years of {ro()} experience and want to move to {co()} for {sal()} LPA {t()}.",
        f"Currently at a service company, targeting product company like {co()} with {sal()} LPA {t()}.",
        f"3 years exp as {ro()}, looking for a switch to {co()} at {sal()} LPA.",
        f"I've been preparing DSA for 6 months and targeting {co()} offer at {sal()} LPA.",
        f"Fresher from tier-2 college targeting {sal()} LPA placement at product company.",
        f"Working at {co()} for 2 years, want to move to {co()} at {sal()} LPA {t()}.",
        f"Have {random.randint(2,6)} years of experience, currently at {sal()-5} LPA, targeting {sal()} LPA job {t()}.",
        f"I completed a bootcamp and now targeting my first {ro()} job at {sal()} LPA.",
        f"Just graduated, applying to {co()} and similar companies, expecting {sal()} LPA.",
        f"After 3 years in service company I want a product role at {sal()} LPA {t()}.",
    ]
    return random.choice(templates)

def career_overconfident():
    templates = [
        f"Will get {co()} offer {st()} with zero prep",
        f"I'll land {sal()} LPA job at {co()} in just 1 month without any DSA practice",
        f"Getting {sal()} LPA job {st()}, no big deal",
        f"Will crack {co()} interview {st()} by just watching YouTube",
        f"FAANG offer {st()} guarantee",
        f"I'll get {sal()} LPA in 2 weeks, I'm talented enough",
        f"Will get hired at {co()} tomorrow itself {sal()} LPA",
        f"Getting {co()} job is easy for me, will do it {st()}",
        f"I'll get {sal()} LPA job without any coding practice",
        f"Will secure {sal()} lakh job at {co()} in 30 days flat",
    ]
    return random.choice(templates)

def career_vague():
    templates = [
        "want good job with good salary",
        "looking for better career opportunities",
        "want to work in a good company",
        "need a high paying job",
        "want to improve my career",
        "looking for job change good package",
        "want to get placed in MNC",
        "need better job better salary",
        "want career growth and more money",
        "looking for good opportunity in tech",
    ]
    return random.choice(templates)

def career_story():
    templates = [
        f"My dream is to earn enough to buy a house for my parents, targeting {sal()} LPA {t()}.",
        f"Ever since college I wanted to work at {co()}, my goal is to join as {ro()} with {sal()} LPA.",
        f"I grew up watching my dad struggle financially — I want to earn {sal()} LPA and change that.",
        f"My whole life I've wanted to be a {ro()} at a top company like {co()} earning well.",
        f"I promised myself I'd get a {sal()} LPA job before turning 25.",
        f"After years of struggle, I want to finally land a {sal()} LPA job at {co()}.",
        f"My parents sacrificed a lot — I want to repay them by getting a {sal()} LPA job {t()}.",
        f"Dreaming of a life where I earn {sal()} lakh a year working at {co()}.",
        f"From a small town, my dream is to crack {co()} interview and earn {sal()} LPA.",
        f"I want to become a successful {ro()} earning {sal()} LPA and make my family proud.",
    ]
    return random.choice(templates)

CAREER_STYLES = [
    career_formal, career_casual, career_hinglish, career_broken,
    career_numeric, career_direct, career_realistic, career_overconfident,
    career_vague, career_story,
]

# ─────────────────────────────────────────────────────────────────────────────
# EDUCATION
# ─────────────────────────────────────────────────────────────────────────────

EXAMS   = ["UPSC Civil Services","IIT JEE Advanced","NEET","GATE","CAT","CLAT",
            "SSC CGL","IBPS PO","RBI Grade B","NDA","CUET","AIIMS","XAT","SNAP",
            "UGC NET","UPSC CAPF","SBI PO","CDS","TNPSC","MPSC"]
EXAM2   = ["JEE Mains","NEET PG","GATE CSE","CAT","CLAT","SSC MTS","IBPS Clerk"]
RANKS   = ["AIR under 100","AIR under 500","rank in top 1%","top 100","rank 1",
            "AIR 1","top 50","percentile above 99","top 200 rank"]
INST    = ["IIT Bombay","IIT Delhi","IIM Ahmedabad","AIIMS Delhi","NIT Trichy",
            "IISc Bangalore","IIM Bangalore","IIT Madras","NLS Bangalore"]
PREP    = ["6 months","1 year","2 years","3 months","18 months","one year"]

def ex():  return random.choice(EXAMS)
def ex2(): return random.choice(EXAM2)
def rk():  return random.choice(RANKS)
def ins(): return random.choice(INST)
def pr():  return random.choice(PREP)

def edu_formal():
    templates = [
        f"I aim to clear {ex()} with {rk()} {t()}.",
        f"My goal is to crack {ex()} and secure admission to {ins()} {t()}.",
        f"I intend to qualify {ex()} in my first attempt {t()} by studying {pr()}.",
        f"I plan to prepare for {ex()} rigorously and achieve {rk()} {t()}.",
        f"I am committed to clearing {ex()} through {pr()} of dedicated preparation.",
        f"My objective is to rank in {rk()} in {ex()} {t()}.",
        f"I have set a target to clear {ex()} and get into {ins()}.",
        f"My ambition is to become an IAS/IPS officer by clearing UPSC CSE {t()}.",
        f"I aim to crack {ex()} on my first attempt with {pr()} of coaching.",
        f"My educational goal is to qualify {ex()} and pursue a career in public service.",
    ]
    return random.choice(templates)

def edu_casual():
    templates = [
        f"wanna crack {ex()} next year without coaching",
        f"trying to clear {ex()} {t()}, studying {pr()}",
        f"just want to pass {ex()} and get a government job",
        f"aiming to crack {ex()} and get into {ins()}",
        f"need to clear {ex()} {t()} by hook or crook",
        f"gonna crack {ex()} {t()} no matter what",
        f"studying for {ex()}, wanna clear it {t()}",
        f"targeting {ex()} this year, want good rank",
        f"want to ace {ex()} and make it to {ins()}",
        f"clearing {ex()} is my only goal right now",
    ]
    return random.choice(templates)

def edu_hinglish():
    templates = [
        f"mujhe {ex()} clear karna hai {t()}",
        f"main {ex()} crack karna chahta hoon {t()} ki taiyari kar raha hoon",
        f"{ex()} ki preparation kar raha hoon {pr()} se, clear karna hai",
        f"mera sapna hai {ins()} mein admission lena {ex()} ke through",
        f"UPSC crack karni hai mujhe IAS banna hai {t()}",
        f"{ex()} qualify karna hai yaar {t()} tak",
        f"sirf {ex()} pe focus hai, {t()} mein clear karna hai",
        f"mujhe government job chahiye {ex()} clear karke {t()}",
        f"{ex()} crack karo IAS bano yahi hai mera goal",
        f"bhai {ex()} ki taiyari chal rahi hai, {t()} mein result chahiye",
    ]
    return random.choice(templates)

def edu_broken():
    templates = [
        f"i want to crack {ex()} {t()} by study hard",
        f"i will clear {ex()} and get goverment job",
        f"my goal is clear {ex()} exam {t()} without caoching",
        f"i want pas {ex()} and become ias oficer",
        f"wana clear {ex()} and get {ins()} admision",
        f"i study for {ex()} {pr()} and will clear it",
        f"i want crack {ex()} in frist atemt {t()}",
        f"pleas i want to qualify {ex()} become officer",
        f"my gaol is {ex()} clear karna and goverment job",
        f"i wil crack {ex()} no mater what {t()}",
    ]
    return random.choice(templates)

def edu_numeric():
    templates = [
        f"{ex()} rank {rk()} in {t()}",
        f"AIR under 100 in {ex()} {t()}",
        f"99+ percentile {ex()} {t()}",
        f"{ex()} top 100 rank {t()}",
        f"Crack {ex()} in attempt 1, target {rk()}",
        f"{pr()} prep → {ex()} {rk()}",
        f"{ex()} score 99 percentile {t()}",
        f"1st rank {ex()} {t()}",
        f"{ex()} AIR 1 {t()}",
        f"Attempt {ex()} 3rd time target {rk()}",
    ]
    return random.choice(templates)

def edu_direct():
    templates = [
        f"Crack {ex()} first attempt",
        f"Clear {ex()} get IAS",
        f"Qualify {ex()} join {ins()}",
        f"Pass {ex()} government job",
        f"Top {ex()} {rk()}",
        f"{ex()} clear {t()}",
        f"Ace {ex()} no coaching",
        f"Crack {ex()} and {ex2()}",
        f"Clear {ex()} top rank",
        f"Rank {rk()} in {ex()}",
    ]
    return random.choice(templates)

def edu_realistic():
    templates = [
        f"I've been preparing for {ex()} for {pr()} now and want to clear it {t()}.",
        f"On my 2nd attempt at {ex()}, aiming for {rk()} this time.",
        f"Dropped a year to prepare for {ex()}, expecting to clear {t()}.",
        f"I study {random.randint(6,12)} hours daily for {ex()} and targeting {rk()}.",
        f"Preparing for {ex()} alongside my job, targeting {t()} attempt.",
        f"After failing {ex()} once, I've revised my strategy for {t()}.",
        f"I've completed the entire {ex()} syllabus once and targeting {rk()} {t()}.",
        f"Studying for {ex()} from {ins()} coaching, targeting top rank.",
        f"My {pr()} preparation for {ex()} is almost complete, aiming for {rk()}.",
        f"On track with {ex()} prep, mock scores are 95+ percentile.",
    ]
    return random.choice(templates)

def edu_overconfident():
    templates = [
        f"Will crack {ex()} {st()} by just reading NCERT",
        f"I'll clear {ex()} without any coaching in {st()}",
        f"Cracking {ex()} in 3 months, no big deal for me",
        f"Will top {ex()} {st()} without studying much",
        f"I'll crack {ex()} and {ex2()} both simultaneously {st()}",
        f"Getting AIR 1 in {ex()} is easy for me {st()}",
        f"Will clear {ex()} by watching YouTube only {st()}",
        f"Cracking {ex()} {st()} by studying 2 hours daily max",
        f"I'll clear {ex()} {st()} I'm naturally very smart",
        f"Will top {ex()} in first attempt without any test series",
    ]
    return random.choice(templates)

def edu_vague():
    templates = [
        "want to crack a competitive exam and get government job",
        "preparing for some entrance exam to get into good college",
        "want to study hard and pass important exam",
        "aiming for a government job through competitive exam",
        "want to clear entrance test and build career",
        "studying for big exam need to pass it",
        "want to qualify exam and serve the country",
        "need to crack competitive exam for stable career",
        "want to get good rank in exam",
        "preparing for exam want to succeed",
    ]
    return random.choice(templates)

def edu_story():
    templates = [
        f"My dream since childhood is to become an IAS officer by clearing UPSC CSE {t()}.",
        f"My parents are farmers — I want to make them proud by cracking {ex()} {t()}.",
        f"I come from a small village and my only goal is to clear {ex()} and serve India.",
        f"Ever since I read about IAS officers I wanted to become one — cracking UPSC is my life goal.",
        f"My sister cleared {ex()} and now it's my turn — targeting {rk()} {t()}.",
        f"After years of dreaming, I finally started preparing for {ex()} — will clear it {t()}.",
        f"I want to crack {ex()}, get into {ins()}, and change my family's life.",
        f"Growing up poor made me determined — I WILL crack {ex()} {t()}.",
        f"My goal is to enter {ins()} by clearing {ex()} and become a doctor/engineer.",
        f"I promised my parents I'd crack {ex()} — working towards it every single day.",
    ]
    return random.choice(templates)

EDUCATION_STYLES = [
    edu_formal, edu_casual, edu_hinglish, edu_broken,
    edu_numeric, edu_direct, edu_realistic, edu_overconfident,
    edu_vague, edu_story,
]

# ─────────────────────────────────────────────────────────────────────────────
# STARTUP
# ─────────────────────────────────────────────────────────────────────────────

SECTORS  = ["fintech","edtech","healthtech","agritech","SaaS","AI/ML","logistics",
             "ecommerce","cleantech","hrtech","proptech","insuretech","legaltech",
             "foodtech","gaming","social media","B2B","D2C","telemedicine"]
FUNDING  = ["seed funding","₹1 crore","₹5 crore","$1M","$500K","Series A","angel funding",
             "₹50 lakh","pre-seed","$2M seed"]
ACCELS   = ["Y Combinator","Antler","Sequoia Surge","100X.VC","Axilor","CIIE","T-Hub"]
METRICS  = ["1000 users","10,000 MAU","₹10L MRR","1 lakh users","product-market fit",
             "first 100 paying customers","$10K ARR","₹1Cr ARR"]
STATUS   = ["profitable","unicorn","Series A funded","product-market fit","viral"]

def sec(): return random.choice(SECTORS)
def fun(): return random.choice(FUNDING)
def acc(): return random.choice(ACCELS)
def met(): return random.choice(METRICS)
def sta(): return random.choice(STATUS)

def startup_formal():
    templates = [
        f"I aim to build a {sec()} startup and raise {fun()} {t()}.",
        f"My goal is to launch a {sec()} venture and get accepted into {acc()} {t()}.",
        f"I intend to found a {sec()} company, achieve {met()}, and raise {fun()} {t()}.",
        f"I plan to build a scalable {sec()} product and become {sta()} {t()}.",
        f"I am committed to launching my {sec()} startup and securing {fun()} {t()}.",
        f"My entrepreneurial goal is to build a {sec()} startup valued at ₹100 crore {t()}.",
        f"I aim to get my {sec()} startup into {acc()} and raise {fun()}.",
        f"My objective is to found a {sec()} company with {met()} within {t()}.",
        f"I plan to bootstrap a {sec()} startup to profitability {t()}.",
        f"I intend to disrupt the {sec()} space with my startup and raise {fun()} {t()}.",
    ]
    return random.choice(templates)

def startup_casual():
    templates = [
        f"wanna start my own {sec()} company and get funded {t()}",
        f"building a {sec()} startup, need to raise {fun()} fast",
        f"got a killer {sec()} idea, wanna launch {t()} and get into {acc()}",
        f"quit my job to build a {sec()} startup, need {fun()}",
        f"working on a {sec()} app, wanna hit {met()} {t()}",
        f"trying to build the next big thing in {sec()}",
        f"startup mode on — {sec()} space — {fun()} by {t()}",
        f"building a {sec()} product nights and weekends, wanna launch {t()}",
        f"got a {sec()} startup idea, want {acc()} funding",
        f"starting {sec()} business, {fun()} target {t()}",
    ]
    return random.choice(templates)

def startup_hinglish():
    templates = [
        f"startup banana hai {sec()} field mein {t()}",
        f"main ek {sec()} startup shuru karna chahta hoon aur {fun()} raise karna hai",
        f"mera idea hai {sec()} mein, {acc()} mein jaana chahta hoon {t()}",
        f"{sec()} startup banake {fun()} raise karna hai {t()}",
        f"bhai {sec()} mein business karna hai, funding chahiye",
        f"apna startup shuru karna hai {sec()} space mein {t()}",
        f"main apna {sec()} startup build kar raha hoon {fun()} ke liye",
        f"{acc()} join karna hai mujhe apne {sec()} startup ke saath",
        f"mera {sec()} startup idea bohot strong hai, {fun()} milna chahiye",
        f"startup founder banna chahta hoon {sec()} field mein {t()}",
    ]
    return random.choice(templates)

def startup_broken():
    templates = [
        f"i want bild startup in {sec()} and get {fun()}",
        f"my startup idea is {sec()} i need fundng {t()}",
        f"i wanna make startup {sec()} and becom sucesful",
        f"startup banna hai mera {sec()} get {acc()} acceptence",
        f"i will start {sec()} compny and raise mony {t()}",
        f"want to found startup {sec()} and get funded quikly",
        f"my gaol is startup {sec()} {fun()} raise {t()}",
        f"i want luanch startup and become unicorn {t()}",
        f"bild {sec()} app get {met()} {t()} easy",
        f"startup idea {sec()} need investor money {fun()}",
    ]
    return random.choice(templates)

def startup_numeric():
    templates = [
        f"Raise {fun()} for {sec()} startup {t()}",
        f"{sec()} startup → {fun()} → {met()} {t()}",
        f"₹1Cr seed for {sec()} MVP {t()}",
        f"{acc()} + {fun()} + {met()} in {t()}",
        f"0→{met()} in {t()} ({sec()} startup)",
        f"{sec()} SaaS → $1M ARR {t()}",
        f"Series A {fun()} {sec()} startup {t()}",
        f"10x growth {sec()} startup {fun()} {t()}",
        f"{met()} + {fun()} {sec()} {t()}",
        f"Launch {sec()} MVP → {met()} {t()}",
    ]
    return random.choice(templates)

def startup_direct():
    templates = [
        f"Build {sec()} startup raise {fun()}",
        f"Launch {sec()} company get {acc()}",
        f"Found {sec()} startup hit {met()}",
        f"Get {fun()} for {sec()} idea",
        f"{acc()} acceptance {sec()} startup",
        f"Build {sec()} unicorn {t()}",
        f"Raise {fun()} {sec()} {t()}",
        f"{sec()} startup {met()} {t()}",
        f"Bootstrap {sec()} to {sta()}",
        f"Exit {sec()} startup ₹100Cr",
    ]
    return random.choice(templates)

def startup_realistic():
    templates = [
        f"Working on a {sec()} SaaS for 6 months, targeting {met()} and {fun()} {t()}.",
        f"Co-founder and I building {sec()} product, need {fun()} to hire team {t()}.",
        f"Have an MVP for a {sec()} startup, targeting {acc()} application {t()}.",
        f"Previously failed at a {sec()} startup, now trying again with better approach {t()}.",
        f"Working full-time, building {sec()} startup on weekends — plan to go full-time after {fun()}.",
        f"My {sec()} startup has {met()} already, now targeting {fun()} {t()}.",
        f"Solo founder in {sec()}, need technical co-founder and {fun()} {t()}.",
        f"Validated my {sec()} idea with 50 users, now targeting {fun()} {t()}.",
        f"3rd pivot in {sec()} space, finally found PMF, raising {fun()} {t()}.",
        f"Ex-{random.choice(COMPANIES)} employee building {sec()} startup, want {acc()} {t()}.",
    ]
    return random.choice(templates)

def startup_overconfident():
    templates = [
        f"Will build a unicorn {sec()} startup {st()} with just my idea",
        f"My {sec()} startup will beat all competitors and raise {fun()} {st()}",
        f"Will get into {acc()} {st()} without a working product",
        f"Building the next Flipkart in {sec()} space, will be billionaire {t()}",
        f"My idea will disrupt {sec()} entirely, {fun()} guaranteed {st()}",
        f"Will raise Series A {st()} for my {sec()} startup with just a pitch deck",
        f"Building {sec()} unicorn from scratch, no coding skills needed, {t()}",
        f"Will beat {random.choice(COMPANIES)} in {sec()} market {t()} easily",
        f"My {sec()} startup will go viral {st()} and get funded automatically",
        f"Will build billion dollar {sec()} company in 2 years with ₹10,000 investment",
    ]
    return random.choice(templates)

def startup_vague():
    templates = [
        "want to start my own business and be successful",
        "thinking of starting a company in tech",
        "want to be an entrepreneur and make it big",
        "planning to build something innovative",
        "want to start a startup and get funding",
        "aiming to be a successful founder",
        "want to build a company and change the world",
        "need to start my own business soon",
        "want to create a product that millions use",
        "thinking of doing something big in business",
    ]
    return random.choice(templates)

def startup_story():
    templates = [
        f"My dream since college was to build a {sec()} startup — now I'm ready to launch {t()}.",
        f"I quit my {sal()} LPA job to pursue my dream of building a {sec()} company.",
        f"Inspired by Zerodha and Cred, I want to build India's next big {sec()} startup.",
        f"Coming from a middle-class family, I want to build a {sec()} startup that creates jobs.",
        f"After 5 years in corporate, my dream is to finally build my own {sec()} company.",
        f"I want to build something that lasts — a {sec()} startup that impacts millions {t()}.",
        f"My grandfather was a businessman — I want to carry forward that legacy with a {sec()} startup.",
        f"Failed once, learning from it — building a better {sec()} startup this time {t()}.",
        f"My goal is to get into {acc()} with my {sec()} idea and make India proud.",
        f"I want to prove that tier-2 city founders can build world-class {sec()} startups.",
    ]
    return random.choice(templates)

STARTUP_STYLES = [
    startup_formal, startup_casual, startup_hinglish, startup_broken,
    startup_numeric, startup_direct, startup_realistic, startup_overconfident,
    startup_vague, startup_story,
]

# ─────────────────────────────────────────────────────────────────────────────
# FINANCE
# ─────────────────────────────────────────────────────────────────────────────

FIN_AMOUNTS  = ["₹10 lakh","₹50 lakh","₹1 crore","₹5 crore","₹10 crore","1 crore",
                 "50 lakh","10 lakh","₹2 crore","2 crore","₹25 lakh","₹75 lakh"]
FIN_RETURNS  = ["30% returns","100x","double my money","3x","10x returns","50% profit",
                 "200% gains","5x growth","triple my investment","20% monthly"]
FIN_INSTRS   = ["stocks","mutual funds","F&O","crypto","SIP","index funds","real estate",
                 "smallcap funds","US stocks","REITs","fixed deposits","bonds","gold"]
FIN_GOALS    = ["financial freedom","retire at 40","retire early","FIRE","crorepati",
                 "financially independent","debt free","passive income"]

def fa():  return random.choice(FIN_AMOUNTS)
def fr():  return random.choice(FIN_RETURNS)
def fi():  return random.choice(FIN_INSTRS)
def fg():  return random.choice(FIN_GOALS)

def finance_formal():
    templates = [
        f"I aim to build a corpus of {fa()} through disciplined {fi()} investment {t()}.",
        f"My financial goal is to achieve {fg()} by investing in {fi()} {t()}.",
        f"I intend to generate {fr()} through {fi()} trading {t()}.",
        f"I plan to accumulate {fa()} through systematic {fi()} investment {t()}.",
        f"My wealth creation goal is {fa()} corpus through {fi()} {t()}.",
        f"I aim to achieve {fg()} by building a diversified {fi()} portfolio {t()}.",
        f"My target is {fa()} in net worth through {fi()} and {fi()} {t()}.",
        f"I am committed to investing ₹10,000 monthly in {fi()} to reach {fa()} {t()}.",
        f"My retirement planning goal is {fa()} corpus through {fi()} {t()}.",
        f"I intend to generate passive income of ₹1 lakh monthly through {fi()} {t()}.",
    ]
    return random.choice(templates)

def finance_casual():
    templates = [
        f"wanna make {fa()} in {fi()} {t()}",
        f"trying to get {fr()} from {fi()} trading",
        f"just want to become rich through {fi()} {t()}",
        f"aiming to hit {fa()} corpus {t()} through {fi()}",
        f"want to make big money in {fi()} {st()}",
        f"targeting {fr()} in stock market {t()}",
        f"gonna invest in {fi()} and make {fa()} {t()}",
        f"need to make {fa()} to retire early",
        f"want passive income from {fi()} investments",
        f"making {fr()} through crypto {t()} is my goal",
    ]
    return random.choice(templates)

def finance_hinglish():
    templates = [
        f"invest karna chahta hoon {fi()} mein aur {fa()} banana hai",
        f"mujhe {fg()} chahiye {fi()} ke through {t()}",
        f"stock market se {fr()} kamana chahta hoon {t()}",
        f"SIP karke {fa()} banana hai retirement ke liye",
        f"main {fi()} mein invest karta hoon, {fa()} target hai {t()}",
        f"paisa double karna hai {fi()} se {t()}",
        f"crorepati banna chahta hoon {fi()} mein invest karke {t()}",
        f"{fg()} achieve karna hai {fi()} investments ke through",
        f"F&O trading se {fr()} banana chahta hoon {t()}",
        f"mera financial goal {fa()} hai {fi()} se {t()}",
    ]
    return random.choice(templates)

def finance_broken():
    templates = [
        f"i want make {fa()} from {fi()} investment {t()}",
        f"i wana get rich by invest in {fi()}",
        f"stock market me invest karna {fr()} lena",
        f"i want doble my mony {fi()} {t()}",
        f"my goal is {fg()} by investing {fi()}",
        f"i invest {fi()} want {fr()} {t()}",
        f"want make {fa()} crore from crypto traiding",
        f"i wil become rich by {fi()} invest",
        f"mone from stock market {fr()} {t()} easy",
        f"i want {fg()} from {fi()} {t()} gaol",
    ]
    return random.choice(templates)

def finance_numeric():
    templates = [
        f"₹1Cr corpus {fi()} {t()}",
        f"{fi()} → {fr()} → {fa()} {t()}",
        f"SIP ₹10K/month → {fa()} {t()}",
        f"{fr()} from F&O {t()}",
        f"10x returns {fi()} {t()}",
        f"₹5Cr retirement corpus {fi()} {t()}",
        f"20% CAGR {fi()} {t()}",
        f"{fa()} net worth {t()} ({fi()})",
        f"₹1L/month passive income {fi()}",
        f"100x crypto {st()}",
    ]
    return random.choice(templates)

def finance_direct():
    templates = [
        f"Make {fa()} from {fi()}",
        f"Achieve {fg()} through {fi()}",
        f"Get {fr()} {fi()} {t()}",
        f"Build {fa()} corpus {fi()}",
        f"{fg()} via {fi()} {t()}",
        f"Invest {fi()} earn {fa()}",
        f"Trade {fi()} {fr()}",
        f"Retire early {fa()} {fi()}",
        f"Crorepati through {fi()} {t()}",
        f"{fa()} portfolio {fi()} {t()}",
    ]
    return random.choice(templates)

def finance_realistic():
    templates = [
        f"Currently investing ₹15,000/month in {fi()}, targeting {fa()} corpus {t()}.",
        f"Started SIP 2 years ago in {fi()}, targeting {fa()} by retirement.",
        f"Have {fa()} invested already, want to grow to {fa()} through {fi()} {t()}.",
        f"After learning about {fi()}, starting with ₹5000/month to reach {fa()} {t()}.",
        f"Currently earning ₹{random.randint(8,25)} LPA, saving 30% for {fi()} investment.",
        f"Studied {fi()} for 6 months, now investing ₹20K/month targeting {fa()} {t()}.",
        f"Working professional targeting {fg()} through systematic {fi()} {t()}.",
        f"Cleared all debts now building {fa()} corpus through {fi()} {t()}.",
        f"Diversifying across {fi()} and {fi()} to achieve {fa()} {t()}.",
        f"Using ₹50K surplus monthly to build {fa()} through {fi()} {t()}.",
    ]
    return random.choice(templates)

def finance_overconfident():
    templates = [
        f"Will make {fr()} from F&O trading {st()} easily",
        f"Crypto will make me {fa()} in {st()}, guaranteed",
        f"Will double my money in {fi()} {st()} no risk",
        f"Going all-in on {fi()}, will make {fa()} {st()}",
        f"F&O trading will give me {fr()} {st()} I've done the analysis",
        f"Will make {fa()} from penny stocks {st()}",
        f"Intraday trading will give me {fr()} every month {st()}",
        f"Will 10x my money in crypto {st()} bear market is over",
        f"Betting everything on {fi()} will make me crorepati {st()}",
        f"Will generate {fr()} from options every month {st()} it's simple",
    ]
    return random.choice(templates)

def finance_vague():
    templates = [
        "want to be rich and financially free",
        "need more money and financial security",
        "want to invest and grow my wealth",
        "aiming for financial independence",
        "want passive income and early retirement",
        "need to save money and invest wisely",
        "want to become crorepati someday",
        "looking to make money from investments",
        "want financial freedom and peace of mind",
        "need to grow my savings and investments",
    ]
    return random.choice(templates)

def finance_story():
    templates = [
        f"My dream is to retire at 40 with {fa()} corpus — investing in {fi()} every month.",
        f"Growing up poor, I want to build {fa()} wealth through disciplined {fi()} {t()}.",
        f"My dad lost everything in bad investments — I'll be smarter with {fi()} {t()}.",
        f"I want to achieve {fg()} and never worry about money again {t()}.",
        f"My goal is to build enough wealth through {fi()} to fund my parents' retirement.",
        f"After reading about FIRE movement, I want to retire at 35 with {fa()} {t()}.",
        f"From zero savings to {fa()} — my financial transformation journey through {fi()}.",
        f"I want my money to work for me through {fi()} so I can pursue my passions.",
        f"My grandfather was a miser, my father in debt — I'll build {fa()} wealth {t()}.",
        f"Dreaming of financial freedom — {fi()} investment is my path to {fa()} {t()}.",
    ]
    return random.choice(templates)

FINANCE_STYLES = [
    finance_formal, finance_casual, finance_hinglish, finance_broken,
    finance_numeric, finance_direct, finance_realistic, finance_overconfident,
    finance_vague, finance_story,
]

# ─────────────────────────────────────────────────────────────────────────────
# FITNESS
# ─────────────────────────────────────────────────────────────────────────────

WEIGHTS   = [5,8,10,12,15,20,25,30]
MUSCLES   = ["5 kg of muscle","10 kg muscle","lean muscle mass","6-pack abs",
              "visible abs","muscular physique","athletic build"]
RUNS      = ["5K","10K","half marathon","full marathon","21K","42K run"]
LIFTS     = ["bench 100 kg","squat 120 kg","deadlift 150 kg","100 push-ups",
              "10 pull-ups","overhead press 80 kg"]
YOGA_ACTS = ["daily yoga practice","advanced yoga flexibility","100 day yoga challenge"]
MISC_FIT  = ["intermittent fasting","keto diet","HIIT training","crossfit","running daily"]

def wt():  return random.choice(WEIGHTS)
def mu():  return random.choice(MUSCLES)
def ru():  return random.choice(RUNS)
def li():  return random.choice(LIFTS)

def fitness_formal():
    templates = [
        f"I aim to lose {wt()} kg of body fat and achieve {mu()} {t()}.",
        f"My fitness goal is to complete a {ru()} and reduce body weight by {wt()} kg {t()}.",
        f"I intend to achieve {mu()} through consistent gym training {t()}.",
        f"I plan to lose {wt()} kg and reach 10% body fat {t()}.",
        f"My objective is to run a {ru()} and lose {wt()} kg simultaneously {t()}.",
        f"I am committed to losing {wt()} kg through {random.choice(MISC_FIT)} {t()}.",
        f"I aim to {li()} and complete a {ru()} {t()}.",
        f"My health goal is to lose {wt()} kg and maintain it long-term {t()}.",
        f"I plan to achieve {mu()} by training 6 days a week {t()}.",
        f"My fitness transformation goal is losing {wt()} kg and gaining strength {t()}.",
    ]
    return random.choice(templates)

def fitness_casual():
    templates = [
        f"wanna lose {wt()} kgs and get fit {t()}",
        f"trying to get six pack abs and lose some weight",
        f"need to lose {wt()} kg, going to gym {t()}",
        f"want to run a {ru()} and get in shape",
        f"aiming to transform my body, lose {wt()} kg {t()}",
        f"getting into fitness, want to lose {wt()} kg fast",
        f"gonna hit the gym daily and lose {wt()} kgs {t()}",
        f"want to get jacked and run a {ru()}",
        f"need to lose weight {wt()} kg and feel healthy",
        f"want abs and lose {wt()} kgs asap",
    ]
    return random.choice(templates)

def fitness_hinglish():
    templates = [
        f"{wt()} kg weight loss karna hai {t()} mein",
        f"mujhe fit hona hai aur {wt()} kg weight kam karna hai",
        f"gym join kiya hai, {wt()} kg lose karna hai {t()}",
        f"six pack chahiye mujhe {t()} mein",
        f"mera fitness goal hai {wt()} kg lose karna aur marathon run karna",
        f"body banani hai mujhe, {mu()} chahiye {t()}",
        f"weight loss karna hai {wt()} kg {t()} mein diet aur exercise se",
        f"main {ru()} daudna chahta hoon {t()} tak",
        f"slim hona hai aur {wt()} kg weight loss karna hai",
        f"gym se {mu()} banana chahta hoon {t()}",
    ]
    return random.choice(templates)

def fitness_broken():
    templates = [
        f"i want to loose {wt()} kg waight and get fit",
        f"i want six pack abs {t()} without chaning diet",
        f"wana lose {wt()} kgs and run maration {t()}",
        f"my gaol is get {mu()} {t()} by gym",
        f"i will lose {wt()} kg {t()} by doing excercise",
        f"i want fit body lose {wt()} kg weight",
        f"wana get slim {wt()} kg los {t()} fast",
        f"i will run {ru()} {t()} and lose waight",
        f"my gaol is {wt()} kg weght los and get abs",
        f"i wan to becum fit lose {wt()} kg soonn",
    ]
    return random.choice(templates)

def fitness_numeric():
    templates = [
        f"Lose {wt()}kg {t()}",
        f"-{wt()}kg + {mu()} {t()}",
        f"{ru()} + lose {wt()}kg {t()}",
        f"Body fat 10% from 30% {t()}",
        f"Bench {random.randint(80,140)}kg squat {random.randint(100,160)}kg {t()}",
        f"{wt()}kg weight loss {t()} gym 6x/week",
        f"BMI 22 from 30 {t()}",
        f"Run {ru()} under {random.randint(2,5)}hrs {t()}",
        f"{wt()}kg fat loss + {mu()} {t()}",
        f"10% body fat {t()} from current {random.randint(25,35)}%",
    ]
    return random.choice(templates)

def fitness_direct():
    templates = [
        f"Lose {wt()} kg {t()}",
        f"Run {ru()} {t()}",
        f"Get six pack abs",
        f"Build {mu()}",
        f"{li()} by {t()}",
        f"Lose weight get fit",
        f"Marathon {t()}",
        f"Body transformation {wt()} kg {t()}",
        f"Six pack abs {t()}",
        f"Slim down {wt()} kg",
    ]
    return random.choice(templates)

def fitness_realistic():
    templates = [
        f"Currently {random.randint(80,110)} kg, targeting {random.randint(65,80)} kg {t()} through gym and diet.",
        f"Started gym 3 months ago, targeting {wt()} more kg loss {t()}.",
        f"Training for my first {ru()} while losing {wt()} kg in parallel {t()}.",
        f"After a knee injury I want to rebuild fitness and lose {wt()} kg {t()}.",
        f"I have a desk job and need to lose {wt()} kg {t()} — started walking daily.",
        f"Doctor advised weight loss, targeting {wt()} kg down {t()} through diet.",
        f"Was athletic in college, now {wt()} kg overweight, want to get back in shape {t()}.",
        f"Doing IF and HIIT, targeting {wt()} kg loss {t()}.",
        f"Training 5 days/week, targeting {mu()} and losing {wt()} kg {t()}.",
        f"Following a nutrition plan, gym 4x/week, targeting {wt()} kg loss {t()}.",
    ]
    return random.choice(templates)

def fitness_overconfident():
    templates = [
        f"Will get six pack abs in 30 days without changing my diet",
        f"Will lose {wt()} kg in {st()} by just walking",
        f"Going to run a {ru()} {st()} with zero training",
        f"Will {li()} {st()} never lifted before",
        f"Getting ripped in 2 weeks through special diet",
        f"Will lose {wt()} kg {st()} with just dieting no exercise",
        f"Six pack abs in 1 month guaranteed through crunches only",
        f"Will run marathon {st()} without training",
        f"Lose {wt()} kg by just eating one meal a day {st()}",
        f"Will transform body completely in 3 weeks",
    ]
    return random.choice(templates)

def fitness_vague():
    templates = [
        "want to get fit and healthy",
        "need to lose some weight and exercise more",
        "want to be in good shape",
        "aiming to transform my body",
        "want to lose weight and gain muscle",
        "need to get healthier and fitter",
        "want to start working out and lose fat",
        "aiming to improve my fitness level",
        "want to feel better in my body",
        "looking to get into shape",
    ]
    return random.choice(templates)

def fitness_story():
    templates = [
        f"My doctor warned me — I need to lose {wt()} kg or face serious health issues {t()}.",
        f"I want to run a {ru()} to honour my father who passed away last year.",
        f"After years of being overweight, I'm finally committed to losing {wt()} kg {t()}.",
        f"My wedding is {t()} — I want to lose {wt()} kg and look my best.",
        f"Bullied for being overweight — now I want to transform and lose {wt()} kg {t()}.",
        f"I want to be fit enough to play with my kids — targeting {wt()} kg loss {t()}.",
        f"My goal is to run a {ru()} before I turn 30 and lose {wt()} kg in the process.",
        f"After a health scare, I'm serious about losing {wt()} kg and running regularly {t()}.",
        f"Dream body, dream life — {wt()} kg down, {mu()}, living healthy {t()}.",
        f"I've been saying 'I'll start Monday' for years — this time I will lose {wt()} kg {t()}.",
    ]
    return random.choice(templates)

FITNESS_STYLES = [
    fitness_formal, fitness_casual, fitness_hinglish, fitness_broken,
    fitness_numeric, fitness_direct, fitness_realistic, fitness_overconfident,
    fitness_vague, fitness_story,
]

# ─────────────────────────────────────────────────────────────────────────────
# Generator
# ─────────────────────────────────────────────────────────────────────────────

DOMAIN_STYLES = {
    "career":    CAREER_STYLES,
    "education": EDUCATION_STYLES,
    "startup":   STARTUP_STYLES,
    "finance":   FINANCE_STYLES,
    "fitness":   FITNESS_STYLES,
}

def generate_domain(domain: str, n_per_style: int = 250) -> list[tuple[str,str]]:
    styles = DOMAIN_STYLES[domain]
    examples = []
    per_style = n_per_style
    for style_fn in styles:
        generated = set()
        attempts  = 0
        while len(generated) < per_style and attempts < per_style * 10:
            text = style_fn().strip()
            text = " ".join(text.split())  # normalise whitespace
            generated.add(text)
            attempts += 1
        
        if len(generated) < per_style:
            base_list = list(generated)
            fillers = ["", "!", ".", "...", " actually", " urgently", " now", " please", " seriously", " soon"]
            var_attempts = 0
            while len(generated) < per_style and len(base_list) > 0 and var_attempts < per_style * 20:
                base = random.choice(base_list)
                filler = random.choice(fillers)
                new_text = f"{base}{filler}".strip()
                generated.add(new_text)
                var_attempts += 1
            
            examples_list = list(generated)
            while len(examples_list) < per_style and len(base_list) > 0:
                examples_list.append(random.choice(base_list))
            for text in examples_list:
                examples.append((text, domain))
        else:
            for text in generated:
                examples.append((text, domain))
    return examples

def main():
    import sys
    sys.path.insert(0, str(Path(__file__).parent))
    from enriched_generators import generate_all_enriched

    N_PER_STYLE = 200  # 5 × 10 × 200 = 10,000 base single-domain
    print(f"Generating dataset v4 (target 20,000+)…\n")
    print(f"  Phase A — single-domain templates ({N_PER_STYLE}/style)…")
    all_rows: list[tuple[str, str]] = []
    for domain in ["education", "startup", "career", "finance", "fitness"]:
        rows = generate_domain(domain, n_per_style=N_PER_STYLE)
        all_rows.extend(rows)
        print(f"    {domain:<12}: {len(rows):,}")

    print("\n  Phase B — enriched (cross-domain, intent, conversational)…")
    enriched = generate_all_enriched()
    all_rows.extend(enriched)
    print(f"    enriched    : {len(enriched):,}")

    # Deduplicate by text (keep first label)
    seen: set[str] = set()
    deduped: list[tuple[str, str]] = []
    for text, label in all_rows:
        key = " ".join(text.lower().split())
        if key in seen:
            continue
        seen.add(key)
        deduped.append((text, label))

    random.shuffle(deduped)

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["text", "label"])
        writer.writerows(deduped)

    total = len(deduped)
    print(f"\n  TOTAL (deduped): {total:,} examples")
    print(f"  Saved to       : {OUTPUT}")

    from collections import Counter
    dist = Counter(r[1] for r in deduped)
    print("\n  Label distribution:")
    for dom in ["education", "startup", "career", "finance", "fitness"]:
        cnt = dist.get(dom, 0)
        print(f"    {dom:<12}: {cnt:,} ({100*cnt/total:.1f}%)")

    if total < 20000:
        print(f"\n  WARNING: below 20,000 target ({total:,}). Increase N_PER_STYLE or enriched counts.")
    else:
        print(f"\n  OK: {total:,} examples meets 20,000+ target.")

if __name__ == "__main__":
    main()
