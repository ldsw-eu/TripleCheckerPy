"""
FastAPI application for TripleChecker
RDF data validation service
"""

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, HttpUrl, Field
from typing import Optional, Dict, Any
import os
from pathlib import Path
from checker import TripleChecker

# Configuration
BASE_DIR = Path(__file__).parent
CACHE_DIR = BASE_DIR / "cache"
NAMESPACES_FILE = BASE_DIR / "etc" / "namespaces.tsv"
CACHE_AGE = 14 * 24 * 60 * 60  # 14 days in seconds

# Initialize FastAPI app
app = FastAPI(
    title="RDF Triple-Checker",
    description="Find typos and common errors in RDF data",
    version="2.0.0",
)

# CORS middleware for web frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize TripleChecker
checker_config = {
    "cache": str(CACHE_DIR),
    "namespaces": str(NAMESPACES_FILE),
    "cacheUnknownNamespaces": False,
    "reloadCache": False,
    "cacheAge": CACHE_AGE,
}
triple_checker = TripleChecker(checker_config)


class CheckRequest(BaseModel):
    """Request model for checking RDF data"""
    uri: str = Field(..., description="URI or URL that resolves to RDF triples")


class CheckResponse(BaseModel):
    """Response model for check results"""
    uri: str
    loaded: bool
    load_errors: Optional[list] = None
    triples_count: Optional[int] = None
    datatype_errors: Optional[Dict[str, Any]] = None
    namespaces: Optional[Dict[str, Any]] = None


@app.get("/", response_class=HTMLResponse)
async def root():
    """Serve the main HTML interface"""
    html_file = BASE_DIR / "static" / "index.html"
    if html_file.exists():
        with open(html_file, 'r', encoding='utf-8') as f:
            return HTMLResponse(content=f.read())
    
    # Fallback simple HTML if file doesn't exist yet
    return HTMLResponse(content="""
    <!DOCTYPE html>
    <html>
    <head>
        <title>RDF Triple-Checker</title>
        <meta charset="UTF-8">
    </head>
    <body>
        <h1>RDF Triple-Checker</h1>
        <p>API is running. Use POST /check to validate RDF data.</p>
        <p>Documentation: <a href="/docs">/docs</a></p>
    </body>
    </html>
    """)


@app.get("/health")
async def health():
    """Health check endpoint for Cloud Run"""
    return {"status": "healthy", "service": "triple-checker"}


@app.post("/check", response_model=CheckResponse)
async def check_rdf(request: CheckRequest):
    """
    Check an RDF URI for errors and typos
    
    This endpoint validates:
    - Namespace usage against prefix.cc dictionary
    - Term existence in declared namespaces
    - XSD datatype correctness
    - Potential typos using Levenshtein distance
    """
    try:
        result = triple_checker.check_uri(request.uri)
        return JSONResponse(content=result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/check")
async def check_rdf_get(uri: str = Query(..., description="URI or URL that resolves to RDF triples")):
    """
    Check an RDF URI for errors and typos (GET method for bookmarklet)
    
    This is the same as POST /check but accessible via GET for browser bookmarklets
    """
    try:
        result = triple_checker.check_uri(uri)
        return JSONResponse(content=result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Serve static files (CSS, JS) if they exist
static_dir = BASE_DIR / "static"
if static_dir.exists():
    app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")


if __name__ == "__main__":
    import uvicorn
    
    # For development
    uvicorn.run(
        "app:app",
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 8080)),
        reload=True
    )
