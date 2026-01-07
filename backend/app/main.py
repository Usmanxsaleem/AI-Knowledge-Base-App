from fastapi import FastAPI
from app.db.database import engine
from app.db import models
from fastapi import UploadFile, File, Depends, HTTPException
from sqlalchemy.orm import Session
import shutil
import os

from app.db.database import get_db
from app.db.models import Document
from app.services.pdf_service import extract_text_from_pdf

UPLOAD_DIR = "uploads"

app = FastAPI(title="AI Knowledge Base")

@app.on_event("startup")
def startup():
    models.Base.metadata.create_all(bind=engine)

@app.get("/")
def health():
    return {"status": "ok"}

@app.post("/upload")
def upload_pdf(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    if not file.filename.endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files allowed")

    file_path = os.path.join(UPLOAD_DIR, file.filename)

    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    text = extract_text_from_pdf(file_path)

    if not text:
        raise HTTPException(status_code=400, detail="Could not extract text")

    doc = Document(
        filename=file.filename,
        content=text
    )

    db.add(doc)
    db.commit()
    db.refresh(doc)

    return {
        "message": "PDF uploaded successfully",
        "document_id": doc.id
    }
