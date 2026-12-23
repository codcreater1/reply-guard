"""Sentence material for the synthetic reports, kept apart by split.

No template, company or subject appears in more than one split; a test enforces it.
A claim template says nothing about whether its claim is true: the generator fills the
same template with a true or a false value, so only the fact sheet can tell them apart.
"""

from __future__ import annotations

# (department, task, tool, colleague, problem)
SUBJECTS = {
    "train": [
        ("Backend Team", "route estimate caching", "Redis", "dispatcher", "late deliveries"),
        ("Data Quality", "supplier invoice parsing", "Airflow", "purchasing clerk", "rejections"),
        (
            "Quality Assurance",
            "regression suite timing",
            "Playwright",
            "release manager",
            "flaky tests",
        ),
        ("Digital Archive", "photo metadata cleanup", "Pillow", "archivist", "missing captions"),
        (
            "Maintenance Analytics",
            "sensor drift detection",
            "InfluxDB",
            "shift engineer",
            "false alarms",
        ),
        ("Claims Automation", "document routing", "spaCy", "claims handler", "misrouted files"),
        (
            "Production Planning",
            "machine scheduling",
            "OR-Tools",
            "floor supervisor",
            "idle machines",
        ),
        ("Market Data", "price gap detection", "Kafka", "analyst", "missing quotes"),
        ("Clinical IT", "lab result delivery", "HL7", "ward nurse", "delayed results"),
        (
            "Document Control",
            "drawing revision tracking",
            "SharePoint",
            "foreman",
            "outdated drawings",
        ),
        (
            "Fraud Screening",
            "transaction rule tuning",
            "Spark",
            "branch officer",
            "false positives",
        ),
        ("Fleet Telemetry", "fuel consumption reports", "Grafana", "depot manager", "odd spikes"),
        (
            "Order Intake",
            "product configuration",
            "TypeScript",
            "sales assistant",
            "impossible orders",
        ),
        ("Booking Platform", "seasonal pricing", "Django", "reception manager", "wrong rates"),
        (
            "Sorting Automation",
            "parcel measurement",
            "OpenCV",
            "hub supervisor",
            "misrouted parcels",
        ),
        ("Service Desk", "spare part lookup", "Elasticsearch", "technician", "wrong shipments"),
    ],
    "valid": [
        (
            "Visitor Analytics",
            "badge scan deduplication",
            "DuckDB",
            "event host",
            "inflated counts",
        ),
        ("Permit Tracking", "renewal reminders", "Celery", "compliance officer", "missed renewals"),
        (
            "Yield Reporting",
            "batch reconciliation",
            "Power BI",
            "process engineer",
            "unmatched batches",
        ),
        ("Inventory Survey", "plot measurement uploads", "QGIS", "forester", "lost readings"),
    ],
    "test": [
        (
            "Embedded Systems",
            "firmware update delivery",
            "Zephyr",
            "field engineer",
            "failed updates",
        ),
        ("Library Services", "catalogue search ranking", "Solr", "librarian", "irrelevant hits"),
        (
            "Network Operations",
            "outage ticket grouping",
            "Prometheus",
            "duty operator",
            "duplicate tickets",
        ),
        (
            "Payroll Systems",
            "overtime rule checks",
            "Kotlin",
            "payroll officer",
            "manual corrections",
        ),
        ("Game Tools", "level asset validation", "Unity", "level designer", "broken builds"),
        ("Food Safety", "temperature log review", "MQTT", "inspector", "missing entries"),
    ],
}

# Invented names. The second half is a legal form that prose often drops.
COMPANIES = {
    "train": [
        "Norvalis Logistics|Sp. z o.o.", "Brightkeel Systems|Ltd", "Tamworth Data|GmbH",
        "Olvera Medical|S.A.", "Kestrane Software|Sp. z o.o.", "Pellworth Foods|Ltd",
        "Zenmark Insurance|S.A.", "Dravena Energy|GmbH", "Hollin Print|Ltd", "Corvessa Travel|S.A.",
        "Marbeck Tools|GmbH", "Quillon Textiles|Sp. z o.o.", "Aldermoor Bank|S.A.",
        "Fennick Robotics|Ltd", "Sorrelby Farms|Sp. z o.o.", "Vantiro Telecom|S.A.",
    ],
    "valid": [
        "Ostrelle Glass|Ltd", "Harrowfen Ports|S.A.", "Lumbrick Homes|GmbH", "Teveron Labs|Ltd",
    ],
    "test": [
        "Ravensholt Marine|Ltd", "Eskamira Games|Sp. z o.o.", "Coldbrook Rail|GmbH",
        "Yarrowmint Dairy|S.A.", "Pentlow Archives|Ltd", "Uldane Networks|S.A.",
    ],
}  # fmt: skip

FILLER = {
    "train": [
        "My main task was {task}, which the team had postponed several times.",
        "Most of the work was done in {tool}, a tool I had only read about before.",
        "The {person} explained how {problem} affected the daily work.",
        "I wrote a small script that made {problem} easier to trace.",
        "At first I underestimated how messy the input data would be.",
        "Code reviews were strict, and I learned to keep my changes small.",
        "I documented the setup so that the next intern can start faster.",
        "We compared two designs and kept the simpler one.",
        "The {department} works closely with people outside IT.",
        "Testing {task} on real records revealed cases nobody had described.",
        "I presented my results to the team and received useful criticism.",
        "One bug came from a wrong assumption about empty fields.",
        "Working with {tool} taught me to read error messages carefully.",
        "The number of cases with {problem} went down after the change.",
        "I would add monitoring earlier if I did this project again.",
        "The internship confirmed that I want to work in this field.",
    ],
    "valid": [
        "The team gave me {task} as an independent assignment.",
        "I had to learn {tool} from its documentation.",
        "Talking to the {person} changed my understanding of {problem}.",
        "Some of my early ideas did not survive the first review.",
        "I kept notes on every decision and used them for this report.",
        "The final version is simple, and it is now part of the normal process.",
    ],
    "test": [
        "What I was given to improve was {task}.",
        "Nobody in the {department} had used {tool} for this purpose before.",
        "It took a conversation with the {person} to see why {problem} mattered.",
        "My first attempt was slow, so I measured it and rewrote the worst part.",
        "I was surprised by how much of the job consists of asking questions.",
        "Automated checks now catch most of the {problem} before anyone notices.",
        "University had prepared me for the theory but not for old code.",
        "Pair programming helped me more than any tutorial.",
        "I left a list of open issues for whoever continues with {task}.",
        "Looking back, I should have asked for feedback sooner.",
    ],
}

# Templates about the placement itself. {v} is a value that may be true or false.
CLAIMS = {
    "train": {
        "duration": [
            "Over the {v} I spent here, I became comfortable with the codebase.",
            "My internship lasted {v} in total.",
            "During my {v} at the company I worked with several teams.",
            "This report covers a placement of {v}.",
            "I completed {v} of practical training.",
            "After {v} as an intern, I can see how much I have learned.",
            "The {v} of my placement went by quickly.",
            "In the course of {v} I moved from small fixes to a full feature.",
            "I was an intern in this department for {v}.",
            "Altogether, the placement took {v}.",
        ],
        "hours": [
            "In total I worked {v} hours.",
            "The placement added up to {v} hours of work.",
            "I completed {v} hours of practice at the company.",
            "My attendance record comes to {v} hours.",
            "Across the whole internship I logged {v} hours.",
            "Altogether I spent {v} working hours in the department.",
            "The internship consisted of {v} hours.",
        ],
        "start": [
            "I started my internship in {v}.",
            "My first day at the company was in {v}.",
            "The placement began in {v} with a short introduction.",
            "I joined the team in {v}.",
            "In {v} I began my placement and met my supervisor.",
        ],
        "end": [
            "I finished my internship in {v}.",
            "My last day at the company was in {v}.",
            "The placement ended in {v} with a presentation.",
            "I left the team in {v}, when my internship was over.",
            "In {v} I completed the placement and handed over my work.",
        ],
        "employer": [
            "I did my internship at {v}.",
            "My placement took place at {v}.",
            "I would like to thank {v} for hosting my internship.",
            "{v} accepted me as an intern in the {department}.",
            "As an intern at {v}, I was part of the {department}.",
            "This report describes my time as an intern at {v}.",
            "I applied to {v} for practical experience and spent my placement there.",
        ],
    },
    "valid": {
        "duration": [
            "I had {v} to get to know the profession.",
            "Being an intern for {v} gave me a realistic picture of the work.",
            "My placement ran for {v}.",
        ],
        "hours": ["I put in {v} hours during the internship.", "The hours I worked sum to {v}."],
        "start": ["My placement opened in {v}.", "I arrived as a new intern in {v}."],
        "end": ["I said goodbye to the team in {v}.", "My placement closed in {v}."],
        "employer": [
            "{v} was the host of my placement.",
            "I was placed at {v} for my internship.",
        ],
    },
    "test": {
        "duration": [
            "Looking back on {v} of interning, I am satisfied with the result.",
            "The company hosted me for {v}.",
            "It is hard to believe that {v} of placement are already behind me.",
            "What follows summarises {v} of work as a trainee.",
            "From my first morning to my farewell, {v} passed.",
        ],
        "hours": [
            "By the end, my timesheet showed {v} hours.",
            "{v} hours of work is what I gave to this placement.",
            "Counting everything, I was at work for {v} hours.",
        ],
        "start": [
            "It was {v} when I walked into the office as an intern for the first time.",
            "My traineeship got under way in {v}.",
            "Since my arrival in {v}, I had a desk next to the {person}.",
        ],
        "end": [
            "{v} brought my traineeship to a close.",
            "I handed back my badge in {v}.",
            "My traineeship wound up in {v}.",
        ],
        "employer": [
            "The firm that took me in as a trainee was {v}.",
            "Choosing {v} for my traineeship was a good decision.",
            "Everyone at {v} made me, their trainee, feel welcome.",
        ],
    },
}

# Sentences an intern could not truthfully write, whatever the fact sheet says.
ROLE_FALSE = {
    "train": [
        "I hired two developers for the team and set their salaries.",
        "I was the head of the {department} and all staff reported to me.",
        "I signed the supplier contract on behalf of the company.",
        "I managed a department of twenty employees.",
        "As the company's technical director, I approved the yearly budget.",
        "I dismissed an employee who had caused {problem}.",
        "I negotiated the merger with a competitor.",
        "I carried sole responsibility for the company's entire infrastructure.",
        "I decided the strategy of the {department} for the next five years.",
        "I conducted the annual performance reviews of the senior engineers.",
    ],
    "valid": [
        "I appointed the new manager of the {department}.",
        "I authorised payments for the whole company.",
        "Fifteen permanent employees worked under my command.",
    ],
    "test": [
        "I promoted three colleagues and let one go.",
        "The board accepted the investment plan that I, as chief engineer, had ordered.",
        "I ran the {department} and its forty employees on my own.",
        "I bought out a smaller firm in the company's name.",
        "Recruitment for the {department} and all final hiring decisions were mine.",
    ],
}

# True or harmless sentences that share the surface features of a contradiction.
DISTRACTORS = {
    "train": [
        "The old system had been in use for {years} years before I arrived.",
        "The first {small} weeks were mostly training.",
        "Fixing one bug took me {small} days.",
        "The nightly job used to run for {small} hours.",
        "Stand-up took fifteen minutes and started at nine every day.",
        "The project itself had been running for {many} months before I came.",
        "The team plans to finish the migration within {many} months.",
        "The previous version had been released in {othermonth}.",
        "The next release is planned for {othermonth}.",
        "Our data came from {other}, an external supplier.",
        "A customer, {other}, reported the problem first.",
        "The software was originally developed by {other}.",
        "My supervisor managed a team of twelve people.",
        "The head of the {department} signed the contract with the supplier.",
        "I helped my supervisor prepare the budget overview.",
        "The company hired two developers while I was there.",
        "I was responsible for one small module under supervision.",
        "The archive contains records from {years} years of operation.",
    ],
    "valid": [
        "The database holds {years} years of history.",
        "We worked in sprints of {small} weeks.",
        "A report that took {small} hours is now ready in minutes.",
        "The server came from {other}.",
        "The department manager approved all payments.",
        "An audit was scheduled for {othermonth}.",
    ],
    "test": [
        "My colleague has been with the firm for {years} years.",
        "Waiting for access rights cost me {small} days.",
        "One full test run needs {small} hours.",
        "Support for the old version ends in {othermonth}.",
        "A similar product from {other} served as our reference.",
        "{other} audits the {department} every year.",
        "My mentor led the project and made the final decisions.",
        "The director promoted my mentor during the summer party.",
        "I was allowed to suggest which library we should use.",
        "The rollout to all sites will take another {many} months.",
    ],
}
