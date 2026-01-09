#!/bin/bash

# Test script to compare Python and PHP implementations

TEST_URI="http://www.w3.org/1999/02/22-rdf-syntax-ns"

echo "==================================="
echo "Regression Testing: Python vs PHP"
echo "==================================="
echo ""
echo "Test URI: $TEST_URI"
echo ""

echo "-----------------------------------"
echo "1. Testing Python version (port 9090)"
echo "-----------------------------------"
echo ""
curl -s "http://localhost:9090/check?uri=$TEST_URI" | python3 -m json.tool > /tmp/python-result.json 2>&1
if [ $? -eq 0 ]; then
    echo "✓ Python version successful"
    echo ""
    echo "Summary:"
    cat /tmp/python-result.json | python3 -c "import json, sys; d=json.load(sys.stdin); print(f\"  Loaded: {d.get('loaded')}\"); print(f\"  Triples: {d.get('triples_count')}\"); print(f\"  Namespaces: {len(d.get('namespaces', {}))}\"); print(f\"  Datatype errors: {len(d.get('datatype_errors', {}))}\
")"
else
    echo "✗ Python version failed"
    cat /tmp/python-result.json
fi

echo ""
echo "-----------------------------------"
echo "2. Testing PHP version (port 8081)"
echo "-----------------------------------"
echo ""
curl -s "http://localhost:8081/?uri=$TEST_URI&output=json" | python3 -m json.tool > /tmp/php-result.json 2>&1
if [ $? -eq 0 ]; then
    echo "✓ PHP version successful"
    echo ""
    echo "Summary:"
    cat /tmp/php-result.json | python3 -c "import json, sys; d=json.load(sys.stdin); print(f\"  Loaded: {d.get('loaded')}\"); print(f\"  Triples: {d.get('triples_count')}\"); print(f\"  Namespaces: {len(d.get('namespaces', {}))}\"); print(f\"  Datatype errors: {len(d.get('datatype_errors', {}))}\
")"
else
    echo "✗ PHP version failed"
    cat /tmp/php-result.json
fi

echo ""
echo "-----------------------------------"
echo "3. Comparing Results"
echo "-----------------------------------"
echo ""

# Compare key metrics
python3 << 'EOF'
import json

with open('/tmp/python-result.json') as f:
    py_result = json.load(f)
with open('/tmp/php-result.json') as f:
    php_result = json.load(f)

print("Comparison:")
print(f"  Loaded status: Python={py_result.get('loaded')}, PHP={php_result.get('loaded')}")
print(f"  Triple count: Python={py_result.get('triples_count')}, PHP={php_result.get('triples_count')}")
print(f"  Namespace count: Python={len(py_result.get('namespaces', {}))}, PHP={len(php_result.get('namespaces', {}))}")

# Check for regressions
issues = []
if py_result.get('loaded') != php_result.get('loaded'):
    issues.append("⚠️  Loading status differs")
if py_result.get('triples_count') != php_result.get('triples_count'):
    issues.append("⚠️  Triple count differs")
if len(py_result.get('namespaces', {})) != len(php_result.get('namespaces', {})):
    issues.append("⚠️  Namespace count differs")

print("")
if issues:
    print("❌ Regressions detected:")
    for issue in issues:
        print(f"   {issue}")
else:
    print("✅ No regressions detected - results match!")

print("")
print("Detailed JSON results saved to:")
print("  Python: /tmp/python-result.json")
print("  PHP:    /tmp/php-result.json")
EOF

echo ""
echo "==================================="
echo "Testing Complete"
echo "==================================="
