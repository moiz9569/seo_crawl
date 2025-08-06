from fastapi import FastAPI, Query
from fastapi.responses import JSONResponse
import requests
from seo_utils import analyze_page

app = FastAPI()

@app.get("/")
def root():
    return {"message": "SEO Analyzer API is running"}

@app.get("/analyze")
def analyze(url: str = Query(..., description="Website URL to analyze")):
    try:
        html = requests.get(url, timeout=10).text
        result = analyze_page(url, html)
        return JSONResponse(content=result)
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e)})
