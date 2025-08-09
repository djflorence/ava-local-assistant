import re

# Basic US state → canonical TZ (extend later if needed)
STATE_TZ = {
    "alabama":"America/Chicago","alaska":"America/Anchorage","arizona":"America/Phoenix",
    "arkansas":"America/Chicago","california":"America/Los_Angeles","colorado":"America/Denver",
    "connecticut":"America/New_York","delaware":"America/New_York","florida":"America/New_York",
    "georgia":"America/New_York","hawaii":"Pacific/Honolulu","idaho":"America/Boise",
    "illinois":"America/Chicago","indiana":"America/Indiana/Indianapolis",
    "iowa":"America/Chicago","kansas":"America/Chicago","kentucky":"America/New_York",
    "louisiana":"America/Chicago","maine":"America/New_York","maryland":"America/New_York",
    "massachusetts":"America/New_York","michigan":"America/Detroit","minnesota":"America/Chicago",
    "mississippi":"America/Chicago","missouri":"America/Chicago","montana":"America/Denver",
    "nebraska":"America/Chicago","nevada":"America/Los_Angeles","new hampshire":"America/New_York",
    "new jersey":"America/New_York","new mexico":"America/Denver","new york":"America/New_York",
    "north carolina":"America/New_York","north dakota":"America/Chicago","ohio":"America/New_York",
    "oklahoma":"America/Chicago","oregon":"America/Los_Angeles","pennsylvania":"America/New_York",
    "rhode island":"America/New_York","south carolina":"America/New_York",
    "south dakota":"America/Chicago","tennessee":"America/Chicago","texas":"America/Chicago",
    "utah":"America/Denver","vermont":"America/New_York","virginia":"America/New_York",
    "washington":"America/Los_Angeles","west virginia":"America/New_York",
    "wisconsin":"America/Chicago","wyoming":"America/Denver","district of columbia":"America/New_York",
}

NAME_PAT = re.compile(r"\b(?:my name is|call me|i go by)\s+([A-Za-z][A-Za-z\-`']+(?:\s+[A-Za-z][A-Za-z\-`']+)*)", re.I)
TZ_DB_PAT = re.compile(r"\b(?:Africa|America|Antarctica|Asia|Atlantic|Australia|Europe|Indian|Pacific)/[A-Za-z_]+(?:/[A-Za-z_]+)?\b")
TZ_ABBR_PAT = re.compile(r"\b(UTC[+-]\d{1,2}|[ECMP]ST|[ECMP]DT)\b", re.I)

# e.g. “I’m from Massachusetts”, “I live in Boston, MA”, “based in Worcester MA”
LOCATION_PAT = re.compile(
    r"\b(?:i\s*(?:am|’m|m)\s*from|i\s*live\s*in|based\s*in|i'm\s*from|im\s*from|i\s*reside\s*in)\s+([A-Za-z][A-Za-z\.\- ,]{1,60})\b",
    re.I,
)

def extract_profile_facts(text: str) -> dict:
    """Return keys to persist into profile, e.g. {'user.name':'David','user.location.state':'Massachusetts'}"""
    out = {}
    t = text.strip()

    # Name
    m = NAME_PAT.search(t)
    if m:
        out["user.name"] = m.group(1).strip().rstrip(".")

    # Timezone explicit (America/New_York)
    m = TZ_DB_PAT.search(t)
    if m:
        out["user.timezone"] = m.group(0)
    else:
        # Abbrev fallback
        m2 = TZ_ABBR_PAT.search(t)
        if m2:
            out["user.tz_abbrev"] = m2.group(1).upper()

    # Location
    m = LOCATION_PAT.search(t)
    if m:
        loc = m.group(1).strip().rstrip(".,")
        loc_norm = re.sub(r"\s{2,}", " ", loc)
        out["user.location.freeform"] = loc_norm

        # Full state name
        state = loc_norm.lower()
        if state in STATE_TZ:
            out["user.location.state"] = loc_norm.title()
            out.setdefault("user.timezone", STATE_TZ[state])
        else:
            # Abbrev like "Boston, MA" or "Worcester MA"
            m_abbr = re.search(r"\b([A-Z]{2})\b", loc_norm)
            if m_abbr:
                abbr = m_abbr.group(1)
                abbr_map = {
                    "MA":"Massachusetts","NY":"New York","CA":"California","TX":"Texas","FL":"Florida","WA":"Washington",
                    "OR":"Oregon","CO":"Colorado","IL":"Illinois","PA":"Pennsylvania","NJ":"New Jersey","VA":"Virginia",
                    "NC":"North Carolina","SC":"South Carolina","GA":"Georgia","MI":"Michigan","OH":"Ohio","AZ":"Arizona",
                    "NV":"Nevada","UT":"Utah","TN":"Tennessee","IN":"Indiana","WI":"Wisconsin","MN":"Minnesota",
                    "MO":"Missouri","AL":"Alabama","AR":"Arkansas","CT":"Connecticut","DE":"Delaware","IA":"Iowa",
                    "ID":"Idaho","KS":"Kansas","KY":"Kentucky","LA":"Louisiana","MD":"Maryland","ME":"Maine",
                    "MS":"Mississippi","MT":"Montana","NE":"Nebraska","NH":"New Hampshire","NM":"New Mexico",
                    "ND":"North Dakota","OK":"Oklahoma","RI":"Rhode Island","SD":"South Dakota","VT":"Vermont",
                    "WV":"West Virginia","WY":"Wyoming","DC":"District of Columbia",
                }
                full = abbr_map.get(abbr)
                if full:
                    out["user.location.state"] = full
                    tz = STATE_TZ.get(full.lower())
                    if tz:
                        out.setdefault("user.timezone", tz)
    return out
