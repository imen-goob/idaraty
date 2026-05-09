"""
generation.py — Génération Intelligente v5
Fusionne RAG + DOCS + MAPS dans une seule réponse cohérente.
"""
from typing import Dict
from langchain_core.messages import HumanMessage


def _clean(text: str, max_len: int = 8000) -> str:
    if not text:
        return ""
    return text[:max_len] + ("..." if len(text) > max_len else "")


def generate_response_node(llm):

    def generate(state: Dict) -> Dict:
        print("🤖 [NŒUD GENERATION] Génération de la réponse...")

        lang = state.get("detected_language", "fr")
        route = state.get("route", "rag")
        rag_context = _clean(state.get("context", ""))
        documents_results = state.get("documents_results", [])
        maps_results = state.get("maps_results", [])

        # ── Section RAG ───────────────────────────────────────────────────
        rag_section = ""
        if rag_context.strip():
            if lang == "ar":
                rag_section = f"### معلومات الإجراءات الإدارية:\n{rag_context}\n\n"
            else:
                rag_section = f"### Procédures administratives :\n{rag_context}\n\n"

        # ── Section Documents ─────────────────────────────────────────────
        docs_section = ""
        if documents_results:
            if lang == "ar":
                docs_section = "### الوثائق المتاحة (ستُعرض تلقائياً):\n"
                for d in documents_results[:3]:
                    desc = d.get("description_ar") or d.get("description_fr") or d.get("nom_procedure", "")
                    docs_section += f"  • {desc}\n"
                docs_section += "\n⚠️ لا تكرر ذكر الوثائق — ستُعرض في بطاقة منفصلة\n\n"
            else:
                docs_section = "### Documents disponibles (affichés automatiquement) :\n"
                for d in documents_results[:3]:
                    desc = d.get("description_fr") or d.get("nom_procedure", "")
                    docs_section += f"  • {desc}\n"
                docs_section += "\n⚠️ Ne répète PAS les documents — ils s'affichent séparément\n\n"

        # ── Section Maps ──────────────────────────────────────────────────
        maps_section = ""
        if maps_results:
            if lang == "ar":
                maps_section = f"### المواقع ({len(maps_results)} نتيجة - ستُعرض تلقائياً):\n"
                for p in maps_results[:3]:
                    maps_section += f"  • {p.get('name', '')} - {p.get('address', '')}\n"
                maps_section += "\n⚠️ لا تكرر ذكر المواقع — ستُعرض على الخريطة\n\n"
            else:
                maps_section = f"### Lieux ({len(maps_results)} résultat(s) - affichés automatiquement) :\n"
                for p in maps_results[:3]:
                    maps_section += f"  • {p.get('name', '')} - {p.get('address', '')}\n"
                maps_section += "\n⚠️ Ne répète PAS les lieux — ils s'affichent sur la carte\n\n"

        # ── Construire le prompt ──────────────────────────────────────────
        if lang == "ar":
            system_prompt = f"""أنت مساعد ذكي لمنصة iDaraty.

{rag_section}{docs_section}{maps_section}
### قواعد مهمة:
1. أجب على جميع الأسئلة في الرسالة — لا تتجاهل شيئاً
2. إذا كانت هناك عدة إجراءات، اشرح كل واحدة بالتفصيل
3. رقّم الخطوات بوضوح
4. لا تذكر الوثائق والمواقع — تُعرض تلقائياً
5. أسلوب مهني ولطيف

"""
        else:
            system_prompt = f"""Tu es un assistant intelligent pour iDaraty.

{rag_section}{docs_section}{maps_section}
### RÈGLES IMPORTANTES :
1. Réponds à TOUTES les questions — n'ignore rien
2. S'il y a plusieurs procédures, explique chacune en détail
3. Numérote clairement les étapes
4. Ne mentionne PAS les documents/localisations — ils s'affichent automatiquement
5. Ton professionnel et amical

"""

        # ── Envoyer à Gemini ──────────────────────────────────────────────
        existing_msgs = list(state.get("messages", []))

        if existing_msgs:
            last = existing_msgs[-1]
            if lang == "ar":
                augmented = system_prompt + "السؤال: " + last.content
            else:
                augmented = system_prompt + "Question: " + last.content
            msgs_to_send = existing_msgs[:-1] + [HumanMessage(content=augmented)]
        else:
            msgs_to_send = [HumanMessage(content=system_prompt)]

        try:
            response = llm.invoke(msgs_to_send)
            response_text = response.content
            print(f"✅ Réponse générée ({len(response_text)} chars) — route={route}")
        except Exception as e:
            print(f"❌ Erreur llm.invoke(): {e}")
            response_text = (
                "عذراً، واجهت صعوبة. يرجى إعادة المحاولة."
                if lang == "ar" else
                "Désolé, une erreur est survenue. Veuillez réessayer."
            )

        return {**state, "final_response": response_text}

    return generate