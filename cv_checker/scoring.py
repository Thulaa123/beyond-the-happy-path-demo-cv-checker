"""The score. Plain rules in code, so the same CV always gets the same score.

The rules follow common advice from university and public career services (see README).
How many points each rule gets is our own choice. Change it here.
"""
import re

SECTIONS = {
    "education": r"education|academic|qualifications",
    "experience": r"experience|employment|internships?|volunteer(ing)?|work history",
    "projects": r"projects?",
    "skills": r"skills|technologies|technical",
}
# PDF tools store the bullet dot in many ways, so any odd symbol at the start of a line counts.
BULLET = re.compile(r"^(?:[^\w\s\"'\u2018\u201c(\[+#<&@$/|]+|o(?=\s))\s*(?=\w|[(\"'])")
LONELY = re.compile(r"^(?:[^\w\s\"'\u2018\u201c(\[+#<&@$/|]|o)$")
WEAK = re.compile(r"^(i\b|my\b|worked (on|with)|helped|responsible for|in charge of|made|did|was |involved in|assisted|"
                  r"participated|tasked with|duties)", re.I)
VERBS = set("""built build led lead wrote write cut ran run won win taught teach began grew grow drove drive set
sold sell shipped ship oversaw oversee design develop create manage organise organize analyse analyze test deploy
automate reduce improve launch present research train mentor maintain implement fix coordinate plan""".split())
CLICHES = re.compile(r"hard[- ]?working|team player|passion(ate)? (for|about)|fast learner|learn fast|give my best|"
                     r"go-getter|think outside the box|detail[- ]oriented|self[- ]motivated|highly motivated", re.I)
PERSONAL = {
    "date of birth or age": r"date of birth|\bd\.?o\.?b\b|^\s*age\s*[:\-]",
    "marital status": r"(marital|civil) status",
    "religion": r"^\s*religion\s*[:\-]",
    "gender": r"^\s*(gender|sex)\s*[:\-]",
    "nationality or race": r"^\s*(nationality|race|ethnicity)\s*[:\-]",
    "national ID number": r"\bN\.?I\.?C\b|\b\d{9}[VvXx]\b|national id",
}


def _heading(line):
    """Return the section name if this short line looks like a heading."""
    if BULLET.match(line) or len(line.split()) > 5 or re.search(r"[,.|@\d]", line):
        return None
    if not (line.isupper() or line.istitle() or line.endswith(":") or len(line.split()) <= 3):
        return None
    return next((name for name, rule in SECTIONS.items() if re.search(rf"\b({rule})\b", line, re.I)), None)


def _lines(text):
    """Clean lines. Some PDFs put the bullet dot alone on a line, so join it to the next one."""
    out, dot = [], ""
    for line in filter(None, (x.replace("\u200b", "").strip() for x in text.splitlines())):
        if LONELY.match(line):
            dot = "- "
        else:
            out.append(dot + line)
            dot = ""
    return out


def _is_strong(bullet):
    first = re.sub(r"\W", "", bullet.split()[0]).lower()
    return not WEAK.match(bullet) and (first in VERBS or first.endswith("ed"))


def _bullets(lines):
    """Collect bullet points. A PDF can break one bullet over several lines, so join them again."""
    found, is_open = [], False
    for line in lines:
        if BULLET.match(line):
            found.append(BULLET.sub("", line))
            is_open = True
        elif is_open and re.match(r"[a-z(0-9]", line) and not found[-1].endswith("."):
            found[-1] += " " + line
        else:
            is_open = False
    if not found:  # some PDFs lose the dots, so look for lines that read like a bullet point
        found = [x for x in lines if len(x.split()) >= 4 and (_is_strong(x) or WEAK.match(x))
                 and not re.match(r"i\b|my\b", x, re.I)]
    return found


def score(text, pages=1):
    lines = _lines(text)
    sections = {name for name in map(_heading, lines) if name}
    bullets = _bullets(lines)
    words = len(text.split())
    numbered = [b for b in bullets if re.search(r"\d", b)]
    strong = [b for b in bullets if _is_strong(b)]
    long_ones = [b for b in bullets if len(b.split()) > 30]
    cliches = sorted({m.group(0).lower() for m in CLICHES.finditer(text)})
    email = bool(re.search(r"[\w.+-]+@[\w-]+\.\w+", text))
    phone = bool(re.search(r"(?<!\d)\+?\d[\d\s()-]{7,16}\d(?!\d)", " ".join(lines[:12])))
    link = bool(re.search(r"github|gitlab|linkedin|behance|https?://|www\.", text, re.I))
    share = lambda part: len(part) / len(bullets) if bullets else 0

    parts = []

    def add(area, points, most, why):
        parts.append({"area": area, "points": round(points), "out_of": most, "why": why})

    gone = [n for n, ok in (("email", email), ("phone number", phone), ("GitHub, LinkedIn or portfolio link", link)) if not ok]
    add("Contact details", 4 * email + 3 * phone + 3 * link, 10, "Missing: " + ", ".join(gone) if gone else "All there")
    practice = bool(sections & {"projects", "experience"})
    gone = [n for n in ("education", "skills") if n not in sections] + ([] if practice else ["projects or experience"])
    add("Sections", 6 * ("education" in sections) + 6 * ("skills" in sections) + 8 * practice, 20,
        "Missing: " + ", ".join(gone) if gone else "All there")
    add("Results with numbers", 30 * min(1, share(numbered) / 0.5), 30,
        f"{len(numbered)} of {len(bullets)} bullet points have a number. Full points from half." if bullets else "No bullet points found")
    add("Strong first words", 20 * share(strong), 20,
        f"{len(strong)} of {len(bullets)} bullet points start with a strong action verb" if bullets else "No bullet points found")
    fits = 10 if 200 <= words <= 800 and pages <= 2 else 5 if 120 <= words <= 1000 and pages <= 2 else 0
    add("Length", fits, 10, f"{words} words, {pages} page(s). Aim for 200 to 800 words on one or two pages.")
    add("Clear language", 5 * (not cliches) + 5 * (bool(bullets) and not long_ones), 10,
        "; ".join(filter(None, ["Empty phrases: " + ", ".join(cliches) if cliches else "",
                                f"{len(long_ones)} bullet point(s) over 30 words" if long_ones else "",
                                "" if bullets else "No bullet points found"])) or "Good")
    return {
        "score": sum(p["points"] for p in parts), "out_of": 100, "breakdown": parts,
        "weak_lines": [b[:160] for b in bullets if b not in strong][:5],
        "lines_without_a_number": [b[:160] for b in bullets if b not in numbered][:5],
        "personal_details_found": [n for n, rule in PERSONAL.items() if re.search(rule, text, re.I | re.M)],
    }
