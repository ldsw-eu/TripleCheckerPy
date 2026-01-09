"""
TripleChecker - RDF data validation tool
Port from PHP to Python by ezandbe, 2026
Original: (c) 2012-14 Christopher Gutteridge, University of Southampton
Contributors: Lars G. Svensson (XSD datatype validation rules)
"""

import re
import json
import hashlib
from pathlib import Path
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass, field
from datetime import datetime, timedelta
import Levenshtein
from rdflib import Graph, URIRef, Namespace, RDF, RDFS, OWL
from rdflib.term import Literal


@dataclass
class CheckResult:
    """Result of checking an RDF URI"""
    uri: str
    loaded: bool = False
    load_errors: List[str] = field(default_factory=list)
    triples_count: int = 0
    datatype_errors: Dict[str, Dict[str, Dict[str, int]]] = field(default_factory=dict)
    namespaces: Dict[str, Any] = field(default_factory=dict)


class TripleChecker:
    """RDF Triple validation checker"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.cache_dir = Path(config.get("cache", "./cache"))
        self.namespaces_file = Path(config.get("namespaces", "./etc/namespaces.tsv"))
        self.cache_age = config.get("cacheAge", 14 * 24 * 60 * 60)  # 14 days in seconds
        self.cache_unknown_namespaces = config.get("cacheUnknownNamespaces", False)
        self.reload_cache = config.get("reloadCache", False)
        
        # Ensure cache directory exists
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        
        # Load namespace dictionary
        self.namespace_dictionary = self._load_namespace_dictionary()
        
    def _load_namespace_dictionary(self) -> List[Tuple[str, str]]:
        """Load namespace dictionary from TSV file"""
        dictionary = []
        if not self.namespaces_file.exists():
            return dictionary
            
        with open(self.namespaces_file, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith('#'):
                    continue
                parts = line.split('\t')
                if len(parts) >= 2:
                    dictionary.append((parts[0], parts[1]))
        return dictionary
    
    @staticmethod
    def datatype_config() -> Dict[str, Dict[str, Any]]:
        """
        XSD datatype validation configuration
        Rules contributed by Lars G. Svensson
        """
        xsd = "http://www.w3.org/2001/XMLSchema#"
        return {
            f"{xsd}unsignedLong": {
                "exp": r"\d{1,10}",
                "min": 0,
                "max": 18446744073709551615
            },
            f"{xsd}unsignedInt": {
                "exp": r"\d+",
                "min": 0,
                "max": 4294967295
            },
            f"{xsd}unsignedShort": {
                "exp": r"\d{1,4}|[0-5]\d{4}|6[0-4]\d{3}|65[0-4]\d\d|655[0-2]\d|6553[0-5]",
                "min": 0,
                "max": 65535
            },
            f"{xsd}unsignedByte": {
                "exp": r"[01]\d\d|2[0-4]\d|25[0-5]",
                "min": 0,
                "max": 255
            },
            f"{xsd}long": {
                "exp": r"(\+|-)?\d+",
                "min": -9223372036854775808,
                "max": 9223372036854775807
            },
            f"{xsd}int": {
                "exp": r"(\+|-)?\d+",
                "min": -2147483648,
                "max": 2147483647
            },
            f"{xsd}byte": {
                "exp": r"(\+|-)?\d+",
                "min": -9223372036854775808,
                "max": 9223372036854775807
            },
            f"{xsd}short": {
                "exp": r"(\+|-)?\d+",
                "min": -32768,
                "max": 32767
            },
            f"{xsd}nonPositiveInteger": {
                "exp": r"-?\d+",
                "max": 0
            },
            f"{xsd}nonNegativeInteger": {
                "exp": r"\d+",
                "min": 0
            },
            f"{xsd}negativeInteger": {
                "exp": r"-\d+",
                "max": -1
            },
            f"{xsd}positiveInteger": {
                "exp": r"\d+",
                "min": 1
            },
            f"{xsd}integer": {
                "exp": r"(\+|-)?\d+"
            },
            f"{xsd}decimal": {
                "exp": r"(\+|-)?\d+(\.\d+)?"
            },
            f"{xsd}double": {
                "exp": r"-?INF|NaN|(\+|-)?\d+(\.\d+)?([Ee](\+|-)?\d+)?"
            },
            f"{xsd}float": {
                "exp": r"-?INF|NaN|(\+|-)?\d+(\.\d+)?([Ee](\+|-)?\d+)?"
            },
            f"{xsd}gYearMonth": {
                "exp": r"-?\d{4,}-(0[1-9]|1[0-2])((\+|-)(0[0-9]|1[0-4]):([0-5][0-9])|Z)?"
            },
            f"{xsd}time": {
                "exp": r"\d\d:\d\d:\d\d(\.\d+)?((\+|-)(0[0-9]|1[0-4]):([0-5][0-9])|Z)?"
            },
            f"{xsd}date": {
                "exp": r"-?\d{4,}-(0[1-9]|1[0-2])-(0[1-9]|(1|2)[0-9]|3[01])((\+|-)(0[0-9]|1[0-4]):([0-5][0-9])|Z)?"
            },
            f"{xsd}boolean": {
                "exp": r"(true|false|0|1)"
            },
            f"{xsd}gYear": {
                "exp": r"-?\d{4,}((\+|-)(0[0-9]|1[0-4]):([0-5][0-9])|Z)?"
            },
            f"{xsd}duration": {
                "exp": r"-?P([0-9]+Y)?([0-9]+M)?([0-9]+D)?(T([0-9]+H)?([0-9]+M)?([0-9]+(.[0-9]+)?+S)?)?"
            },
            f"{xsd}gDay": {
                "exp": r"---(0[1-9]|(1|2)[0-9]|3[01])((\+|-)(0[0-9]|1[0-4]):([0-5][0-9])|Z)?"
            },
            f"{xsd}hexBinary": {
                "exp": r"([\dABCDEF]{2})+"
            },
            f"{xsd}gMonthDay": {
                "exp": r"--(0[1-9]|1[0-2])-(0[1-9]|(1|2)[0-9]|3[01])((\+|-)(0[0-9]|1[0-4]):([0-5][0-9])|Z)?"
            },
            f"{xsd}dateTime": {
                "exp": r"-?\d{4,}-(0[1-9]|1[0-2])-(0[1-9]|(1|2)[0-9]|3[01])T\d\d:\d\d:\d\d(\.\d+)?((\+|-)(0[0-9]|1[0-4]):([0-5][0-9])|Z)?"
            },
            f"{xsd}base64Binary": {
                "exp": r"([a-z]|[A-Z]|[0-9]|\+|/|=|\s)*"
            }
        }
    
    @staticmethod
    def split_uri(uri: str) -> Tuple[str, str]:
        """Split a URI into namespace and term"""
        match = re.match(r'^(.*[#/])([^#/]*)$', uri)
        if match:
            return match.group(1), match.group(2)
        return uri, ""
    
    def check_uri(self, uri: str) -> Dict[str, Any]:
        """Main method to check an RDF URI for errors and typos"""
        result = CheckResult(uri=uri)
        
        # Load RDF data
        graph = Graph()
        try:
            graph.parse(uri, format=None)  # Auto-detect format
            result.loaded = True
            result.triples_count = len(graph)
        except Exception as e:
            result.loaded = False
            result.load_errors.append(str(e))
            return self._result_to_dict(result)
        
        # Validate datatypes
        datatypes = self.datatype_config()
        for s, p, o in graph:
            if isinstance(o, Literal) and o.datatype:
                datatype_uri = str(o.datatype)
                if datatype_uri in datatypes:
                    dt = datatypes[datatype_uri]
                    value_str = str(o)
                    
                    # Check regex pattern
                    if "exp" in dt:
                        pattern = f"^{dt['exp']}$"
                        if not re.match(pattern, value_str):
                            if datatype_uri not in result.datatype_errors:
                                result.datatype_errors[datatype_uri] = {}
                            if value_str not in result.datatype_errors[datatype_uri]:
                                result.datatype_errors[datatype_uri][value_str] = {}
                            msg = "Literal value does not match datatype."
                            result.datatype_errors[datatype_uri][value_str][msg] = \
                                result.datatype_errors[datatype_uri][value_str].get(msg, 0) + 1
                    
                    # Check min/max for numeric types
                    try:
                        numeric_value = float(value_str)
                        if "max" in dt and numeric_value > dt["max"]:
                            if datatype_uri not in result.datatype_errors:
                                result.datatype_errors[datatype_uri] = {}
                            if value_str not in result.datatype_errors[datatype_uri]:
                                result.datatype_errors[datatype_uri][value_str] = {}
                            msg = f"Literal value should not be greater than {dt['max']}."
                            result.datatype_errors[datatype_uri][value_str][msg] = \
                                result.datatype_errors[datatype_uri][value_str].get(msg, 0) + 1
                        
                        if "min" in dt and numeric_value < dt["min"]:
                            if datatype_uri not in result.datatype_errors:
                                result.datatype_errors[datatype_uri] = {}
                            if value_str not in result.datatype_errors[datatype_uri]:
                                result.datatype_errors[datatype_uri][value_str] = {}
                            msg = f"Literal value should not be less than {dt['min']}."
                            result.datatype_errors[datatype_uri][value_str][msg] = \
                                result.datatype_errors[datatype_uri][value_str].get(msg, 0) + 1
                    except (ValueError, TypeError):
                        pass  # Not a numeric value
        
        # Extract namespaces, classes, and properties
        for s, p, o in graph:
            # Check for rdf:type statements (classes)
            if p == RDF.type and isinstance(o, URIRef):
                ns, term = self.split_uri(str(o))
                if ns not in result.namespaces:
                    result.namespaces[ns] = {"terms": {}}
                if term not in result.namespaces[ns]["terms"]:
                    result.namespaces[ns]["terms"][term] = {"count": 0, "type": "class"}
                result.namespaces[ns]["terms"][term]["count"] += 1
                result.namespaces[ns]["terms"][term]["type"] = "class"
            
            # Check predicates (properties)
            if isinstance(p, URIRef):
                ns, term = self.split_uri(str(p))
                if ns not in result.namespaces:
                    result.namespaces[ns] = {"terms": {}}
                if term not in result.namespaces[ns]["terms"]:
                    result.namespaces[ns]["terms"][term] = {"count": 0, "type": "property"}
                result.namespaces[ns]["terms"][term]["count"] += 1
                result.namespaces[ns]["terms"][term]["type"] = "property"
        
        # Sort namespaces
        result.namespaces = dict(sorted(result.namespaces.items()))
        
        # Compare namespaces to dictionary and check terms
        for ns in result.namespaces.keys():
            self._check_namespace(ns, result)
        
        return self._result_to_dict(result)
    
    def _check_namespace(self, ns: str, result: CheckResult):
        """Check a namespace against the dictionary and validate its terms"""
        ns_info = result.namespaces[ns]
        
        # Find nearest match in dictionary
        ns_info["nearest"] = {
            "prefix": None,
            "namespace": None,
            "distance": 9999999
        }
        ns_info["found"] = False
        
        nearest_distance = 9999999
        for prefix, namespace in self.namespace_dictionary:
            distance = Levenshtein.distance(ns, namespace)
            if distance < ns_info["nearest"]["distance"]:
                ns_info["nearest"]["distance"] = distance
                ns_info["nearest"]["prefix"] = prefix
                ns_info["nearest"]["namespace"] = namespace
                nearest_distance = distance
            
            if distance == 0:
                ns_info["found"] = True
                ns_info["prefix"] = prefix
                del ns_info["nearest"]
                nearest_distance = 0
                break
        
        # Determine if we should use cache for this namespace
        ns_uses_cache = "cache" in self.config
        if nearest_distance > 0 and not self.cache_unknown_namespaces:
            ns_uses_cache = False
        
        # Try to load namespace definition
        ns_docinfo = None
        if not ns_uses_cache:
            ns_docinfo = self._download_namespace(ns, result)
        else:
            cache_file = self.cache_dir / f"{hashlib.md5(ns.encode()).hexdigest()}.json"
            load_cache = False
            
            if cache_file.exists():
                load_cache = True
                age = datetime.now().timestamp() - cache_file.stat().st_mtime
                if age > self.cache_age or self.reload_cache:
                    load_cache = False
            
            if load_cache:
                try:
                    with open(cache_file, 'r') as f:
                        ns_docinfo = json.load(f)
                    ns_info["loaded"] = True
                except Exception:
                    ns_docinfo = self._download_namespace(ns, result)
            else:
                ns_docinfo = self._download_namespace(ns, result)
                
                # Write to cache if loaded successfully
                if ns_info.get("loaded", False) and ns_docinfo:
                    try:
                        with open(cache_file, 'w') as f:
                            json.dump(ns_docinfo, f)
                    except Exception:
                        pass  # Cache write failure is not critical
        
        # Check if namespace loaded but has no terms
        if not ns_docinfo or "terms" not in ns_docinfo or not ns_docinfo["terms"]:
            ns_info["loaded"] = False
            ns_info["load_errors"] = ["No vocab terms found in namespace"]
            return
        
        # Check each term against the namespace definition
        for term, info in ns_info["terms"].items():
            info["nearest"] = {
                "term": None,
                "distance": 9999999
            }
            info["found"] = False
            
            for term_from_ns, term_type in ns_docinfo["terms"].items():
                full_term = ns + term
                distance = Levenshtein.distance(full_term, term_from_ns)
                
                if distance < info["nearest"]["distance"]:
                    near_ns, near_term = self.split_uri(term_from_ns)
                    info["nearest"]["term"] = near_term
                    info["nearest"]["namespace"] = near_ns
                    info["nearest"]["type"] = term_type
                    info["nearest"]["distance"] = distance
                
                if distance == 0:
                    del info["nearest"]
                    info["found"] = True
                    break
    
    def _download_namespace(self, ns: str, result: CheckResult) -> Optional[Dict[str, Any]]:
        """Download and parse a namespace definition"""
        ns_info = result.namespaces[ns]
        graph = Graph()
        
        try:
            graph.parse(ns, format=None)
            ns_info["loaded"] = True
        except Exception as e:
            ns_info["loaded"] = False
            ns_info["load_errors"] = [str(e)]
            return None
        
        if len(graph) == 0:
            ns_info["loaded"] = False
            ns_info["load_errors"] = ["Found no triples"]
            return None
        
        # Clear load errors on success
        if "load_errors" in ns_info:
            del ns_info["load_errors"]
        
        # Map RDF types to term types
        term_types = {
            str(RDF.Property): "property",
            str(RDFS.Class): "class",
            str(OWL.ObjectProperty): "property",
            str(OWL.DatatypeProperty): "property",
            str(OWL.AnnotationProperty): "property",
            str(OWL.OntologyProperty): "property",
            str(OWL.Class): "class",
            "http://www.daml.org/2001/03/daml+oil#Class": "class",
            "http://www.daml.org/2001/03/daml+oil#DatatypeProperty": "property",
            "http://www.daml.org/2001/03/daml+oil#ObjectProperty": "property",
            "http://www.daml.org/2001/03/daml+oil#Property": "property",
        }
        
        ns_terms = {"terms": {}, "ranges": {}}
        
        for s, p, o in graph:
            # Collect range information
            if p == RDFS.range:
                ns_terms["ranges"][str(s)] = str(o)
            
            # Collect term types
            if p == RDF.type and str(o) in term_types:
                ns_terms["terms"][str(s)] = term_types[str(o)]
        
        return ns_terms
    
    def _result_to_dict(self, result: CheckResult) -> Dict[str, Any]:
        """Convert CheckResult to dictionary"""
        data = {
            "uri": result.uri,
            "loaded": result.loaded
        }
        
        if not result.loaded:
            data["load_errors"] = result.load_errors
            return data
        
        data["triples_count"] = result.triples_count
        
        if result.datatype_errors:
            data["datatype_errors"] = result.datatype_errors
        
        data["namespaces"] = result.namespaces
        
        return data
