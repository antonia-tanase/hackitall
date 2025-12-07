# main.py
"""
Site + Product Social Value Scoring folosind LM Studio (server local),
fără simulare de text - folosim exclusiv conținutul real de pe site.

Flow:
1. Avem o listă de link-uri de produse.
2. Extragem domeniile.
3. Pentru fiecare domeniu ne-blacklistat:
   - facem HTTP GET la https://<domain>/
   - extragem textul vizibil din HTML
   - trimitem textul la LLM pentru scor de SITE (social value).
4. Pentru fiecare produs:
   - facem HTTP GET la URL-ul produsului
   - extragem textul vizibil din HTML (descriere, etc.)
   - trimitem textul + site_score la LLM pentru scor de PRODUS.

Rezultatul final care se afișează: scor per produs.
"""

import json
import re
from urllib.parse import urlparse
from typing import Dict, Any

import requests
from bs4 import BeautifulSoup

# =========================
# CONFIG LM STUDIO
# =========================
LM_STUDIO_BASE_URL = "http://localhost:1234"
LM_STUDIO_MODEL = "mistralai/ministral-3-14b-reasoning"


def call_lm_studio(
    messages: list[dict],
    model: str = LM_STUDIO_MODEL,
    temperature: float = 0.7,
    max_tokens: int = -1,
    base_url: str = LM_STUDIO_BASE_URL,
) -> str:
    """Call the LM Studio local server and return the response content (non-streaming)."""
    url = f"{base_url}/v1/chat/completions"

    payload = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "stream": False,
    }

    response = requests.post(url, json=payload)
    response.raise_for_status()

    data = response.json()
    return data["choices"][0]["message"]["content"]


# =========================
# LINK-URI PRODUSE
# =========================

product_links = [
    "https://tricouriador.ro/product/tricou-verde-irish-gildan/",
    "https://ombre.com/product-rum-126173-Tricou-polo-BASIC-BASIC-pentru-barbati-o-singura-culoare-din-tricot-pique-verde-neon-V25-OM-POBS-0100.html?srsltid=AfmBOoqSmPIKW63WkJYt81ZhdF0UnUlIaP8uDVNUrjxefgOv3dL_icAl",
    "https://www.minikidi.ro/tricou-verde-copii-1-11-ani-si-adulti-bumbac-p30685/",
    "https://www.hainesimple.ro/tricou-simplu-pentru-femei/iarba-verde/XL/",
    "https://345xl.ro/produs/tricou-unisex-gildan-verde-forest-3xl-4xl-5xl/",
    "https://tricouriador.ro/product/tricou-verde-lime-gildan-185g/",
    "https://www.tricouripolo.ro/tricouri-polo-barbati/337-tricou-polo-barbati-malfini-pique-verde-mediu.html?srsltid=AfmBOooVDR3R-p2MFze4iCHNhRuCChv31UQ2ohkJkWXJdmnAjZ2bPRI7",
    "https://prowear.ro/produs/tricou-verde-deschis-cu-maneca-scurta-101001/",
    "https://www.artepromo.ro/10050-adam-kids-tricou-polo-pentru-copii-3017309-8-verde.html",
    "https://www.fabrigo.ro/tricou-pentru-barbati-classic-new-verde-sticla-malfini-132-13206",
    "https://www.maxmartinimilano.com/ro-us/products/t-shirt-verde-militare?srsltid=AfmBOoo4009vw-hijOKdpprG0gpNHLqi28Vhe9MF58af0FBJs0PTFFjh",
    "https://cadouri-prdprint.ro/product/tricou-personalizat-verde-bumbac/",
    "https://echipamentesportive.ro/produs/tricou-joma-combi-verde-neon/",
    "https://www.ironaesthetics.ro/tricouri-pentru-barbati/1984-tricou-functional-pentru-barbati-iron-aesthetics-performance-verde-neon.html",
    "https://www.liloo.ro/tricou-maneca-scurta-verde-mint",
    "https://www.lcwaikiki.ro/tricou-verde-barbat-verde-o-5066090",
    "https://funkyfain.ro/tricou-funky-t-verde/?srsltid=AfmBOor6LLhJmqX0_SYS4XzIIxs-X2wkNQfKeQkdIrvsb5Co70UD_l-U",
    "https://www.tricouripolo.ro/search?controller=search&s=tricou+verde+copii&srsltid=AfmBOoq_ZBFEf2v0HO_wDu4Ajg1bArSVc0MxWgPMtny3v3zXe-w6O3_8",
    "https://www.dasha.ro/tricou-verde-692936.html?srsltid=AfmBOorKnrO2cIdIwPu5FqtMBmuMvi7-wy4IiTr34ciNpykzlFydaD5p",
    "https://born2be.com.ro/tricou-verde-deschis-157758",
    "https://www.shopika.ro/imbracaminte/tricou-verde-din-bumbac-cu-maneci-3-4-si-imprimeu-maci.html?srsltid=AfmBOopglJtHtRYJe6vXcsSd8w_sOcny5BirvKvXZ9GLc5mfA8IoUEMF",
    "https://gazonul.ro/products/tricou-verde-sunt-introvertit-dar-deschis-la-discutii-despre-gazon-100-bumbac?srsltid=AfmBOoqYVaUCZ_qYZ7kEHrV1n3BZv6VOZoEanzFfIM5an6m_wQMunsnp",
    "https://345xl.ro/produs/tricou-unisex-gildan-verde-militar-3xl-4xl-5xl/",
    "https://www.melimi.ro/produse-1/tricou-copii-text-melimi-165-410-415-420-425-430.html?srsltid=AfmBOop8SwVfS3z4RVdFHLcRZQtxFcu2Q3i-06MAaBx2a5kzBEolADJZ",
    "https://mauverien.com/produs/tricou-verde-din-bumbac-sunday-afternoon/",
    "https://seroussi.ro/tricb-tsrt-7043-tsrt-7043-verde.html?srsltid=AfmBOopMxZeL_UFQibaKmS-wvDJiMY1JEfO10lu5dXrBCzd3yX81nS4k",
    "https://tricouriador.ro/product/tricou-copii-verde-irish-gildan-155-g/",
    "https://ro.coccodrillo.eu/tricou-cu-maneca-lunga-din-bumbac-zc5143101vba-011.html",
    "https://www.melimi.ro/produse-1/tricou-copii-text-melimi-165-410-415-420-425-430.html?srsltid=AfmBOor5pqeQmEfSBO-K2gm95kSABgrLaGabdXXGMs-icnKiP5d-Hpiu",
    "https://gazonul.ro/products/tricou-verde-daca-as-primi-1-leu-pentru-fiecare-buruiana-smulsa-100-bumbac?srsltid=AfmBOorqkE8-iegnKh8Hlya0xdIBcWP7PqzCDSCzmo7Z5a29bAt0WPG9",
    "https://www.willsoor.ro/p/10912-tricou-de-dama-in-culoarea-verde-cu-adaos-de-in/?srsltid=AfmBOor5pqeQmEfSBO-K2gm95kSABgrLaGabdXXGMs-icnKiP5d-Hpiu",
    "https://www2.hm.com/ro_ro/productpage.0611503070.html?srsltid=AfmBOorSXCXaEYrBjwCTK2njFZDfXVMGTDtIugYtk8Ln8OP39kMOV3rj",
    "https://www.hainesimple.ro/cautare/?u2&t2&p3&f135",
    "https://tricouriador.ro/product/tricou-barbati-gildan-heavy-cotton-verde-lime/",
    "https://www.melimi.ro/produse-1/tricou-copii-text-melimi-165-410-415-420-425-430.html?srsltid=AfmBOooTWpR6JnyKQUnvnJuiJaDpRfS8s-vdcM0PFZSsZ5SQuu8ez53X",
    "https://gazonul.ro/products/tricou-mananca-dormi-coseste-repeta-tematica-gazon-si-gradina?srsltid=AfmBOorLk8o7hmY5ohMkaiS5ciocTbw6jl3UbbDex6YOytTwaDbIVTSg",
]

product_to_domain: Dict[str, str] = {
    url: urlparse(url).netloc for url in product_links
}

unique_domains = sorted(set(product_to_domain.values()))
domain_flag: Dict[str, int] = {domain: 0 for domain in unique_domains}


# =========================
# SCRAPING HELPERS
# =========================

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; SocialValueBot/1.0; +https://example.com)"
}


def fetch_url_html(url: str, timeout: int = 10) -> str:
    """Fetch raw HTML from a URL. Return empty string on error."""
    try:
        resp = requests.get(url, headers=HEADERS, timeout=timeout)
        resp.raise_for_status()
        resp.encoding = resp.apparent_encoding or resp.encoding
        return resp.text
    except Exception:
        return ""


def html_to_text(html: str) -> str:
    """
    Convert HTML to visible text:
      - remove script/style
      - get body/main/article text
      - normalize whitespace
      - truncate
    """
    if not html:
        return ""

    soup = BeautifulSoup(html, "html.parser")

    for tag in soup(["script", "style", "noscript", "iframe"]):
        tag.decompose()

    main = soup.find("main") or soup.find("article")
    if main:
        text = main.get_text(separator="\n", strip=True)
    else:
        body = soup.body or soup
        text = body.get_text(separator="\n", strip=True)

    text = re.sub(r"\s+\n", "\n", text)
    text = re.sub(r"\n{2,}", "\n\n", text)
    text = re.sub(r"[ \t]{2,}", " ", text)

    max_chars = 6000
    if len(text) > max_chars:
        text = text[:max_chars] + "\n...[truncated]"

    return text


def fetch_homepage_text(domain: str) -> str:
    for scheme in ("https", "http"):
        url = f"{scheme}://{domain}/"
        html = fetch_url_html(url)
        if html:
            text = html_to_text(html)
            if text.strip():
                return text
    return ""


def fetch_product_text(product_url: str) -> str:
    html = fetch_url_html(product_url)
    if not html:
        return ""
    text = html_to_text(html)
    return text


# =========================
# PARSARE JSON
# =========================

def try_parse_json_variants(raw_content: str) -> dict | None:
    if not raw_content:
        return None

    text = raw_content.strip()
    if not text:
        return None

    try:
        return json.loads(text)
    except Exception:
        pass

    if text.startswith("```"):
        text = text.strip("` \n")
        if text.lower().startswith("json"):
            text = text[4:].strip()

    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1 or start >= end:
        return None

    candidate = text[start: end + 1]
    try:
        return json.loads(candidate)
    except Exception:
        return None


# =========================
# SITE SCORE
# =========================

SITE_SYSTEM_PROMPT = """
You are a JSON-only evaluator for the SOCIAL VALUE of online shops.

CONTEXT:
- Scopul este să ajutăm utilizatorii să găsească small businesses locale,
  eco, etice, cu stocuri mai mici, care nu apar ușor în search din cauza
  giganților mass-market cu reclame plătite.
- Ne interesează în special:
  * Small Business (nu corporație, nu marketplace uriaș)
  * Producție locală / artizanală
  * Eco / ethically sourced
  * Stocuri mici / colecții limitate
  * Storytelling autentic
  * Transparență
  * Mass Market Risk (fast fashion, volum mare, low quality)

INPUT:
- Primești un câmp "homepage_text" care conține textul extras din HTML-ul
  homepage-ului real al magazinului (în română, în mare parte).

TASK:
You must score 7 criteria 0–1:

- small_business_score
- local_production_score
- eco_values_score
- limited_catalog_score
- storytelling_score
- transparency_score
- mass_market_risk

If information is missing or unclear, use neutral score 0.5.

Then compute the SITE SCORE using this formula EXACTLY:

SB   = 0.6 * small_business_score + 0.4 * local_production_score
EQ   = 0.6 * eco_values_score     + 0.4 * limited_catalog_score
COMM = 0.5 * storytelling_score   + 0.5 * transparency_score
MM   = mass_market_risk

base       = 0.40 * SB + 0.30 * EQ + 0.30 * COMM
site_score = 100 * base - 20 * MM

Clamp site_score to [0,100]. Round to 1 decimal.

Return STRICT JSON, no commentary, no markdown:

{
  "criteria_scores": {
    "small_business_score": float,
    "local_production_score": float,
    "eco_values_score": float,
    "limited_catalog_score": float,
    "storytelling_score": float,
    "transparency_score": float,
    "mass_market_risk": float
  },
  "site_score": float,
  "reasoning": "scurtă explicație în limba română"
}
"""


def build_site_messages(domain: str, homepage_text: str) -> list[dict]:
    user_payload = {
        "domain": domain,
        "homepage_text": homepage_text,
        "instructions": (
            "Textul este extras REAL din homepage. "
            "Evaluează magazinul după criteriile și formula de mai sus. "
            "Folosește scor neutru 0.5 dacă nu ai date clare. "
            "IMPORTANT: Răspunde DOAR cu obiectul JSON, fără text înainte sau după."
        ),
    }

    return [
        {"role": "system", "content": SITE_SYSTEM_PROMPT},
        {"role": "user", "content": json.dumps(user_payload, ensure_ascii=False)},
    ]


def compute_site_score_from_criteria(criteria: Dict[str, float]) -> float:
    def clamp01(x: float) -> float:
        return max(0.0, min(1.0, float(x)))

    small_business_score = clamp01(criteria.get("small_business_score", 0.5))
    local_production_score = clamp01(criteria.get("local_production_score", 0.5))
    eco_values_score = clamp01(criteria.get("eco_values_score", 0.5))
    limited_catalog_score = clamp01(criteria.get("limited_catalog_score", 0.5))
    storytelling_score = clamp01(criteria.get("storytelling_score", 0.5))
    transparency_score = clamp01(criteria.get("transparency_score", 0.5))
    mass_market_risk = clamp01(criteria.get("mass_market_risk", 0.5))

    SB = 0.6 * small_business_score + 0.4 * local_production_score
    EQ = 0.6 * eco_values_score + 0.4 * limited_catalog_score
    COMM = 0.5 * storytelling_score + 0.5 * transparency_score
    MM = mass_market_risk

    base = 0.40 * SB + 0.30 * EQ + 0.30 * COMM
    site_score = 100.0 * base - 20.0 * MM

    site_score = max(0.0, min(100.0, site_score))
    return round(site_score, 1)


def call_lm_studio_for_domain(domain: str, homepage_text: str) -> Dict[str, Any]:
    messages = build_site_messages(domain, homepage_text)
    raw_content = call_lm_studio(messages, temperature=0.2, max_tokens=700)

    parsed = try_parse_json_variants(raw_content)

    if parsed is None:
        criteria_scores = {
            "small_business_score": 0.5,
            "local_production_score": 0.5,
            "eco_values_score": 0.5,
            "limited_catalog_score": 0.5,
            "storytelling_score": 0.5,
            "transparency_score": 0.5,
            "mass_market_risk": 0.5,
        }
        site_score = compute_site_score_from_criteria(criteria_scores)
        return {
            "criteria_scores": criteria_scores,
            "site_score": site_score,
            "raw_site_score_from_model": None,
            "reasoning": "Nu am putut parsa JSON-ul de la model, am folosit scoruri neutre 0.5.",
            "raw_response": raw_content,
            "parse_error": "JSON parse failed",
        }

    criteria_raw = parsed.get("criteria_scores", {}) or {}
    criteria_scores: Dict[str, float] = {}

    expected_keys = [
        "small_business_score",
        "local_production_score",
        "eco_values_score",
        "limited_catalog_score",
        "storytelling_score",
        "transparency_score",
        "mass_market_risk",
    ]

    for key in expected_keys:
        try:
            value = float(criteria_raw.get(key, 0.5))
        except (TypeError, ValueError):
            value = 0.5
        value = max(0.0, min(1.0, value))
        criteria_scores[key] = value

    site_score = compute_site_score_from_criteria(criteria_scores)
    reasoning = parsed.get("reasoning", "").strip() or "Modelul nu a furnizat o explicație detaliată."
    raw_site_score = parsed.get("site_score", None)

    return {
        "criteria_scores": criteria_scores,
        "site_score": site_score,
        "raw_site_score_from_model": raw_site_score,
        "reasoning": reasoning,
        "raw_response": raw_content,
        "parse_error": None,
    }


def compute_site_scores(domain_flag_map: Dict[str, int]):
    site_scores: Dict[str, float] = {}
    site_details: Dict[str, Any] = {}

    for domain, flag in domain_flag_map.items():
        if flag != 0:
            continue

        homepage_text = fetch_homepage_text(domain)
        data = call_lm_studio_for_domain(domain, homepage_text)

        score = data["site_score"]
        site_scores[domain] = score
        site_details[domain] = data

    return site_scores, site_details


# =========================
# PRODUCT SCORE
# =========================

PRODUCT_SYSTEM_PROMPT = """
You are a JSON-only evaluator for the SOCIAL VALUE of a SINGLE PRODUCT
in an online shop.

You receive:
- product_url
- domain
- product_page_text (in Romanian, scraped from the REAL product page)
- domain_site_score (0–100), which represents the social value of the shop.

You must evaluate the product on 7 criteria (0–1):

- material_quality_score
- material_sustainability_score
- production_ethics_score
- durability_repairability_score
- local_craft_value_score
- uniqueness_design_story_score
- greenwashing_risk

If information is missing, use neutral 0.5.

Then compute PRODUCT SCORE with this formula:

Let:

MS = material_sustainability_score
MQ = material_quality_score
PE = production_ethics_score
DU = durability_repairability_score
LC = local_craft_value_score
UN = uniqueness_design_story_score
GW = greenwashing_risk
SITE = domain_site_score / 100.0

Q = 0.25 * MS + 0.15 * MQ + 0.20 * PE + 0.10 * DU + 0.15 * LC + 0.15 * UN

base = 0.70 * Q + 0.30 * SITE

product_score = 100 * base - 10 * GW

Clamp product_score to [0, 100]. Round to 1 decimal.

Return STRICT JSON, no commentary, no markdown:

{
  "criteria_scores": {
    "material_quality_score": float,
    "material_sustainability_score": float,
    "production_ethics_score": float,
    "durability_repairability_score": float,
    "local_craft_value_score": float,
    "uniqueness_design_story_score": float,
    "greenwashing_risk": float
  },
  "product_score": float,
  "reasoning": "scurtă explicație în limba română despre plusurile și minusurile produsului"
}
"""


def compute_product_score_from_criteria(
    criteria: Dict[str, float],
    domain_site_score: float,
) -> float:
    def clamp01(x: float) -> float:
        return max(0.0, min(1.0, float(x)))

    MQ = clamp01(criteria.get("material_quality_score", 0.5))
    MS = clamp01(criteria.get("material_sustainability_score", 0.5))
    PE = clamp01(criteria.get("production_ethics_score", 0.5))
    DU = clamp01(criteria.get("durability_repairability_score", 0.5))
    LC = clamp01(criteria.get("local_craft_value_score", 0.5))
    UN = clamp01(criteria.get("uniqueness_design_story_score", 0.5))
    GW = clamp01(criteria.get("greenwashing_risk", 0.5))

    SITE = max(0.0, min(1.0, domain_site_score / 100.0))

    Q = 0.25 * MS + 0.15 * MQ + 0.20 * PE + 0.10 * DU + 0.15 * LC + 0.15 * UN
    base = 0.70 * Q + 0.30 * SITE

    product_score = 100.0 * base - 10.0 * GW
    product_score = max(0.0, min(100.0, product_score))
    return round(product_score, 1)


def build_product_messages(
    product_url: str,
    domain: str,
    product_text: str,
    domain_site_score: float,
) -> list[dict]:
    user_payload = {
        "product_url": product_url,
        "domain": domain,
        "product_page_text": product_text,
        "domain_site_score": domain_site_score,
        "instructions": (
            "Textul este extras REAL din pagina de produs. "
            "Evaluează produsul după criteriile și formula de mai sus. "
            "Folosește scor 0.5 dacă nu ai date clare. "
            "IMPORTANT: Răspunde DOAR cu obiectul JSON, fără text înainte sau după."
        ),
    }

    return [
        {"role": "system", "content": PRODUCT_SYSTEM_PROMPT},
        {"role": "user", "content": json.dumps(user_payload, ensure_ascii=False)},
    ]


def call_lm_studio_for_product(
    product_url: str,
    domain: str,
    domain_site_score: float,
    product_text: str,
) -> Dict[str, Any]:
    messages = build_product_messages(product_url, domain, product_text, domain_site_score)
    raw_content = call_lm_studio(messages, temperature=0.2, max_tokens=700)

    parsed = try_parse_json_variants(raw_content)

    if parsed is None:
        criteria_scores = {
            "material_quality_score": 0.5,
            "material_sustainability_score": 0.5,
            "production_ethics_score": 0.5,
            "durability_repairability_score": 0.5,
            "local_craft_value_score": 0.5,
            "uniqueness_design_story_score": 0.5,
            "greenwashing_risk": 0.5,
        }
        product_score = compute_product_score_from_criteria(criteria_scores, domain_site_score)
        return {
            "criteria_scores": criteria_scores,
            "product_score": product_score,
            "raw_product_score_from_model": None,
            "reasoning": "Nu am putut parsa JSON-ul de la model pentru produs, scoruri neutre 0.5.",
            "raw_response": raw_content,
            "parse_error": "JSON parse failed",
        }

    criteria_raw = parsed.get("criteria_scores", {}) or {}
    criteria_scores: Dict[str, float] = {}

    expected_keys = [
        "material_quality_score",
        "material_sustainability_score",
        "production_ethics_score",
        "durability_repairability_score",
        "local_craft_value_score",
        "uniqueness_design_story_score",
        "greenwashing_risk",
    ]

    for key in expected_keys:
        try:
            value = float(criteria_raw.get(key, 0.5))
        except (TypeError, ValueError):
            value = 0.5
        value = max(0.0, min(1.0, value))
        criteria_scores[key] = value

    product_score = compute_product_score_from_criteria(criteria_scores, domain_site_score)
    reasoning = parsed.get("reasoning", "").strip() or "Modelul nu a furnizat o explicație detaliată."
    raw_product_score = parsed.get("product_score", None)

    return {
        "criteria_scores": criteria_scores,
        "product_score": product_score,
        "raw_product_score_from_model": raw_product_score,
        "reasoning": reasoning,
        "raw_response": raw_content,
        "parse_error": None,
    }


def compute_product_scores(
    product_links: list[str],
    product_to_domain: Dict[str, str],
    site_scores: Dict[str, float],
):
    product_scores: Dict[str, float] = {}
    product_details: Dict[str, Any] = {}

    for url in product_links:
        domain = product_to_domain[url]
        domain_site_score = site_scores.get(domain, 50.0)
        product_text = fetch_product_text(url)

        data = call_lm_studio_for_product(url, domain, domain_site_score, product_text)

        score = data["product_score"]
        product_scores[url] = score
        product_details[url] = {
            **data,
            "domain": domain,
            "domain_site_score_used": domain_site_score,
        }

    return product_scores, product_details


# =========================
# MAIN
# =========================

def main():
    site_scores, _ = compute_site_scores(domain_flag)

    product_scores, _ = compute_product_scores(
        product_links,
        product_to_domain,
        site_scores,
    )

    print("\n=== PRODUCT SCORES (ALL) ===")
    for url, score in product_scores.items():
        print(f"{score:5.1f}  |  {url}")

    # ------------------------
    # TOP 5 PRODUSE
    # ------------------------
    print("\n=== TOP 5 PRODUSE CU CEL MAI MARE SCOR ===")

    top5 = sorted(
        product_scores.items(),
        key=lambda x: x[1],
        reverse=True
    )[:5]

    for score, url in [(s, u) for u, s in top5]:
        print(f"{score:5.1f}  |  {url}")


if __name__ == "__main__":
    main()
