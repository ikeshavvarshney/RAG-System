"""Score AMU question pairs with the configured embedder to calibrate CACHE_SIMILARITY_THRESHOLD. Run from backend/."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
import numpy as np
from app.ingestion.embedder import embed_queries

DIFFERENT = [
    ("What is the maximum duration of a full-time Ph.D. at AMU?", "What is the maximum duration of a part-time Ph.D. at AMU?"),
    ("How many casual leaves are teachers allowed per year?", "How many earned leaves are teachers allowed per year?"),
    ("What are the hostel dues at Sarojini Naidu Hall?", "What are the mess dues at Sarojini Naidu Hall?"),
    ("Who is eligible for financial assistance to attend international conferences?", "Who is eligible for financial assistance to attend national conferences?"),
    ("What documents are needed for Ph.D. admission?", "What documents are needed for Ph.D. thesis submission?"),
    ("What is the last date for B.Tech admission forms?", "What is the last date for MBBS admission forms?"),
    ("How many casual leaves can non-teaching staff take?", "How many casual leaves can teaching staff take?"),
    ("What is the minimum attendance required for undergraduate exams?", "What is the minimum attendance required for postgraduate exams?"),
    ("What is the maternity leave entitlement at AMU?", "What is the paternity leave entitlement at AMU?"),
    ("Can a Ph.D. supervisor be changed?", "Can a Ph.D. topic be changed?"),
    ("What is the course-work requirement for a Ph.D.?", "Who is exempted from Ph.D. course-work?"),
    ("What is the admission fee for international students?", "What is the admission fee for NRI students?"),
    ("How is the Ph.D. entrance test conducted?", "How is the Ph.D. viva voce conducted?"),
    ("Who approves study leave for teachers?", "Who approves sabbatical leave for teachers?"),
    ("What is the refund policy for hostel fees?", "What is the refund policy for tuition fees?"),
    ("What is the eligibility for M.Tech admission?", "What is the eligibility for M.Sc. admission?"),
    ("What is the dress code in the girls' hostel?", "What are the visiting hours in the girls' hostel?"),
    ("How many seats are there in BA LLB?", "How many seats are there in B.Com?"),
    ("What are the rules for extraordinary leave?", "What are the rules for medical leave?"),
    ("Who is the warden of Sarojini Naidu Hall?", "Who is the provost of Sarojini Naidu Hall?"),
]

SAME = [
    ("What is the maximum duration of a full-time Ph.D. at AMU?", "How long can a full-time PhD at AMU last at most?"),
    ("How much extension can women Ph.D. scholars get to submit their thesis?", "What thesis submission extension is allowed for female PhD scholars?"),
    ("How many casual leaves are teachers allowed per year?", "What is the annual casual leave limit for teachers?"),
    ("What documents are needed for Ph.D. admission?", "Which documents do I need to apply for PhD admission?"),
    ("Who is eligible for financial assistance to attend international conferences?", "Which teachers can get funding to attend international conferences?"),
    ("What are the hostel dues at Sarojini Naidu Hall?", "How much are the Sarojini Naidu Hall hostel charges?"),
    ("Can a Ph.D. supervisor be changed?", "Is it possible to change my PhD supervisor?"),
    ("What is the maternity leave entitlement at AMU?", "How much maternity leave does AMU allow?"),
    ("What is the minimum attendance required for undergraduate exams?", "What attendance do undergraduates need to sit exams?"),
    ("How is the Ph.D. viva voce conducted?", "What is the procedure for the PhD viva?"),
    ("Who approves study leave for teachers?", "Which authority sanctions study leave for teaching staff?"),
    ("What is the refund policy for hostel fees?", "Can I get my hostel fees refunded?"),
]


def scores(pairs):
    texts = sorted({t for pair in pairs for t in pair})
    vectors = dict(zip(texts, embed_queries(texts)))
    out = []
    for a, b in pairs:
        va, vb = np.array(vectors[a]), np.array(vectors[b])
        out.append((float(va @ vb / (np.linalg.norm(va) * np.linalg.norm(vb))), a, b))
    return sorted(out, reverse=True)


for name, pairs in (("DIFFERENT (must not hit)", DIFFERENT), ("SAME (should hit)", SAME)):
    print(f"\n{name}")
    for score, a, b in scores(pairs):
        print(f"{score:.4f}  {a}  |  {b}")
