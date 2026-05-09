from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
from database import SessionLocal
from sqlalchemy import text
import os, re

router  = APIRouter(prefix="/documents", tags=["Documents"])
PDF_DIR = os.path.join(os.path.dirname(__file__), "..", "static", "pdfs")

STOP_WORDS = {
    "je", "tu", "il", "me", "le", "la", "les", "un", "une", "des",
    "du", "de", "et", "ou", "en", "au", "que", "qui", "pour", "par",
    "sur", "pas", "ne", "se", "ce", "sa", "son", "veux", "voudrais",
    "cherche", "besoin", "faut", "avoir", "obtenir", "comment",
    "formulaire", "document", "pdf", "papier", "telecharger", "donner",
    "أريد", "أبغى", "أحتاج", "عطيني", "استمارة", "نموذج", "وثيقة", "ملف",
}

def _extract_keywords(question: str) -> list:
    q = question.lower()
    q = re.sub(r'[?!.,;:\'"()]+', ' ', q)
    words = re.findall(r'\w{3,}', q)
    kws   = [w for w in words if w not in STOP_WORDS]
    return sorted(set(kws), key=len, reverse=True)[:5]

def _score(doc: dict, kws: list) -> int:
    searchable = " ".join([
        (doc.get("nom_procedure") or "").lower(),
        (doc.get("description_fr") or "").lower(),
        (doc.get("description_ar") or "").lower(),
        (doc.get("nom_fichier") or "").lower(),
    ])
    return sum(len(kw) for kw in kws if kw in searchable)


class DocumentSearchRequest(BaseModel):
    query:    str
    language: str = "fr"


@router.post("/search")
def search_documents(data: DocumentSearchRequest):
    db  = SessionLocal()
    try:
        kws = _extract_keywords(data.query)
        if not kws:
            return {"success": False, "results": [], "count": 0}

        conds  = " OR ".join([
            f"LOWER(nom_procedure) LIKE :kw{i} OR LOWER(tags_fr) LIKE :kw{i} "
            f"OR LOWER(tags_ar) LIKE :kw{i} OR LOWER(description_fr) LIKE :kw{i} "
            f"OR LOWER(description_ar) LIKE :kw{i}"
            for i, _ in enumerate(kws)
        ])
        params = {f"kw{i}": f"%{kw}%" for i, kw in enumerate(kws)}

        rows = db.execute(text(f"""
            SELECT id, nom_procedure, nom_fichier, chemin_fichier, type,
                   description_fr, description_ar
            FROM documents WHERE {conds} ORDER BY id LIMIT 20
        """), params).fetchall()

        if not rows:
            return {"success": False, "results": [], "count": 0}

        candidates = [
            {"id": r[0], "nom_procedure": r[1], "nom_fichier": r[2],
             "chemin_fichier": r[3], "type": r[4],
             "description_fr": r[5], "description_ar": r[6]}
            for r in rows
        ]

        # Scorer et filtrer
        scored = sorted(
            [(doc, _score(doc, kws)) for doc in candidates],
            key=lambda x: x[1], reverse=True
        )
        best  = scored[0][1]
        seuil = best * 0.6
        top   = [doc for doc, s in scored if s >= seuil][:3]

        return {"success": bool(top), "results": top, "count": len(top)}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()


@router.get("/list")
def list_documents():
    db = SessionLocal()
    try:
        rows = db.execute(text(
            "SELECT id, nom_procedure, nom_fichier, chemin_fichier, type, "
            "description_fr, description_ar FROM documents ORDER BY nom_procedure"
        )).fetchall()
        return {
            "success": True, "count": len(rows),
            "documents": [
                {"id": r[0], "nom_procedure": r[1], "nom_fichier": r[2],
                 "chemin_fichier": r[3], "type": r[4],
                 "description_fr": r[5], "description_ar": r[6]}
                for r in rows
            ]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()


@router.get("/preview/{filename}")
def preview_document(filename: str):
    if ".." in filename or "/" in filename:
        raise HTTPException(status_code=400, detail="Nom de fichier invalide")
    file_path = os.path.join(PDF_DIR, filename)
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail=f"Fichier '{filename}' introuvable")
    return FileResponse(path=file_path, media_type="application/pdf")


@router.get("/download/{filename}")
def download_document(filename: str):
    if ".." in filename or "/" in filename:
        raise HTTPException(status_code=400, detail="Nom de fichier invalide")
    file_path = os.path.join(PDF_DIR, filename)
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail=f"Fichier '{filename}' introuvable")
    return FileResponse(
        path=file_path,
        media_type="application/pdf",
        filename=filename,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'}
    )