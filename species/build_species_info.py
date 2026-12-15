"""
Phase 7: build a species information file for the 200 birds the model knows.

WHY A SCRIPT (and not hand-written facts)
  Facts such as conservation status, lifespan and range must be correct and
  checkable. Writing them by hand (or by an AI from memory) for 200 species
  invites mistakes. This script collects them from public, citable sources and
  stores the source link next to every record:

    Wikidata   scientific name, family, order, IUCN Red List status,
               lifespan (life expectancy / highest observed lifespan)
    Wikipedia  short description and excerpts from the article's
               distribution, habitat, diet and description sections
               (text licensed CC BY-SA 4.0, so every profile links back)
    Wikimedia Commons  photo, with author and licence for the credit line

  Anything a source does not provide is left as null; the website hides empty
  fields instead of guessing.

OUTPUT
  species/birds.json  - list of 200 profiles, in the same order as
                        ml/models/class_names.json; id = class index + 1.
  species/match_report.tsv - class name -> matched article, for manual review.

Run from the project root (any Python 3.10+, no extra packages):
    py species/build_species_info.py
"""

import hashlib
import json
import re
import sys
import time
import urllib.parse
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLASS_NAMES = ROOT / "ml" / "models" / "class_names.json"
EXTRA_SPECIES = ROOT / "ml" / "data" / "indian_birds_species.json"   # scientific + common names
ANAGE = ROOT / "species" / ".cache" / "anage_data.txt"                 # see load_anage()
OUT = ROOT / "species" / "birds.json"
REPORT = ROOT / "species" / "match_report.tsv"
CACHE = ROOT / "species" / ".cache"            # git-ignored, speeds up re-runs

USER_AGENT = "bird-species-info-script/0.1 (educational use)"
WIKI_API = "https://en.wikipedia.org/w/api.php"
COMMONS_API = "https://commons.wikimedia.org/w/api.php"
WIKIDATA_API = "https://www.wikidata.org/w/api.php"

# Class folder names that a plain search gets wrong (spelling in the dataset,
# renamed or split species). Values are exact English Wikipedia titles.
TITLE_OVERRIDES = {
    "Artic_Tern": "Arctic tern",
    "Cardinal": "Northern cardinal",
    "Mockingbird": "Northern mockingbird",
    "Nighthawk": "Common nighthawk",
    "Sayornis": "Sayornis",
    "Geococcyx": "Roadrunner",
    "Florida_Jay": "Florida scrub jay",
    "Nelson_Sharp_tailed_Sparrow": "Nelson's sparrow",
    "Whip_poor_Will": "Eastern whip-poor-will",
    "Green_Violetear": "Mexican violetear",
    "Le_Conte_Sparrow": "LeConte's sparrow",
    "Chuck_will_Widow": "Chuck-will's-widow",
    "Frigatebird": "Frigatebird",
    "Kittiwake": "Kittiwake",
    # The dataset is of North American birds; plain searches find Old World namesakes.
    "Tree_Sparrow": "American tree sparrow",
    "White_Pelican": "American white pelican",
    "Herring_Gull": "American herring gull",
}

# Display names the automatic rule gets wrong.
DISPLAY_OVERRIDES = {"Whip_poor_Will": "Whip-poor-will"}

# Wikidata items for IUCN Red List categories.
IUCN = {
    "Q211005": "LC", "Q719675": "NT", "Q278113": "VU", "Q11394": "EN",
    "Q219127": "CR", "Q239509": "EW", "Q237350": "EX", "Q3245245": "DD",
}

SECTION_KEYWORDS = {
    "distribution": ("distribution", "range", "status and distribution"),
    "habitat": ("habitat",),
    "diet": ("diet", "feeding", "food", "foraging"),
    "migration": ("migration",),
    "physical": ("description", "identification"),
}


# ---------------------------------------------------------------------------
# HTTP helpers (with a small on-disk cache and polite pauses)
# ---------------------------------------------------------------------------
def get_json(url, params, cache_key=None):
    if cache_key:
        f = CACHE / (re.sub(r"[^\w.-]", "_", cache_key)[:150] + ".json")
        if f.exists():
            return json.loads(f.read_text(encoding="utf-8"))
    full = url + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(full, headers={"User-Agent": USER_AGENT,
                                                "Accept": "application/json"})
    for attempt in range(8):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                data = json.loads(r.read().decode("utf-8"))
            break
        except urllib.error.HTTPError as e:
            if e.code != 429 or attempt == 7:
                raise
            # Rate limited: wait as long as the server asks (plus a little).
            wait = int(e.headers.get("Retry-After") or 5) + 2 * attempt
            print(f"   rate limited, waiting {wait}s")
            time.sleep(wait)
        except (urllib.error.URLError, TimeoutError) as e:  # network hiccup: wait and retry
            if attempt == 7:
                raise
            print(f"   retrying after error: {e}")
            time.sleep(5)
    time.sleep(1.0)  # be polite to the Wikimedia servers
    if cache_key:
        CACHE.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps(data), encoding="utf-8")
    return data


def key(x):
    """Stable short hash for cache file names (built-in hash is randomised per run)."""
    return hashlib.md5(repr(x).encode()).hexdigest()[:10]


def wiki(params, cache_key=None):
    return get_json(WIKI_API, {"format": "json", "formatversion": 2, **params}, cache_key)


# ---------------------------------------------------------------------------
# Text helpers
# ---------------------------------------------------------------------------
def first_sentences(text, max_chars=420):
    """Up to max_chars, cut at a sentence end, so excerpts stay short."""
    text = re.sub(r"\s+", " ", text or "").strip()
    text = re.sub(r"\[(?:[A-Za-z]|\d{1,3}|note \d+|citation needed)\]", "", text)   # footnote markers
    text = re.sub(r"\s*\([^()]*\bpronounced\b[^()]*\)", "", text)
    if len(text) <= max_chars:
        return text or None
    cut = text[:max_chars]
    end = max(cut.rfind(". "), cut.rfind("! "), cut.rfind("? "))
    return (cut[: end + 1] if end > 80 else cut.rsplit(" ", 1)[0] + "…") or None


def wikitext_to_text(wt):
    """Rough wikitext -> plain text: good enough for short excerpts."""
    wt = re.sub(r"<!--.*?-->", "", wt, flags=re.S)
    wt = re.sub(r"<ref[^>]*/>", "", wt)
    wt = re.sub(r"<ref[^>]*>.*?</ref>", "", wt, flags=re.S)

    def convert(m):                           # {{convert|20|-|25|cm|in}} -> 20–25 cm
        a = [x.strip() for x in m.group(1).split("|") if "=" not in x]
        if len(a) >= 4 and re.fullmatch(r"[\d.,]+", a[2] or "x"):   # 102|to(-)|112|cm
            return f"{a[0]}–{a[2]} {a[3]}"
        return f"{a[0]} {a[1]}" if len(a) >= 2 else ""
    wt = re.sub(r"\{\{\s*(?:convert|cvt)\s*\|([^{}]*)\}\}", convert, wt, flags=re.I)
    wt = re.sub(r"\{\{\s*(?:lang|transl)\|[^|{}]*\|([^{}|]*)[^{}]*\}\}", r"\1", wt, flags=re.I)
    wt = re.sub(r"\{\{\s*(?:nowrap|small)\|([^{}]*)\}\}", r"\1", wt, flags=re.I)
    for _ in range(6):                        # drop remaining templates, innermost first
        wt = re.sub(r"\{\{[^{}]*\}\}", "", wt)
    wt = re.sub(r"\{\|.*?\|\}", "", wt, flags=re.S)                  # tables
    wt = re.sub(r"\[\[(?:File|Image):(?:[^\[\]]|\[\[[^\]]*\]\])*\]\]", "", wt, flags=re.I)
    wt = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", wt)        # links
    wt = re.sub(r"\[https?://\S+\s([^\]]*)\]", r"\1", wt)            # external links
    wt = re.sub(r"'{2,}", "", wt)
    wt = re.sub(r"<[^>]+>", "", wt)
    wt = wt.replace("&nbsp;", " ").replace("&ndash;", "–")
    return wt


def split_sections(plain):
    """Plain-text article (exsectionformat=wiki) -> {heading_lower: first paragraph}."""
    out = {}
    parts = re.split(r"\n(={2,4})\s*(.+?)\s*\1\n", plain)
    # parts = [intro, '==', heading, body, '==', heading, body, ...]
    for i in range(1, len(parts) - 2, 3):
        heading, body = parts[i + 1].strip().lower(), parts[i + 2].strip()
        para = next((p for p in body.split("\n")
                     if len(p.strip()) > 60 and p.strip()[0] not in "*|!:;{"), "")
        if para and heading not in out:
            out[heading] = para
    return out


LIFESPAN_WORDS = re.compile(
    r"\b(life ?span|life expectancy|longevity|oldest (?:known|recorded|banded|ringed)|"
    r"lived (?:for|to|at least)|live (?:for|up to|to)|years old|age of \d)", re.I)
YEARS = re.compile(r"\b\d+(?:\.\d+)?\s*(?:–\s*\d+\s*)?(?:years?|yrs?)\b", re.I)


def lifespan_sentence(text):
    """First sentence in the article that states a lifespan in years, quoted as written."""
    for para in text.split("\n"):
        if para.startswith("=") or len(para) < 40:
            continue
        for sentence in re.split(r"(?<=[.!?])\s+(?=[A-Z])", para):
            if LIFESPAN_WORDS.search(sentence) and YEARS.search(sentence) and len(sentence) < 400:
                return sentence.strip()
    return None


def pick_section(sections, keys):
    for heading, text in sections.items():
        if any(k in heading for k in keys):
            return heading, text
    return None, None


# ---------------------------------------------------------------------------
# Steps
# ---------------------------------------------------------------------------
def title_guesses(name):
    """Likely Wikipedia titles for a dataset class name, best first.

    Dataset convention: '_' + lowercase word = hyphen ("Black_footed" ->
    "Black-footed"), '_' + Capitalised word = new word. Wikipedia uses
    sentence case, and many species are possessives ("Brewer's blackbird").
    """
    words = name.split("_")
    parts = [words[0]]
    for w in words[1:]:
        if w[:1].islower():
            parts[-1] += "-" + w
        else:
            parts.append(w)
    sentence = [parts[0]] + [w.lower() for w in parts[1:]]
    guesses = [" ".join(sentence)]
    for i in range(len(parts) - 1):           # possessive on each non-final word
        if parts[i][:1].isupper():
            base = parts[i].rstrip("s") if parts[i].endswith("s") and i == 0 and name.startswith("Forsters") else parts[i]
            poss = base + ("'s" if not base.endswith("s") else "'s")
            guesses.append(" ".join(sentence[:i] + [poss] + sentence[i + 1:]))
    return guesses


def display_name(name, wiki_title):
    """Readable English name: "Brewer_Blackbird" -> "Brewer's Blackbird".

    Uses the Wikipedia title's spelling (apostrophes, hyphens) when it is the
    same name; keeps the dataset's name when the species has been renamed
    (e.g. Bank Swallow, whose article is "Sand martin").
    """
    def forms(t):            # with and without the possessive "s"
        t = (t or "").lower()
        return {re.sub(r"[^a-z]", "", t.replace("'s", "")), re.sub(r"[^a-z]", "", t)}
    if name in DISPLAY_OVERRIDES:
        return DISPLAY_OVERRIDES[name]
    same = wiki_title and forms(wiki_title) & forms(name.replace("_", " "))
    base = wiki_title if same else title_guesses(name)[0]
    return " ".join(w[:1].upper() + w[1:] for w in base.split(" "))


def existing_pages(titles):
    """Which of these titles exist (after redirects) and are not disambiguation pages."""
    found, titles = {}, list(dict.fromkeys(titles))
    for i in range(0, len(titles), 50):
        batch = titles[i:i + 50]
        res = wiki({"action": "query", "titles": "|".join(batch), "redirects": 1,
                    "prop": "pageprops", "ppprop": "disambiguation"},
                   cache_key=f"exists_{key(batch)}")
        q = res["query"]
        alias = {n["from"]: n["to"] for n in q.get("normalized", []) + q.get("redirects", [])}
        pages = {pg["title"]: pg for pg in q["pages"]}
        for t in batch:
            final = alias.get(alias.get(t, t), alias.get(t, t))
            pg = pages.get(final)
            if pg and "missing" not in pg and "disambiguation" not in pg.get("pageprops", {}):
                found[t] = pg["title"]
    return found


def find_titles(class_names, known=None):
    """known: {class_name: (scientific_name, common_name)} for classes from iNaturalist.
    Wikipedia redirects binomial names to the species article, so those go first."""
    known = known or {}
    guesses = {}
    for n in class_names:
        if n in TITLE_OVERRIDES:
            continue
        if n in known:
            sci, common = known[n]
            guesses[n] = [sci, common[:1].upper() + common[1:].lower(), common.replace("-", " ").capitalize()]
        else:
            guesses[n] = title_guesses(n)
    found = existing_pages([g for gs in guesses.values() for g in gs])
    titles, searched = {}, 0
    for name in class_names:
        if name in TITLE_OVERRIDES:
            titles[name] = TITLE_OVERRIDES[name]
            continue
        hit = next((found[g] for g in guesses[name] if g in found), None)
        if hit is None:                       # fall back to a search
            searched += 1
            res = wiki({"action": "query", "list": "search",
                        "srsearch": name.replace("_", " ") + " bird", "srlimit": 1},
                       cache_key=f"search_{name}")
            hits = res["query"]["search"]
            hit = hits[0]["title"] if hits else None
        titles[name] = hit
    print(f"   {len(class_names) - searched} matched by title, {searched} by search")
    return titles


def page_info(titles):
    """Resolve redirects; get Wikidata id, intro text and lead image name."""
    info, names = {}, [t for t in titles if t]
    for i in range(0, len(names), 20):
        batch = names[i:i + 20]
        res = wiki({"action": "query", "titles": "|".join(batch), "redirects": 1,
                    "prop": "pageprops|extracts|pageimages", "ppprop": "wikibase_item",
                    "exintro": 1, "explaintext": 1, "exlimit": 20,
                    "piprop": "thumbnail|name", "pithumbsize": 640},
                   cache_key=f"pages_{i}_{len(batch)}_{key(batch)}")
        q = res["query"]
        alias = {n["from"]: n["to"] for n in q.get("normalized", []) + q.get("redirects", [])}
        pages = {p["title"]: p for p in q["pages"]}
        for t in batch:
            final = alias.get(alias.get(t, t), alias.get(t, t))
            p = pages.get(final)
            if p and "missing" not in p:
                info[t] = {
                    "title": p["title"],
                    "qid": p.get("pageprops", {}).get("wikibase_item"),
                    "intro": p.get("extract", ""),
                    "image_file": p.get("pageimage"),
                    "thumb": p.get("thumbnail", {}).get("source"),
                }
    return info


def article_sections(titles):
    """Fetch article sources 50 at a time -> {title: {sections, text, infobox status}}."""
    out, titles = {}, list(dict.fromkeys(t for t in titles if t))
    for i in range(0, len(titles), 50):
        batch = titles[i:i + 50]
        res = wiki({"action": "query", "titles": "|".join(batch), "prop": "revisions",
                    "rvprop": "content", "rvslots": "main"},
                   cache_key=f"source_{key(batch)}")
        for pg in res["query"]["pages"]:
            revs = pg.get("revisions") or []
            if revs:
                raw = revs[0]["slots"]["main"]["content"]
                text = wikitext_to_text(raw)
                status = re.search(r"\|\s*status\s*=\s*(LC|NT|VU|EN|CR|EW|EX|DD)\b", raw)
                system = re.search(r"\|\s*status_system\s*=\s*iucn", raw, re.I)
                out[pg["title"]] = {
                    "sections": split_sections(text),
                    "text": text,
                    "status": status.group(1) if status and system else None,
                }
    return out


RANK_FAMILY, RANK_ORDER = "Q35409", "Q36602"
RANK_NAMES = {"Q7432": "species", "Q34740": "genus", "Q35409": "family", "Q36602": "order"}
UNITS = {"Q577": "year", "Q1092296": "year", "Q5151": "month", "Q573": "day"}


def claim_values(entity, prop):
    """Main values of a Wikidata property, preferred-rank statements first."""
    claims = entity.get("claims", {}).get(prop, [])
    claims = sorted(claims, key=lambda c: c.get("rank") != "preferred")
    out = []
    for c in claims:
        if c.get("rank") == "deprecated":
            continue
        snak = c.get("mainsnak", {})
        if snak.get("snaktype") == "value":
            out.append((snak["datavalue"]["value"], c.get("qualifiers", {})))
    return out


def get_entities(qids):
    found, qids = {}, sorted(set(qids))
    for i in range(0, len(qids), 50):
        batch = qids[i:i + 50]
        res = get_json(WIKIDATA_API, {"action": "wbgetentities", "ids": "|".join(batch),
                                      "props": "claims", "format": "json"},
                       cache_key=f"entities_{key(batch)}")
        found.update(res.get("entities", {}))
    return found


def wikidata_facts(qids):
    """IUCN status, lifespan, scientific name and family/order for each item."""
    items = get_entities(qids)
    taxa = dict(items)                         # every entity seen, for the parent walk
    frontier = set()
    for e in items.values():
        frontier |= {v["id"] for v, _ in claim_values(e, "P171")}
    for _ in range(8):                         # climb: genus -> subfamily -> family -> ... -> order
        frontier -= set(taxa)
        if not frontier:
            break
        new = get_entities(frontier)
        taxa.update(new)
        frontier = {v["id"] for e in new.values() for v, _ in claim_values(e, "P171")}

    def name(e):
        v = claim_values(e, "P225")
        return v[0][0] if v else None

    def rank(e):
        v = claim_values(e, "P105")
        return v[0][0]["id"] if v else None

    def ancestor(qid, wanted):
        seen = set()
        while qid and qid not in seen:
            seen.add(qid)
            e = taxa.get(qid)
            if not e:
                return None
            if rank(e) == wanted:
                return name(e)
            parents = claim_values(e, "P171")
            qid = parents[0][0]["id"] if parents else None
        return None

    def years(e, prop):
        for v, _ in claim_values(e, prop):
            unit = UNITS.get(v.get("unit", "").rsplit("/", 1)[-1])
            if unit:
                return (abs(float(v["amount"])), unit)
        return None

    facts = {}
    for q, e in items.items():
        status, assessed = None, None
        for v, quals in claim_values(e, "P141"):
            status = IUCN.get(v["id"])
            t = (quals.get("P585") or [{}])[0].get("datavalue", {}).get("value", {}).get("time")
            assessed = t[1:5] if t else None
            if status:
                break
        facts[q] = {
            "taxon": name(e),
            "rank": RANK_NAMES.get(rank(e), rank(e)),
            "status": status,
            "assessed": assessed,
            "life": years(e, "P2250"),
            "maxlife": years(e, "P4214"),
            "family": ancestor(q, RANK_FAMILY),
            "order": ancestor(q, RANK_ORDER),
        }
    return facts


def load_anage(path=ANAGE):
    """AnAge (Human Ageing Genomic Resources): maximum recorded longevity of birds.

    Free to use with citation: Tacutu R. et al. (2013) Human Ageing Genomic
    Resources: integrated databases and tools for the biology and genetics of
    ageing. Nucleic Acids Research 41(D1): D1027-D1033.
    Download https://genomics.senescence.info/species/dataset.zip and put
    anage_data.txt in species/.cache/ (the database itself is not redistributed).
    """
    if not path.exists():
        print("   AnAge file not found; lifespans will come from Wikidata/Wikipedia only")
        return {}
    import csv as _csv
    out = {}
    with path.open(encoding="latin-1") as f:
        for r in _csv.DictReader(f, delimiter="\t"):
            if r["Class"] == "Aves" and r["Maximum longevity (yrs)"]:
                out[f"{r['Genus']} {r['Species']}"] = {
                    "years": round(float(r["Maximum longevity (yrs)"]), 1),
                    "origin": r["Specimen origin"] or None,       # wild / captivity / unknown
                    "quality": r["Data quality"] or None,
                }
    return out


def to_years(pair):
    if not pair:
        return None
    amount, unit = pair
    unit = (unit or "").lower()
    if "month" in unit:
        amount /= 12
    elif "day" in unit:
        amount /= 365.25
    elif "year" not in unit:
        return None
    return round(amount, 1)


def image_credits(files):
    credits, names = {}, [f for f in files if f]
    for i in range(0, len(names), 40):
        batch = names[i:i + 40]
        res = get_json(COMMONS_API, {"action": "query", "format": "json", "formatversion": 2,
                                     "titles": "|".join("File:" + n for n in batch),
                                     "prop": "imageinfo", "iiprop": "extmetadata",
                                     "iiextmetadatafilter": "Artist|LicenseShortName"},
                       cache_key=f"commons_{i}_{key(batch)}")
        for p in res["query"]["pages"]:
            meta = (p.get("imageinfo") or [{}])[0].get("extmetadata", {})
            artist = re.sub(r"<[^>]+>", "", meta.get("Artist", {}).get("value", "")).strip()
            lic = meta.get("LicenseShortName", {}).get("value", "")
            name = p["title"].removeprefix("File:")
            credits[name.replace(" ", "_")] = {
                "text": ", ".join(x for x in [artist[:80], lic] if x) or None,
                "url": "https://commons.wikimedia.org/wiki/" + urllib.parse.quote(p["title"].replace(" ", "_")),
            }
    return credits


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--classes", default=str(CLASS_NAMES),
                    help="class_names.json of the model (v2: ml/models/v2/class_names.json)")
    args = ap.parse_args()
    class_names = json.loads(Path(args.classes).read_text(encoding="utf-8"))
    known = {}
    if EXTRA_SPECIES.exists():
        for sp in json.loads(EXTRA_SPECIES.read_text(encoding="utf-8")):
            if not sp["already_in_original_200"]:
                known[sp["class_name"]] = (sp["scientific_name"], sp["common_name"])
    anage = load_anage()
    print(f"{len(class_names)} species ({len(known)} from iNaturalist), AnAge birds: {len(anage)}")

    print("1/5 finding Wikipedia articles")
    titles = find_titles(class_names, known)
    print("2/5 reading article intros and Wikidata ids")
    pinfo = page_info(list(titles.values()))
    qids = sorted({p["qid"] for p in pinfo.values() if p.get("qid")})
    print("3/5 querying Wikidata")
    wd = wikidata_facts(qids)
    print("4/5 photo credits")
    credits = image_credits([p.get("image_file") for p in pinfo.values()])

    print("5/5 article sections")
    all_sections = article_sections([p["title"] for p in pinfo.values()])
    birds, report = [], ["class_name\twikipedia_title\tscientific_name\trank\tstatus\tlifespan_max"]
    for idx, name in enumerate(class_names):
        p = pinfo.get(titles[name]) or {}
        f = wd.get(p.get("qid"), {})
        sections, distribution, habitat, diet, migration, physical = {}, None, None, None, None, None
        art = all_sections.get(p.get("title"), {}) if p.get("title") else {}
        if p.get("title"):
            sections = art.get("sections", {})
            dh, distribution = pick_section(sections, SECTION_KEYWORDS["distribution"])
            hh, habitat = pick_section(sections, SECTION_KEYWORDS["habitat"])
            if hh == dh:                       # combined "Distribution and habitat"
                habitat = None
            _, diet = pick_section(sections, SECTION_KEYWORDS["diet"])
            _, migration = pick_section(sections, SECTION_KEYWORDS["migration"])
            _, physical = pick_section(sections, SECTION_KEYWORDS["physical"])

        typical, maximum = to_years(f.get("life")), to_years(f.get("maxlife"))
        life_text = lifespan_sentence(art.get("text", ""))
        sci = f.get("taxon") or (known[name][0] if name in known else None)
        age = anage.get(sci) or (anage.get(known[name][0]) if name in known else None)
        life_origin, life_src = None, None
        if age:                               # AnAge: curated maximum longevity records
            maximum, life_origin, life_src = age["years"], age["origin"], "AnAge"
        elif typical or maximum:
            life_src = "Wikidata"
        elif life_text:
            life_src = "Wikipedia"
        # IUCN status: Wikidata first, else the Wikipedia infobox.
        status_code, status_src = f.get("status"), "Wikidata"
        if not status_code and art.get("status"):
            status_code, status_src = art["status"], "Wikipedia infobox"
        if f.get("rank") == "genus":
            physical = None   # genus pages describe the group, not one bird
        credit = credits.get((p.get("image_file") or "").replace(" ", "_"), {})
        url = "https://en.wikipedia.org/wiki/" + urllib.parse.quote(p["title"].replace(" ", "_")) if p.get("title") else None
        sources = []
        if url:
            sources.append({"name": f"Wikipedia: {p['title']} (CC BY-SA 4.0)", "url": url})
        if p.get("qid"):
            sources.append({"name": f"Wikidata {p['qid']} (IUCN status, taxonomy)",
                            "url": f"https://www.wikidata.org/wiki/{p['qid']}"})
        if age:
            sources.append({"name": "AnAge, Human Ageing Genomic Resources (maximum lifespan)",
                            "url": "https://genomics.senescence.info/species/entry.php?species="
                                   + urllib.parse.quote(sci.replace(" ", "_"))})
        if credit.get("url"):
            sources.append({"name": "Photo: Wikimedia Commons", "url": credit["url"]})

        birds.append({
            "id": idx + 1,
            "class_name": name,
            "common_name": known[name][1] if name in known else display_name(name, p.get("title")),
            "wikipedia_title": p.get("title"),
            "scientific_name": sci,
            "taxon_rank": f.get("rank"),
            "family": f.get("family"),
            "order": f.get("order"),
            "conservation_status": ({"code": status_code, "assessed": f.get("assessed") if status_src == "Wikidata" else None,
                                     "source": status_src} if status_code else None),
            "lifespan": ({"typical_years": typical, "max_recorded_years": maximum,
                          "max_recorded_in": life_origin, "text": life_text, "source": life_src}
                         if life_src else None),
            "description": first_sentences(p.get("intro"), 600),
            "distribution": first_sentences(distribution),
            "habitat": first_sentences(habitat),
            "diet": first_sentences(diet),
            "migration": first_sentences(migration),
            "physical_characteristics": first_sentences(physical),
            "image_url": p.get("thumb"),
            "image_credit": credit.get("text"),
            "sources": sources,
        })
        report.append("\t".join(str(x) for x in [name, p.get("title"), sci, f.get("rank"),
                                                f.get("status"), maximum]))

    OUT.write_text(json.dumps(birds, indent=1, ensure_ascii=False), encoding="utf-8")
    REPORT.write_text("\n".join(report) + "\n", encoding="utf-8")

    def count(key):
        return sum(1 for b in birds if b.get(key))
    print(f"\nwrote {OUT} ({len(birds)} species)")
    for key in ["wikipedia_title", "scientific_name", "family", "order", "conservation_status",
                "lifespan", "description", "distribution", "habitat", "diet", "migration",
                "physical_characteristics", "image_url"]:
        print(f"  {key:26} {count(key):>3}/{len(birds)}")


if __name__ == "__main__":
    sys.exit(main())
