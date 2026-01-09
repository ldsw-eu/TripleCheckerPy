#!/bin/bash

# Simple test script for TripleChecker

echo "Testing TripleChecker API..."
echo ""

# Check if service is running
echo "1. Health check..."
curl -s http://localhost:8080/health | python -m json.tool
echo ""
echo ""

# Get API info
echo "2. API info..."
curl -s http://localhost:8080/api/info | python -m json.tool
echo ""
echo ""

# Test with RDF namespace
echo "3. Checking RDF syntax namespace..."
curl -s "http://localhost:8080/check?uri=http://www.w3.org/1999/02/22-rdf-syntax-ns" | python -m json.tool | head -50
echo ""
echo "(truncated for readability)"
echo ""

echo "Tests complete!"
