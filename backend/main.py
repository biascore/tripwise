import json
import math
import os
import re
import sqlite3
from datetime import date, datetime, timedelta
import httpx
from pathlib import Path

from fastapi import FastAPI, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from passlib.context import CryptContext
from jose import jwt
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

app = FastAPI(title="Tripwise AI")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Auth ─────────────────────────────────────────────────────────────────────
DB_PATH = Path(__file__).resolve().parent / "tripwise.db"
JWT_SECRET = os.environ.get("JWT_SECRET", "tripwise-dev-secret")
JWT_ALGO = "HS256"
JWT_EXPIRE_DAYS = 7
pwd_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")


def _db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def _init_db():
    conn = _db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            first_name TEXT NOT NULL,
            last_name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            hashed_password TEXT NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS saved_itineraries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_email TEXT NOT NULL,
            state TEXT NOT NULL,
            query TEXT NOT NULL,
            stops_json TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()


def _require_user(authorization: str) -> str:
    try:
        token = authorization.removeprefix("Bearer ")
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGO])
        return payload["sub"]
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid or expired token")


_init_db()


class RegisterRequest(BaseModel):
    first_name: str
    last_name: str
    email: str
    password: str


class LoginRequest(BaseModel):
    email: str
    password: str


class AuthResponse(BaseModel):
    token: str
    first_name: str
    last_name: str
    email: str


def _make_token(email: str) -> str:
    exp = datetime.utcnow() + timedelta(days=JWT_EXPIRE_DAYS)
    return jwt.encode({"sub": email, "exp": exp}, JWT_SECRET, algorithm=JWT_ALGO)


@app.post("/api/auth/register", response_model=AuthResponse)
def register(req: RegisterRequest):
    conn = _db()
    try:
        conn.execute(
            "INSERT INTO users (first_name, last_name, email, hashed_password) VALUES (?, ?, ?, ?)",
            (req.first_name, req.last_name, req.email, pwd_ctx.hash(req.password))
        )
        conn.commit()
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=400, detail="Email already registered")
    finally:
        conn.close()
    return AuthResponse(
        token=_make_token(req.email),
        first_name=req.first_name,
        last_name=req.last_name,
        email=req.email,
    )


@app.post("/api/auth/login", response_model=AuthResponse)
def login(req: LoginRequest):
    conn = _db()
    user = conn.execute("SELECT * FROM users WHERE email = ?", (req.email,)).fetchone()
    conn.close()
    if not user or not pwd_ctx.verify(req.password, user["hashed_password"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    return AuthResponse(
        token=_make_token(req.email),
        first_name=user["first_name"],
        last_name=user["last_name"],
        email=req.email,
    )


# ── Saved itineraries ────────────────────────────────────────────────────────

class SaveItineraryRequest(BaseModel):
    state: str
    query: str
    stops: list


@app.post("/api/itineraries")
def save_itinerary(req: SaveItineraryRequest, authorization: str = Header(...)):
    email = _require_user(authorization)
    conn = _db()
    conn.execute(
        "INSERT INTO saved_itineraries (user_email, state, query, stops_json, created_at) VALUES (?, ?, ?, ?, ?)",
        (email, req.state, req.query, json.dumps(req.stops), datetime.utcnow().isoformat())
    )
    conn.commit()
    row_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
    conn.close()
    return {"id": row_id}


@app.get("/api/itineraries")
def list_itineraries(authorization: str = Header(...)):
    email = _require_user(authorization)
    conn = _db()
    rows = conn.execute(
        "SELECT id, state, query, stops_json, created_at FROM saved_itineraries WHERE user_email = ? ORDER BY created_at DESC",
        (email,)
    ).fetchall()
    conn.close()
    return [
        {
            "id": r["id"],
            "state": r["state"],
            "query": r["query"],
            "stops": json.loads(r["stops_json"]),
            "created_at": r["created_at"],
        }
        for r in rows
    ]


@app.delete("/api/itineraries/{itin_id}")
def delete_itinerary(itin_id: int, authorization: str = Header(...)):
    email = _require_user(authorization)
    conn = _db()
    conn.execute("DELETE FROM saved_itineraries WHERE id = ? AND user_email = ?", (itin_id, email))
    conn.commit()
    conn.close()
    return {"ok": True}


# ── Locations ─────────────────────────────────────────────────────────────────
LOCATIONS_PATH = Path(__file__).resolve().parent.parent / "tripwise" / "src" / "lib" / "data" / "locations.json"

locations: list[dict] = []
corpus: list[str] = []
vectorizer: TfidfVectorizer | None = None
tfidf_matrix = None

DAY_NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

OSRM_BASE = "http://router.project-osrm.org"
DAY_START_HOUR = 8.0
DAY_END_HOUR = 19.0

INTENT_KEYWORDS = {
    "budget":    {"keys": ["budget", "cheap", "free", "affordable", "low cost", "inexpensive"], "field": "cost"},
    "hidden":    {"keys": ["hidden", "offbeat", "unique", "secret", "unexplored", "lesser known"], "field": "hidden_gem"},
    "adventure": {"keys": ["adventure", "thrill", "trek", "hiking", "rafting", "sport", "adrenaline"], "field": "category", "value": "adventure"},
    "spiritual": {"keys": ["spiritual", "temple", "peace", "meditation", "holy", "sacred", "religious", "prayer"], "field": "category", "value": "spiritual"},
    "heritage":  {"keys": ["heritage", "history", "old", "ancient", "fort", "palace", "monument", "ruins"], "field": "category", "value": "heritage"},
    "nature":    {"keys": ["nature", "scenic", "green", "wildlife", "forest", "lake", "mountain", "waterfall", "garden"], "field": "category", "value": "nature"},
    "cultural":  {"keys": ["culture", "art", "craft", "museum", "dance", "music", "tradition", "folk", "festival"], "field": "category", "value": "cultural"},
    "quick":     {"keys": ["quick", "short", "brief", "hour", "fast"], "field": "duration"},
    "full_day":  {"keys": ["full day", "long", "immersive", "whole day", "daylong"], "field": "duration_long"},
}

WORD_TO_NUM = {
    "one": 1, "two": 2, "three": 3, "four": 4,
    "five": 5, "six": 6, "seven": 7, "a": 1, "single": 1,
}


# ── Geo helpers ──────────────────────────────────────

def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(dlon / 2) ** 2
    )
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def parse_time(t: str) -> float:
    parts = t.split(":")
    return int(parts[0]) + int(parts[1]) / 60.0


def loc_opens(loc: dict) -> float:
    return parse_time(loc["opening_time"])


def loc_closes(loc: dict) -> float:
    return parse_time(loc["closing_time"])


def fetch_osrm_table(locs: list[dict]) -> tuple[list[list[float]], list[list[float]]]:
    coords = ";".join(f"{loc['long']},{loc['lat']}" for loc in locs)
    url = f"{OSRM_BASE}/table/v1/driving/{coords}?annotations=duration,distance"
    try:
        resp = httpx.get(url, timeout=10.0)
        data = resp.json()
        if data.get("code") == "Ok":
            dists = data["distances"]
            durs = data["durations"]
            return dists, durs
    except Exception:
        pass
    n = len(locs)
    dists = [[0.0] * n for _ in range(n)]
    durs = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(n):
            if i != j:
                d = haversine_km(locs[i]["lat"], locs[i]["long"], locs[j]["lat"], locs[j]["long"])
                dists[i][j] = d * 1000
                durs[i][j] = d / 50.0 * 3600
    return dists, durs


# ── Nearest-neighbor route optimizer (uses real durations) ──

def optimize_route(locs: list[dict], dur_matrix: list[list[float]]) -> tuple[list[dict], list[int]]:
    if len(locs) <= 1:
        return locs, list(range(len(locs)))
    n = len(locs)

    # Start with the earliest-closing location to avoid missing it
    start = min(range(n), key=lambda i: loc_closes(locs[i]))
    remaining = [i for i in range(n) if i != start]
    order = [start]
    clock = max(DAY_START_HOUR, loc_opens(locs[start]))

    while remaining:
        last = order[-1]
        best = None
        best_cost = float("inf")
        for i in remaining:
            travel_hrs = dur_matrix[last][i] / 3600.0
            arrive = clock + travel_hrs
            opens_at = loc_opens(locs[i])
            closes_at = loc_closes(locs[i])
            if arrive < opens_at:
                arrive = opens_at
            # Penalize arriving after closing heavily
            late = max(0, arrive - closes_at)
            cost = travel_hrs + late * 10
            if cost < best_cost:
                best_cost = cost
                best = i
        order.append(best)
        remaining.remove(best)
        travel_hrs = dur_matrix[last][best] / 3600.0
        arrive = clock + travel_hrs
        arrive = max(arrive, loc_opens(locs[best]))
        clock = arrive + locs[best]["average_duration"]

    return [locs[i] for i in order], order


# ── Day scheduler ────────────────────────────────────

def _is_closed_on(loc: dict, visit_date: date | None) -> bool:
    if not visit_date:
        return False
    closed_days = loc.get("closed_days", [])
    if not closed_days:
        return False
    weekday_name = DAY_NAMES[visit_date.weekday()]
    return weekday_name in closed_days


def _schedule_core(
    stops: list[dict],
    order: list[int],
    dist_matrix: list[list[float]],
    dur_matrix: list[list[float]],
    max_days: int | None = None,
) -> list[dict]:
    schedule = []
    day = 1
    clock = DAY_START_HOUR
    prev_idx: int | None = None

    for k, stop in enumerate(stops):
        idx = order[k]
        opens = loc_opens(stop)
        closes = loc_closes(stop)
        dur = stop["average_duration"]

        if prev_idx is not None:
            travel_sec = dur_matrix[prev_idx][idx]
            travel_dist_m = dist_matrix[prev_idx][idx]
        else:
            travel_sec = 0.0
            travel_dist_m = 0.0

        travel_hrs = travel_sec / 3600.0
        travel_km = travel_dist_m / 1000.0
        arrive = clock + travel_hrs

        if arrive < opens:
            arrive = opens

        depart = arrive + dur
        fits_today = depart <= DAY_END_HOUR and depart <= closes

        if not fits_today and prev_idx is not None:
            day += 1
            if max_days and day > max_days:
                break
            clock = DAY_START_HOUR
            arrive = max(DAY_START_HOUR, opens)
            depart = arrive + dur

        schedule.append({
            "loc": stop,
            "idx": idx,
            "day": day,
            "arrive": round(arrive, 2),
            "depart": round(depart, 2),
            "travel_km": round(travel_km, 1),
            "travel_hrs": round(travel_hrs, 2),
        })

        clock = depart
        prev_idx = idx

    return schedule


def schedule_days(
    stops: list[dict],
    order: list[int],
    dist_matrix: list[list[float]],
    dur_matrix: list[list[float]],
    max_days: int | None = None,
    start_date: date | None = None,
) -> list[dict]:
    schedule = _schedule_core(stops, order, dist_matrix, dur_matrix, max_days)

    # Post-pass: resolve closed-day conflicts
    if start_date and len(schedule) > 1:
        changed = False
        for i, entry in enumerate(schedule):
            visit = start_date + timedelta(days=entry["day"] - 1)
            if not _is_closed_on(entry["loc"], visit):
                continue
            # Try swapping with a location on a different day
            resolved = False
            for j, other in enumerate(schedule):
                if i == j or other["day"] == entry["day"]:
                    continue
                other_visit = start_date + timedelta(days=other["day"] - 1)
                if (not _is_closed_on(entry["loc"], other_visit)
                        and not _is_closed_on(other["loc"], visit)):
                    entry["day"], other["day"] = other["day"], entry["day"]
                    resolved = True
                    changed = True
                    break
            # No swap partner — move to next open day
            if not resolved:
                new_day = entry["day"] + 1
                while _is_closed_on(entry["loc"], start_date + timedelta(days=new_day - 1)):
                    new_day += 1
                entry["day"] = new_day
                changed = True

        if changed:
            schedule.sort(key=lambda e: e["day"])
            # Re-run full scheduling logic on the new order
            new_stops = [e["loc"] for e in schedule]
            new_indices = [e["idx"] for e in schedule]
            new_order = list(range(len(new_stops)))
            # Build a local index map for the matrix lookups
            n = len(new_stops)
            local_dist = [[0.0] * n for _ in range(n)]
            local_dur = [[0.0] * n for _ in range(n)]
            for a in range(n):
                for b in range(n):
                    local_dist[a][b] = dist_matrix[new_indices[a]][new_indices[b]]
                    local_dur[a][b] = dur_matrix[new_indices[a]][new_indices[b]]
            # Re-schedule without post-pass to avoid recursion
            schedule = _schedule_core(new_stops, new_order, local_dist, local_dur, max_days)

    return schedule


# ── TF-IDF / scoring ────────────────────────────────

def build_doc(loc: dict) -> str:
    parts = [
        loc["name"],
        loc["description"],
        loc["tags"].replace("_", " ").replace(",", " "),
        loc["category"],
    ]
    if loc.get("hidden_gem"):
        parts.append("hidden gem offbeat unique")
    if loc["average_cost"] == 0:
        parts.append("free budget no cost")
    elif loc["average_cost"] < 200:
        parts.append("budget affordable cheap low cost")
    if loc["average_duration"] <= 2:
        parts.append("quick short brief")
    elif loc["average_duration"] >= 6:
        parts.append("full day long immersive")
    return " ".join(parts).lower()


def load_data():
    global locations, corpus, vectorizer, tfidf_matrix
    with open(LOCATIONS_PATH) as f:
        locations = json.load(f)
    corpus = [build_doc(loc) for loc in locations]
    vectorizer = TfidfVectorizer(stop_words="english", max_features=5000)
    tfidf_matrix = vectorizer.fit_transform(corpus)


@app.on_event("startup")
def startup():
    load_data()


# ── Models ───────────────────────────────────────────

class ItineraryRequest(BaseModel):
    query: str
    state: str
    max_stops: int = 7
    start_date: str | None = None
    num_days: int | None = None


class Stop(BaseModel):
    name: str
    state: str
    score: float
    reason: str
    detail: str = ""
    day: int
    day_label: str = ""
    arrive: str
    depart: str
    travel_km: float
    travel_min: int
    warning: str = ""


class ItineraryResponse(BaseModel):
    stops: list[Stop]
    total_days: int
    total_cost: float
    total_distance_km: float
    total_travel_hrs: float


class RescheduleRequest(BaseModel):
    names: list[str]
    state: str
    start_date: str | None = None


class OptimizeRequest(BaseModel):
    names: list[str]
    state: str
    query: str = ""
    start_date: str | None = None


def detect_intents(query: str) -> list[str]:
    q = query.lower()
    found = []
    for intent, cfg in INTENT_KEYWORDS.items():
        if any(k in q for k in cfg["keys"]):
            found.append(intent)
    return found


def parse_budget_cap(query: str) -> float | None:
    m = re.search(r'(?:under|below|max|within|budget of)\s*(?:₹|rs\.?|inr)?\s*(\d[\d,]*)', query.lower())
    if m:
        return float(m.group(1).replace(",", ""))
    return None


def parse_hour_limit(query: str) -> float | None:
    m = re.search(r'(\d+(?:\.\d+)?)\s*(?:hour|hours|hrs|hr)\b', query.lower())
    if m:
        return float(m.group(1))
    if "half day" in query.lower() or "half-day" in query.lower():
        return 5.0
    return None


def detect_time_pref(query: str) -> str | None:
    q = query.lower()
    if any(w in q for w in ["morning", "early", "sunrise", "dawn"]):
        return "morning"
    if any(w in q for w in ["evening", "sunset", "night", "late", "dusk"]):
        return "evening"
    if any(w in q for w in ["afternoon", "midday", "lunch"]):
        return "afternoon"
    return None


def tag_match_score(query: str, loc: dict) -> tuple[float, list[str]]:
    q_words = set(re.findall(r'[a-z]{3,}', query.lower()))
    tags = set(loc["tags"].replace("-", "_").split(","))
    tag_words = set()
    for t in tags:
        for part in t.split("_"):
            if len(part) >= 3:
                tag_words.add(part)
    matches = q_words & tag_words
    if not matches:
        return 0.0, []
    score = len(matches) * 0.15
    return score, [f"tagged: {', '.join(sorted(matches)[:2])}"]


def _first_two_sentences(loc: dict) -> str:
    sentences = re.split(r'(?<=[.!])\s+', loc["description"].strip())
    return ". ".join(s.rstrip(".") for s in sentences[:2]) + "."


def _top_tags(loc: dict, n: int = 3) -> list[str]:
    return [t.replace("_", " ") for t in loc["tags"].split(",")[:n]]


def build_reason(loc: dict, signals: list[str]) -> tuple[str, str]:
    reason = "; ".join(signals[:3]) if signals else f"{loc['category']} experience"
    detail = _first_two_sentences(loc)
    return reason, detail


def build_location_reason(loc: dict) -> tuple[str, str]:
    highlights = _top_tags(loc, 3)
    if loc.get("hidden_gem"):
        reason = f"Hidden gem — {', '.join(highlights)}"
    else:
        reason = f"Known for {', '.join(highlights)}"
    detail = _first_two_sentences(loc)
    return reason, detail


def score_location(
    loc: dict,
    intents: list[str],
    sim: float,
    query: str,
    budget_cap: float | None,
    hour_limit: float | None,
    time_pref: str | None,
    day_limit: int | None,
) -> tuple[float, list[str]]:
    score = sim
    signals: list[str] = []

    # Intent-based boosts
    for intent in intents:
        cfg = INTENT_KEYWORDS[intent]
        field = cfg["field"]
        if field == "cost":
            if loc["average_cost"] == 0:
                score += 0.35
                signals.append("free entry")
            elif loc["average_cost"] < 200:
                score += 0.2
                signals.append(f"budget-friendly (₹{int(loc['average_cost'])})")
        elif field == "hidden_gem":
            if loc.get("hidden_gem"):
                score += 0.4
                signals.append("lesser-known hidden gem")
        elif field == "category":
            if loc["category"] == cfg["value"]:
                score += 0.35
                signals.append(f"{loc['category']} experience")
        elif field == "duration":
            if loc["average_duration"] <= 2:
                score += 0.2
                signals.append(f"quick {loc['average_duration']}h visit")
        elif field == "duration_long":
            if loc["average_duration"] >= 5:
                score += 0.2
                signals.append(f"immersive {loc['average_duration']}h experience")

    # Direct tag matching (beyond TF-IDF)
    tag_sc, tag_reasons = tag_match_score(query, loc)
    if tag_sc > 0:
        score += tag_sc
        matched_tags = [
            t.replace("_", " ")
            for t in loc["tags"].split(",")
            if any(w in t for w in re.findall(r'[a-z]{3,}', query.lower()))
        ]
        if matched_tags:
            signals.append(f"features {', '.join(matched_tags[:2])}")

    # Budget cap
    if budget_cap is not None:
        if loc["average_cost"] <= budget_cap * 0.5:
            score += 0.15
            signals.append(f"well within ₹{int(budget_cap)} budget")
        elif loc["average_cost"] > budget_cap:
            score -= 0.3

    # Hour limit
    if hour_limit is not None:
        if loc["average_duration"] <= hour_limit:
            score += 0.15
        else:
            score -= 0.2

    # Day limit
    if day_limit and day_limit <= 1 and loc["average_duration"] <= 3:
        score += 0.1

    # Time-of-day preference
    opens = parse_time(loc["opening_time"])
    closes = parse_time(loc["closing_time"])
    if time_pref == "morning" and opens <= 7:
        score += 0.15
        signals.append(f"opens early at {loc['opening_time']}")
    elif time_pref == "evening" and closes >= 19:
        score += 0.15
        signals.append(f"stays open until {loc['closing_time']}")
    elif time_pref == "afternoon" and opens <= 12 and closes >= 16:
        score += 0.1

    # days_open limited availability
    if loc["days_open"] < 7 and loc["days_open"] > 0:
        signals.append(f"open {loc['days_open']} days/week only")

    return score, signals


def parse_day_limit(query: str) -> int | None:
    q = query.lower()
    m = re.search(r'(\d+)\s*(?:day|days)', q)
    if m:
        return int(m.group(1))
    for word, num in WORD_TO_NUM.items():
        if re.search(rf'\b{word}\b\s*(?:day|days)', q):
            return num
    if "half day" in q or "half-day" in q:
        return 1
    return None


def fmt_time(hours: float) -> str:
    h = int(hours)
    m = int((hours - h) * 60)
    return f"{h:02d}:{m:02d}"


def parse_start_date(s: str | None) -> date | None:
    if not s:
        return None
    try:
        return date.fromisoformat(s)
    except ValueError:
        return None


def get_visit_date(start: date | None, day_num: int) -> date | None:
    if not start:
        return None
    return start + timedelta(days=day_num - 1)


def check_warning(loc: dict, arrive_hr: float, visit_date: date | None = None) -> str:
    # Check if closed on this specific day
    closed_days = loc.get("closed_days", [])
    if visit_date and closed_days:
        weekday_name = DAY_NAMES[visit_date.weekday()]
        if weekday_name in closed_days:
            return f"closed on {weekday_name}s — pick another day"

    opens = parse_time(loc["opening_time"])
    closes = parse_time(loc["closing_time"])
    if arrive_hr < opens:
        return f"arrives before opening ({loc['opening_time']})"
    if arrive_hr >= closes:
        return f"arrives after closing ({loc['closing_time']})"
    depart_hr = arrive_hr + loc["average_duration"]
    if depart_hr > closes:
        return f"visit cut short — closes at {loc['closing_time']}"

    # Only warn about limited days if no date was provided
    if not visit_date and loc["days_open"] < 7 and closed_days:
        return f"closed on {', '.join(closed_days)}s"
    return ""


def _build_stops(
    scheduled: list[dict],
    start: date | None,
    reason_map: dict[str, tuple[str, str, float]],
) -> list[Stop]:
    stops = []
    for entry in scheduled:
        loc = entry["loc"]
        visit_date = get_visit_date(start, entry["day"])
        warning = check_warning(loc, entry["arrive"], visit_date)
        day_label = visit_date.strftime("%a, %b %d") if visit_date else ""
        reason, detail, score = reason_map.get(loc["name"], ("", "", 0.0))
        stops.append(Stop(
            name=loc["name"],
            state=loc["state"],
            score=score,
            reason=reason,
            detail=detail,
            day=entry["day"],
            day_label=day_label,
            arrive=fmt_time(entry["arrive"]),
            depart=fmt_time(entry["depart"]),
            travel_km=entry["travel_km"],
            travel_min=round(entry["travel_hrs"] * 60),
            warning=warning,
        ))
    return stops


def _build_response(
    stops: list[Stop],
    scheduled: list[dict],
    loc_map: dict[str, dict],
) -> ItineraryResponse:
    total_days = max(s.day for s in stops) if stops else 0
    total_cost = sum(loc_map[s.name]["average_cost"] for s in stops if s.name in loc_map)
    total_dist = round(sum(s.travel_km for s in stops), 1)
    total_travel = round(sum(e["travel_hrs"] for e in scheduled), 1)
    return ItineraryResponse(
        stops=stops,
        total_days=total_days,
        total_cost=total_cost,
        total_distance_km=total_dist,
        total_travel_hrs=total_travel,
    )


EMPTY_RESPONSE = ItineraryResponse(
    stops=[], total_days=0, total_cost=0, total_distance_km=0, total_travel_hrs=0
)


# ── Main endpoint ────────────────────────────────────

@app.post("/api/itinerary", response_model=ItineraryResponse)
def generate_itinerary(req: ItineraryRequest):
    state_locs = [(i, loc) for i, loc in enumerate(locations) if loc["state"] == req.state]
    if not state_locs:
        return EMPTY_RESPONSE

    intents = detect_intents(req.query)
    day_limit = req.num_days or parse_day_limit(req.query)
    budget_cap = parse_budget_cap(req.query)
    hour_limit = parse_hour_limit(req.query)
    time_pref = detect_time_pref(req.query)

    query_vec = vectorizer.transform([req.query.lower()])
    indices = [i for i, _ in state_locs]
    sims = cosine_similarity(query_vec, tfidf_matrix[indices]).flatten()

    scored = []
    for rank, (idx, loc) in enumerate(state_locs):
        sim = float(sims[rank])
        total, reasons = score_location(
            loc, intents, sim, req.query,
            budget_cap, hour_limit, time_pref, day_limit,
        )
        reason, detail = build_reason(loc, reasons)
        scored.append({
            "loc": loc,
            "score": total,
            "reason": reason,
            "detail": detail,
        })

    scored.sort(key=lambda x: x["score"], reverse=True)
    MIN_SCORE = 0.05
    eligible = [s for s in scored if s["score"] >= MIN_SCORE]

    # Proximity bonus: boost locations close to other high-scoring ones
    if len(eligible) > 2:
        top_3 = eligible[:3]
        for s in eligible[3:]:
            for t in top_3:
                d = haversine_km(
                    s["loc"]["lat"], s["loc"]["long"],
                    t["loc"]["lat"], t["loc"]["long"],
                )
                if d < 50:
                    s["score"] += 0.1
                    s["reason"] = f"nearby {t['loc']['name'].split(',')[0]}; {s['reason']}"
                    break
        eligible.sort(key=lambda x: x["score"], reverse=True)

    top = eligible[:req.max_stops]
    if not top:
        return EMPTY_RESPONSE

    loc_map = {s["loc"]["name"]: s["loc"] for s in top}
    raw_locs = [s["loc"] for s in top]
    reason_map: dict[str, tuple[str, str, float]] = {
        s["loc"]["name"]: (s["reason"], s["detail"], round(s["score"], 3))
        for s in top
    }

    dist_matrix, dur_matrix = fetch_osrm_table(raw_locs)
    optimized, order = optimize_route(raw_locs, dur_matrix)
    start = parse_start_date(req.start_date)
    scheduled = schedule_days(optimized, order, dist_matrix, dur_matrix, max_days=day_limit, start_date=start)

    stops = _build_stops(scheduled, start, reason_map)
    return _build_response(stops, scheduled, loc_map)


@app.post("/api/optimize", response_model=ItineraryResponse)
def optimize_itinerary(req: OptimizeRequest):
    loc_map = {loc["name"]: loc for loc in locations if loc["state"] == req.state}
    raw_locs = [loc_map[n] for n in req.names if n in loc_map]
    if not raw_locs:
        return EMPTY_RESPONSE

    reason_map: dict[str, tuple[str, str, float]] = {}
    if req.query.strip():
        intents = detect_intents(req.query)
        budget_cap = parse_budget_cap(req.query)
        hour_limit = parse_hour_limit(req.query)
        time_pref = detect_time_pref(req.query)
        day_limit = parse_day_limit(req.query)
        query_vec = vectorizer.transform([req.query.lower()])
        for loc in raw_locs:
            loc_idx = next((i for i, l in enumerate(locations) if l["name"] == loc["name"]), None)
            if loc_idx is not None:
                sim_row = cosine_similarity(query_vec, tfidf_matrix[loc_idx:loc_idx + 1])
                sim = float(sim_row.flatten()[0])
            else:
                sim = 0.0
            _, signals = score_location(loc, intents, sim, req.query, budget_cap, hour_limit, time_pref, day_limit)
            reason, detail = build_reason(loc, signals)
            reason_map[loc["name"]] = (reason, detail, 0.0)
    else:
        for loc in raw_locs:
            reason, detail = build_location_reason(loc)
            reason_map[loc["name"]] = (reason, detail, 0.0)

    dist_matrix, dur_matrix = fetch_osrm_table(raw_locs)
    optimized, order = optimize_route(raw_locs, dur_matrix)
    start = parse_start_date(req.start_date)
    scheduled = schedule_days(optimized, order, dist_matrix, dur_matrix, start_date=start)

    stops = _build_stops(scheduled, start, reason_map)
    return _build_response(stops, scheduled, loc_map)


@app.post("/api/reschedule", response_model=ItineraryResponse)
def reschedule(req: RescheduleRequest):
    loc_map = {loc["name"]: loc for loc in locations if loc["state"] == req.state}
    ordered_locs = [loc_map[n] for n in req.names if n in loc_map]
    if not ordered_locs:
        return EMPTY_RESPONSE

    reason_map: dict[str, tuple[str, str, float]] = {
        loc["name"]: ("", "", 0.0) for loc in ordered_locs
    }

    dist_matrix, dur_matrix = fetch_osrm_table(ordered_locs)
    identity_order = list(range(len(ordered_locs)))
    start = parse_start_date(req.start_date)
    scheduled = schedule_days(ordered_locs, identity_order, dist_matrix, dur_matrix, start_date=start)

    stops = _build_stops(scheduled, start, reason_map)
    return _build_response(stops, scheduled, loc_map)


@app.get("/api/locations/{state}")
def get_locations(state: str):
    return [loc for loc in locations if loc["state"] == state]


@app.get("/api/health")
def health():
    return {"status": "ok", "locations": len(locations)}
