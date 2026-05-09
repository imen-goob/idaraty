"""
documents.py — Nœud de recherche de documents LangGraph
Fix : extraction de mots-clés plus précise + scoring plus strict
"""
from typing import Dict, List
from database import SessionLocal
from sqlalchemy import text
import re

# ── Stop words ────────────────────────────────────────────────────────────────
STOP_WORDS = {
    "je", "tu", "il", "me", "le", "la", "les", "un", "une", "des",
    "du", "de", "et", "ou", "en", "au", "aux", "que", "qui", "quoi",
    "pour", "par", "sur", "pas", "ne", "se", "ce", "sa", "son", "mon",
    "veux", "voudrais", "cherche", "besoin", "faut", "avoir", "obtenir",
    "comment", "donner", "donnez", "envoyer", "voir", "trouver",
    "aide", "merci", "bonjour", "svp", "stp", "faire", "faire",
    # Mots génériques documents (présents dans TOUS les docs → inutiles)
    "formulaire", "document", "pdf", "papier", "telecharger", "telechargement",
    "forme", "fiche", "imprime", "imprimé", "fichier", "dossier", "demande",
    # Arabe
    "أريد", "أبغى", "أحتاج", "عطيني", "ابعثلي", "أرسل", "حمّلني",
    "استمارة", "نموذج", "وثيقة", "ملف", "تحميل", "تنزيل", "ورقة",
    "مستند", "رابط", "عندك", "ممكن", "لو", "من", "في", "على",
}

# ── Synonymes : élargir la recherche pour certains termes ────────────────────
SYNONYMS = {
    "cin":        ["cin", "carte identité", "carte nationale", "identité nationale", "carte d identité"],
    "passeport":  ["passeport", "passport"],
    "permis":     ["permis", "conduire", "permis conduire"],
    "naissance":  ["naissance", "acte naissance", "extrait naissance"],
    "mariage":    ["mariage", "acte mariage"],
    "cnam":       ["cnam", "assurance maladie", "remboursement", "soins"],
}

# ── Mots-clés de procédures dans les questions hybrides ─────────────────────
# Ces mots indiquent la procédure principale (RAG), pas le document
PROCEDURE_WORDS = {
    "obtenir", "renouveler", "demander", "créer", "ouvrir",
    "procédure", "étapes", "comment", "faire", "première fois",
}


def _extract_doc_keywords(question: str) -> List[str]:
    """
    Extrait les mots-clés du SUJET du document demandé.
    Ignore les mots de procédure pour ne garder que le sujet précis.
    """
    q = question.lower().strip()
    q = re.sub(r'[?!.,;:\'"()\-_]+', ' ', q)
    words = re.findall(r'\w{2,}', q)

    # Retirer stop words
    keywords = [w for w in words if w not in STOP_WORDS]

    # Chercher des synonymes connus
    expanded = []
    for kw in keywords:
        expanded.append(kw)
        for canonical, variants in SYNONYMS.items():
            if kw in variants or kw == canonical:
                expanded.extend(variants)
                if canonical not in expanded:
                    expanded.append(canonical)

    # Dédupliquer
    seen = set()
    unique = []
    for w in expanded:
        if w not in seen:
            seen.add(w)
            unique.append(w)

    # Trier par longueur décroissante
    unique.sort(key=len, reverse=True)

    print(f"   🔑 Mots-clés documents: {unique[:6]}")
    return unique[:6]


def _score_document(doc: dict, keywords: List[str]) -> int:
    """
    Score strict : seuls les documents contenant les mots-clés du sujet
    sont retenus. Les mots longs comptent plus.
    """
    searchable = " ".join([
        (doc.get("nom_procedure") or "").lower(),
        (doc.get("description_fr") or "").lower(),
        (doc.get("description_ar") or "").lower(),
        (doc.get("nom_fichier") or "").lower(),
        (doc.get("tags_fr") or "").lower(),
        (doc.get("tags_ar") or "").lower(),
    ])
    score = 0
    for kw in keywords:
        if kw in searchable:
            # Bonus si c'est dans nom_procedure (plus pertinent)
            proc = (doc.get("nom_procedure") or "").lower()
            if kw in proc:
                score += len(kw) * 4
            else:
                score += len(kw) * 2
    return score


def documents_search_node(state: Dict) -> Dict:
    question      = state.get("question", "")
    detected_lang = state.get("detected_language", "fr")
    print(f"📄 [NŒUD DOCUMENTS] Recherche: '{question}' (lang={detected_lang})")

    results = _search_documents(question)

    if not results:
        response = (
            "عذراً، لم أجد أي وثيقة متعلقة بطلبك.\n💡 جرّب: «أريد جواز السفر» أو «أريد بطاقة التعريف»"
            if detected_lang == "ar" else
            "Désolé, aucun document trouvé.\n💡 Essayez: «formulaire passeport» ou «formulaire CIN»"
        )
        return {**state, "documents_results": [], "documents_response": response}

    return {
        **state,
        "documents_results":  results,
        "documents_response": _format_documents_response(results, detected_lang),
    }


def _search_documents(question: str) -> List[Dict]:
    db = SessionLocal()
    try:
        keywords = _extract_doc_keywords(question)
        if not keywords:
            return []

        conds = " OR ".join([
            f"LOWER(nom_procedure) LIKE :kw{i} "
            f"OR LOWER(tags_fr) LIKE :kw{i} "
            f"OR LOWER(tags_ar) LIKE :kw{i} "
            f"OR LOWER(description_fr) LIKE :kw{i} "
            f"OR LOWER(description_ar) LIKE :kw{i} "
            f"OR LOWER(nom_fichier) LIKE :kw{i}"
            for i, _ in enumerate(keywords)
        ])
        params = {f"kw{i}": f"%{kw}%" for i, kw in enumerate(keywords)}

        rows = db.execute(text(f"""
            SELECT id, nom_procedure, nom_fichier, chemin_fichier, type,
                   description_fr, description_ar,
                   COALESCE(tags_fr, '') as tags_fr,
                   COALESCE(tags_ar, '') as tags_ar
            FROM documents
            WHERE {conds}
            LIMIT 20
        """), params).fetchall()

        if not rows:
            return []

        candidates = [
            {
                "id": r[0], "nom_procedure": r[1], "nom_fichier": r[2],
                "chemin_fichier": r[3], "type": r[4],
                "description_fr": r[5], "description_ar": r[6],
                "tags_fr": r[7], "tags_ar": r[8],
            }
            for r in rows
        ]

        # Scorer
        scored = [(doc, _score_document(doc, keywords)) for doc in candidates]
        scored.sort(key=lambda x: x[1], reverse=True)

        print(f"   📊 Scores: {[(d['nom_procedure'][:25], s) for d, s in scored[:5]]}")

        best_score = scored[0][1]
        if best_score == 0:
            return []

        # ── Seuil plus strict : 70% du meilleur score (au lieu de 60%) ──
        # Cela évite les faux positifs (ex: passeport retourné pour CIN)
        threshold = best_score * 0.70
        top = [doc for doc, s in scored if s >= threshold]

        # Max 3 résultats
        return top[:3]

    except Exception as e:
        print(f"❌ Erreur recherche documents: {e}")
        return []
    finally:
        db.close()


def _format_documents_response(results: List[Dict], lang: str) -> str:
    icons = {"formulaire": "📋", "guide": "📖", "attestation": "📜", "autre": "📄"}
    if lang == "ar":
        out = f"📄 وجدت **{len(results)}** وثيقة :\n\n"
        for r in results:
            desc = r.get("description_ar") or r.get("description_fr") or r["nom_procedure"]
            out += f"**{icons.get(r['type'], '📄')} {desc}**\n"
            out += f"   🔗 [تحميل الملف]({r['chemin_fichier']})\n"
            out += f"   📁 `{r['nom_fichier']}`\n\n"
        out += "---\n💡 انقر على الرابط لتحميل الوثيقة."
    else:
        out = f"📄 J'ai trouvé **{len(results)}** document(s) :\n\n"
        for r in results:
            desc = r.get("description_fr") or r["nom_procedure"]
            out += f"**{icons.get(r['type'], '📄')} {desc}**\n"
            out += f"   🔗 [Télécharger]({r['chemin_fichier']})\n"
            out += f"   📁 `{r['nom_fichier']}`\n\n"
        out += "---\n💡 Cliquez sur le lien pour télécharger le PDF."
    return out