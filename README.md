# TripleChecker - Python/FastAPI Edition

RDF data validation tool that helps find typos and common errors in RDF triples.

**Original PHP version**: (c) 2012-14 Christopher Gutteridge, University of Southampton  
**Python FastAPI port**: 2026  
**Contributors**: Lars G. Svensson (XSD datatype validation rules)

## Features

- **Namespace Validation**: Compares namespaces against 1,189+ popular prefixes from prefix.cc
- **Term Validation**: Verifies that classes and properties exist in their declared namespaces
- **XSD Datatype Validation**: Validates literal values against 20+ XSD datatype specifications
- **Typo Detection**: Uses Levenshtein distance to identify probable typos
- **Multiple Interfaces**: Web UI, REST API, and JSON output
- **Caching**: Caching of namespace definitions (14-day default)

## Quick Start

### Local Development

```bash
# Install dependencies
pip install -r requirements.txt

# Run the application
python app.py
```

Visit http://localhost:8080 to use the web interface.

### Docker Build

The Dockerfile uses a **multistage build** to minimize image size:

- **Stage 1 (builder)**: Installs gcc/g++ and compiles Python packages with native extensions
- **Stage 2 (runtime)**: Copies only the compiled packages and application code

This results in a **199 MB** final image (vs ~300 MB single-stage build).

```bash
# Build the container (works with Docker or Podman)
docker build -t triplechecker .
# or
podman build -t triplechecker .

# Run locally
docker run -p 8080:8080 triplechecker
# or
podman run -p 9090:8080 triplechecker
```

**Security features**:
- Runs as non-root user (appuser, uid 1000)
- Minimal attack surface (no build tools in runtime image)
- Python 3.12-slim base for latest security patches

## API Usage

### Check an RDF URI

**POST /check**

```bash
curl -X POST "http://localhost:8080/check" \
  -H "Content-Type: application/json" \
  -d '{"uri": "https://example.org/data.rdf"}'
```

**GET /** (for bookmarklets; **retains the same request URL format as the original PHP tool for the ease of migration**)

```bash
curl "http://localhost:8080/?uri=https://example.org/data.rdf"
```

### Response Format

```json
{
  "uri": "https://example.org/data.rdf",
  "loaded": true,
  "triples_count": 42,
  "namespaces": {
    "http://xmlns.com/foaf/0.1/": {
      "found": true,
      "prefix": "foaf",
      "terms": {
        "Person": {
          "count": 5,
          "type": "class",
          "found": true
        }
      }
    }
  },
  "datatype_errors": {}
}
```

## Typo Detection

The checker uses Levenshtein edit distance to identify potential typos:

- **Distance ≤ 3**: "VERY close match" - probable typo
- **Distance ≤ 8**: "Somewhat similar" - possible typo  
- **Distance > 8**: No match to common namespaces

## XSD Datatype Validation

Validates literals against 20+ XSD datatypes including:
- Numeric types: `int`, `long`, `byte`, `short`, `decimal`, `float`, `double`
- Unsigned types: `unsignedInt`, `unsignedLong`, `unsignedShort`, `unsignedByte`
- Integer variants: `positiveInteger`, `negativeInteger`, `nonNegativeInteger`, `nonPositiveInteger`
- Date/Time: `dateTime`, `date`, `time`, `gYear`, `gYearMonth`, `gDay`, `gMonthDay`, `duration`
- Other: `boolean`, `hexBinary`, `base64Binary`

Each datatype is checked against:
1. **Regex pattern** - syntactic correctness
2. **Range limits** (min/max) - semantic correctness

## Configuration

Configuration is handled in [app.py](app.py):

```python
checker_config = {
    "cache": "./cache",              # Cache directory path
    "namespaces": "./etc/namespaces.tsv",  # Namespace dictionary
    "cacheUnknownNamespaces": False, # Cache non-standard namespaces?
    "reloadCache": False,            # Force cache refresh?
    "cacheAge": 14 * 24 * 60 * 60,  # Cache age in seconds (14 days)
}
```

## Updating the Namespace Dictionary

The namespace dictionary comes from prefix.cc:

```bash
curl http://prefix.cc/popular/all.file.txt > etc/namespaces.tsv
```

Rebuild the container after updating.

## Credits

- **Christopher Gutteridge** - Original PHP implementation
- **Lars G. Svensson** - XSD datatype validation rules
- **prefix.cc** - Namespace dictionary source
