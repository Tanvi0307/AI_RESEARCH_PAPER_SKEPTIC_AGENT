"""
main.py
FastAPI entry point for the AI Research Paper Skeptic Agent.

Endpoints:
  GET  /api/health          -> liveness check
  POST /api/analyze/text    -> analyze pasted abstract/text
  POST /api/analyze/file    -> analyze an uploaded file: PDF, DOCX, or an
                                image (typed/handwritten, OCR'd)
  GET  /api/logs            -> recent run history (for the evaluation sheet)
"""

from __future__ import annotations
import os
import requests
from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from pdf_utils import extract_text_from_pdf, chunk_text
from ocr_utils import (
    extract_text_from_docx,
    ocr_image,
    ocr_scanned_pdf,
    looks_like_scan,
)
from skeptic_agent import run_skeptic_review
from database import init_db, log_run, get_recent_runs

app = FastAPI(title="AI Research Paper Skeptic Agent", version="1.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # relax for local student/demo use; tighten for prod
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

IMAGE_EXTENSIONS = (".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tiff")


@app.on_event("startup")
def _startup():
    init_db()


import traceback

@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    print("=" * 80)
    traceback.print_exc()
    print("=" * 80)

    return JSONResponse(
        status_code=500,
        content={
            "detail": str(exc),
        },
    )


class TextAnalyzeRequest(BaseModel):
    title: str = "Untitled input"
    text: str


@app.get("/api/health")
def health():
    ollama_host = os.getenv("OLLAMA_HOST", "http://localhost:11434")
    ollama_model = os.getenv("OLLAMA_MODEL", "llama3.1")
    ollama_reachable = False
    try:
        resp = requests.get(f"{ollama_host}/api/tags", timeout=2)
        ollama_reachable = resp.ok
    except Exception:
        ollama_reachable = False

    return {
        "status": "ok",
        "ollama_reachable": ollama_reachable,
        "ollama_model": ollama_model,
    }


@app.post("/api/analyze/text")
def analyze_text(payload: TextAnalyzeRequest):
    if not payload.text or len(payload.text.strip()) < 40:
        raise HTTPException(status_code=400, detail="Please provide at least a few sentences of paper text.")

    chunks = chunk_text(payload.text)
    review = run_skeptic_review(payload.title, chunks)
    review["source_type"] = "text"
    run_id = log_run(review)
    review["run_id"] = run_id
    return review


@app.post("/api/analyze/file")
async def analyze_file(
    file: UploadFile = File(...),
    title: str = Form(None),
    handwritten: bool = Form(False),
):
    print("=" * 80)
    print("ENTERED /api/analyze/file")

    filename = file.filename or "uploaded_file"
    print("Filename:", filename)

    lower_name = filename.lower()
    file_bytes = await file.read()
    print("File size:", len(file_bytes), "bytes")

    source_type = "unknown"
    raw_text = ""
    ocr_used = False

    try:
        if lower_name.endswith(".pdf"):
            print("Reading PDF...")
            raw_text = extract_text_from_pdf(file_bytes)
            print("PDF text extracted.")
            print("Extracted characters:", len(raw_text))

            source_type = "pdf"

            if looks_like_scan(raw_text):
                print("Scanned PDF detected. Running OCR...")
                raw_text = ocr_scanned_pdf(file_bytes, handwritten=handwritten)
                print("OCR completed.")
                print("OCR characters:", len(raw_text))

                source_type = "scanned_pdf_ocr"
                ocr_used = True

        elif lower_name.endswith(".docx"):
            print("Reading DOCX...")
            raw_text = extract_text_from_docx(file_bytes)
            print("DOCX extracted.")
            print("Characters:", len(raw_text))
            source_type = "docx"

        elif lower_name.endswith(IMAGE_EXTENSIONS):
            print("Running OCR on image...")
            raw_text = ocr_image(file_bytes, handwritten=handwritten)
            print("OCR completed.")
            print("Characters:", len(raw_text))

            source_type = (
                "handwritten_image_ocr"
                if handwritten
                else "image_ocr"
            )
            ocr_used = True

        else:
            print("Unsupported file type.")
            raise HTTPException(
                status_code=400,
                detail="Unsupported file type. Please upload a PDF, DOCX, PNG or JPG.",
            )

    except HTTPException:
        raise

    except Exception as e:
        print("ERROR while reading file:")
        traceback.print_exc()
        raise HTTPException(
            status_code=422,
            detail=f"Could not read file: {e}",
        )

    print("Checking extracted text...")

    if not raw_text or len(raw_text.strip()) < 40:
        print("Very little text extracted.")
        hint = (
            "OCR found very little text."
            if ocr_used
            else "No extractable text found in this file."
        )
        raise HTTPException(status_code=422, detail=hint)

    print("Chunking text...")
    chunks = chunk_text(raw_text)
    print("Chunks created:", len(chunks))

    try:
        print("Running skeptic review...")
        review = run_skeptic_review(title or filename, chunks)
        print("Skeptic review completed.")

    except Exception:
        print("ERROR inside run_skeptic_review()")
        traceback.print_exc()
        raise

    review["source_type"] = source_type
    review["ocr_used"] = ocr_used

    print("Saving to database...")
    run_id = log_run(review)
    review["run_id"] = run_id

    print("Finished successfully.")
    print("=" * 80)

    return review

@app.get("/api/logs")
def logs(limit: int = 20):
    return get_recent_runs(limit)
