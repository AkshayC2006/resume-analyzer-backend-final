from fastapi import FastAPI, File, UploadFile, Form
from fastapi.middleware.cors import CORSMiddleware
from typing import List
import pdfplumber
import docx
import os
from resume_parser import extract_name, extract_email, extract_phone, gpt_match_resume_to_job
from PIL import Image
import pytesseract

pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def extract_text(file):
    filename = file.filename.lower()

    if filename.endswith(".pdf"):
        with pdfplumber.open(file.file) as pdf:
            return " ".join(page.extract_text() for page in pdf.pages if page.extract_text())

    elif filename.endswith(".docx"):
        doc = docx.Document(file.file)
        return " ".join([para.text for para in doc.paragraphs])

    elif filename.endswith((".png", ".jpg", ".jpeg")):
        image = Image.open(file.file)
        return pytesseract.image_to_string(image)

    else:
        raise ValueError("Unsupported file type. Only .pdf, .docx, and image files are allowed.")

@app.post("/upload_resume")
async def upload_resume(file: UploadFile = File(...), job_description: str = Form(...)):
    try:
        text = extract_text(file)
    except ValueError as ve:
        return {"error": str(ve)}

    try:
        gpt_response = gpt_match_resume_to_job(text, job_description)
        if not gpt_response:
            return {"error": "Failed to get a valid response from GPT"}

        return {
            "name": gpt_response.get("name") or extract_name(text),
            "email": gpt_response.get("email") or extract_email(text),
            "phone": gpt_response.get("phone") or extract_phone(text),
            "match_score": gpt_response.get("match_score", 0),
            "categories": gpt_response.get("categories", {}),
            "feedback": gpt_response.get("feedback", {})
        }

    except Exception as e:
        print("Error during GPT processing:", e)
        return {"error": str(e)}

@app.post("/upload_bulk_resumes")
async def upload_bulk_resumes(files: List[UploadFile] = File(...), job_description: str = Form(...)):
    results = []

    for file in files:
        try:
            text = extract_text(file)
            gpt_response = gpt_match_resume_to_job(text, job_description)

            results.append({
                "filename": file.filename,
                "name": gpt_response.get("name") or extract_name(text),
                "email": gpt_response.get("email") or extract_email(text),
                "phone": gpt_response.get("phone") or extract_phone(text),
                "match_score": gpt_response.get("match_score", 0),
                "categories": gpt_response.get("categories", {}),
                "feedback": gpt_response.get("feedback", {})
            })
        except Exception as e:
            print(f"Error processing file {file.filename}: {e}")
            results.append({
                "filename": file.filename,
                "error": str(e)
            })

    # Sort results by match_score descending
    sorted_results = sorted(results, key=lambda x: x.get("match_score", 0), reverse=True)

    return {"results": sorted_results}
