"""
router.py — Router Intelligent v5
Routes supportées :
  - rag          → procédure seule
  - maps         → localisation(s)
  - documents    → formulaire(s)
  - rag+docs     → procédure + formulaire(s)
  - rag+maps     → procédure + localisation(s)
  - docs+maps    → formulaire(s) + localisation(s)
  - full         → procédure + formulaire(s) + localisation(s)
"""
from typing import Dict, List
import re

# ── Patterns Documents ────────────────────────────────────────────────────────
DOCUMENT_PATTERNS_FR = [
    r"formulaire", r"télécharger", r"telecharger", r"pdf",
    r"document", r"papier", r"imprimé", r"imprime", r"dossier",
    r"pièce(s)? (à|a) fournir", r"fichier",
    r"(obtenir|avoir|donner|envoyer).{0,15}(formulaire|document|pdf|papier)",
    r"je (veux|voudrais|cherche|ai besoin de).{0,20}(formulaire|pdf|document|papier)",
]
DOCUMENT_PATTERNS_AR = [
    r"استمارة", r"نموذج", r"وثيقة", r"ملف", r"تحميل",
    r"تنزيل", r"ورقة", r"مستند", r"رابط",
    r"أريد.{0,15}(ملف|استمارة|نموذج|وثيقة|pdf)",
    r"(عطيني|ابعثلي|حمّلني|أرسل لي).{0,15}(ملف|استمارة|نموذج|وثيقة)",
]

# ── Patterns Localisation ─────────────────────────────────────────────────────
LOCATION_PATTERNS_FR = [
    r"où (est|se trouve|trouver|sont|puis-je trouver)",
    r"adresse (du|de la|des|d'un|d'une)",
    r"(le|la|les) plus proche",
    r"(donner|donnez|donne).{0,20}(localisation|adresse|lieu|endroit|carte)",
    r"localisation (des|du|de la|de)",
    r"(cherche|je cherche).{0,20}(poste|banque|hôpital|pharmacie|police|municipalité)",
    r"(proche|autour|à proximité)", r"itinéraire",
]
LOCATION_PATTERNS_AR = [
    r"أين (يوجد|توجد|هو|هي|تقع|يقع|أجد)",
    r"عنوان", r"(موقع|مواقع)", r"مكان", r"أقرب",
    r"كيف (أصل|أذهب|أروح)", r"خريطة",
    r"فين (الـ|هو|هي|البريد|البنك)",
    r"وين (الـ|هو|هي|البريد|البنك)",
    r"عطيني (عنوان|موقع)", r"دلّني",
]

# ── Patterns RAG ──────────────────────────────────────────────────────────────
RAG_PATTERNS_FR = [
    r"comment (obtenir|avoir|faire|demander|renouveler|créer|ouvrir|changer|modifier|remplacer|voyager)",
    r"(procédure|étapes?|démarche|conditions?)",
    r"(qu'est-ce que|c'est quoi|expliquer|expliquez)",
    r"(renouveler|remplacer|modifier|changer)",
    r"(délai|durée|combien de temps)",
    r"(coût|prix|tarif|frais|combien)",
    r"(pièces?|documents?) (requis|nécessaires|obligatoires|à fournir)",
    r"(voyager|voyage|visa|séjour|immigration)",
]
RAG_PATTERNS_AR = [
    r"كيف (أحصل|أتحصل|أقدم|أجدد|أفتح|أنجز|أستخرج|أسجل|أحجز|أسافر)",
    r"كيفية", r"طريقة", r"خطوات", r"شروط", r"إجراءات",
    r"(الحصول على|التسجيل|التقديم|الحجز|التجديد|السفر)",
    r"(ما هو|ما هي|اشرح|وضّح)",
]

PLACE_TYPES = {
    "poste": ["poste", "bureau de poste", "البريد", "مكتب البريد"],
    "banque": ["banque", "distributeur", "agence bancaire", "بنك", "البنك"],
    "municipalité": ["municipalité", "mairie", "commune", "بلدية", "البلدية"],
    "police": ["police", "commissariat", "شرطة", "مركز الشرطة"],
    "hôpital": ["hôpital", "clinique", "centre de santé", "مستشفى", "عيادة"],
    "pharmacie": ["pharmacie", "صيدلية"],
}

CITY_MAP = {
    "tunis": "Tunis", "تونس": "Tunis", "sfax": "Sfax", "صفاقس": "Sfax",
    "sousse": "Sousse", "سوسة": "Sousse", "gabes": "Gabes", "gabès": "Gabes", "قابس": "Gabes",
    "bizerte": "Bizerte", "بنزرت": "Bizerte", "nabeul": "Nabeul", "نابل": "Nabeul",
}


def _is_doc(t: str) -> bool:
    return any(re.search(p, t, re.IGNORECASE) for p in DOCUMENT_PATTERNS_FR + DOCUMENT_PATTERNS_AR)

def _is_loc(t: str) -> bool:
    return any(re.search(p, t, re.IGNORECASE) for p in LOCATION_PATTERNS_FR + LOCATION_PATTERNS_AR)

def _is_rag(t: str) -> bool:
    return any(re.search(p, t, re.IGNORECASE) for p in RAG_PATTERNS_FR + RAG_PATTERNS_AR)


def _detect_all_place_types(q_lower: str) -> List[str]:
    """Détecter TOUS les types de lieux mentionnés."""
    found = []
    for ptype, keywords in PLACE_TYPES.items():
        if any(kw in q_lower for kw in keywords):
            if ptype not in found:
                found.append(ptype)
    return found if found else ["lieu"]


def _detect_all_cities(q_lower: str, question: str) -> List[str]:
    """Détecter TOUTES les villes mentionnées."""
    found = []
    for key, canonical in CITY_MAP.items():
        if key in q_lower and canonical not in found:
            found.append(canonical)
    
    if not found:
        matches = re.findall(
            r"(?:à|a |de |en |في|بـ|ب)\s*([A-ZÀ-Öa-zà-ö\u0600-\u06FF]{3,})",
            question
        )
        for m in matches:
            canonical = CITY_MAP.get(m.lower(), m.capitalize())
            if canonical not in found:
                found.append(canonical)
    
    return found if found else ["Sfax"]


def route_question_node(state: Dict) -> Dict:
    """
    Router intelligent avec détection multi-critères.
    """
    question = state["question"]
    q_lower = question.lower().strip()

    # 1. Langue
    arabic_chars = len(re.findall(r'[\u0600-\u06FF]', question))
    detected_language = "ar" if arabic_chars > 3 else "fr"

    # 2. Détecter les signaux
    has_doc = _is_doc(q_lower)
    has_loc = _is_loc(q_lower)
    has_rag = _is_rag(q_lower)

    # 3. Détecter tous les lieux et villes
    all_place_types = _detect_all_place_types(q_lower)
    all_cities = _detect_all_cities(q_lower, question)

    detected_type = all_place_types[0] if all_place_types else "lieu"
    detected_city = all_cities[0] if all_cities else "Sfax"

    # 4. Déterminer la route
    signals = sum([has_doc, has_loc, has_rag])

    if signals >= 2:
        if has_rag and has_doc and has_loc:
            route = "full"
            print(f"🌟 [ROUTER] → FULL (RAG+DOCS+MAPS) — lang={detected_language}")
        elif has_rag and has_doc:
            route = "rag+docs"
            print(f"🔀 [ROUTER] → RAG+DOCS — lang={detected_language}")
        elif has_rag and has_loc:
            route = "rag+maps"
            print(f"🔀 [ROUTER] → RAG+MAPS — lang={detected_language}")
        elif has_doc and has_loc:
            route = "docs+maps"
            print(f"🔀 [ROUTER] → DOCS+MAPS — lang={detected_language}")
        else:
            route = "rag+docs"
            print(f"🔀 [ROUTER] → RAG+DOCS (fallback) — lang={detected_language}")

    elif has_doc:
        route = "documents"
        print(f"📄 [ROUTER] → DOCUMENTS — lang={detected_language}")
    elif has_loc:
        route = "maps"
        print(f"🗺️ [ROUTER] → MAPS — types={all_place_types}, villes={all_cities}")
    else:
        route = "rag"
        print(f"📚 [ROUTER] → RAG — lang={detected_language}")

    return {
        **state,
        "route": route,
        "detected_language": detected_language,
        "place_type": detected_type,
        "city": detected_city,
        "all_place_types": all_place_types,
        "all_cities": all_cities,
    }