"""
hybrid.py — Nœud Hybride Intelligent v5
Gère toutes les combinaisons :
  - rag+docs   → docs + RAG
  - rag+maps   → maps + RAG
  - docs+maps  → docs + maps (sans RAG)
  - full       → docs + maps + RAG
"""
from typing import Dict
from rag.nodes.documents import documents_search_node
from rag.nodes.maps import maps_search_node


def hybrid_node(state: Dict) -> Dict:
    """
    Nœud hybride : exécute docs/maps, prépare pour generate.
    """
    route = state.get("route", "rag")
    lang = state.get("detected_language", "fr")
    print(f"🔀 [NŒUD HYBRIDE] Route: {route}")

    new_state = dict(state)

    # ── 1. Exécuter Documents si nécessaire ──────────────────────────────
    if "docs" in route or "full" in route:
        new_state = documents_search_node(new_state)
        docs_count = len(new_state.get('documents_results', []))
        print(f"   📄 Documents: {docs_count} résultat(s)")

    # ── 2. Exécuter Maps si nécessaire ────────────────────────────────────
    if "maps" in route or "full" in route:
        new_state = maps_search_node(new_state)
        maps_count = len(new_state.get('maps_results', []))
        print(f"   🗺️  Maps: {maps_count} résultat(s)")

    # ── 3. Route docs+maps : fusion directe SANS RAG ─────────────────────
    if route == "docs+maps":
        docs_count = len(new_state.get("documents_results", []))
        maps_count = len(new_state.get("maps_results", []))
        place_type = new_state.get("place_type", "lieu")
        city = new_state.get("city", "")

        if lang == "ar":
            summary = "✅ وجدت ما طلبته:\n\n"
            if docs_count > 0:
                summary += f"📄 **{docs_count} وثيقة** متاحة — راجع أدناه\n"
            if maps_count > 0:
                summary += f"🗺️ **{maps_count} موقع** ({place_type} في {city}) — راجع الخريطة"
        else:
            summary = "✅ Voici ce que j'ai trouvé :\n\n"
            if docs_count > 0:
                summary += f"📄 **{docs_count} document(s)** disponible(s) — consultez ci-dessous\n"
            if maps_count > 0:
                summary += f"🗺️ **{maps_count} lieu(x)** ({place_type} à {city}) — consultez la carte"

        new_state["final_response"] = summary
        new_state["hybrid_done"] = True
        print(f"   ✅ docs+maps fusionné — hybrid_done=True")

    # ── 4. Routes rag+docs / rag+maps / full : continuer vers RAG ────────
    else:
        new_state["hybrid_done"] = False
        print(f"   ➡️  Continue vers RAG (retrieve → generate)")

    return new_state