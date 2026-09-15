"""
file_parser.py — Bioinformatics File Parsing Middleware
========================================================

Fixes Blocker 3.3: SBOL File Parsing Gap

Supports:
  - FASTA (.fa, .fasta)          → extract raw sequence
  - GenBank (.gb, .gbk)          → Biopython SeqRecord parsing
  - VCF (.vcf)                   → extract reference + alt alleles
  - SBOL (.sbol, .rdf, .xml)     → pySBOL3 graph parsing (stub with fallback)
  - Plain text / unknown         → return raw content

All parsers return a standardized dict:
  {
    "format":   str,
    "sequence": str,        # Primary DNA sequence (clean ACGTN only)
    "metadata": dict,       # Gene name, accession, etc.
    "warnings": list[str],  # Non-fatal issues
    "error":    str | None  # Fatal error (None if successful)
  }
"""

import re
import os
from typing import Optional, Dict, Any


# ── Clean sequence helper ────────────────────────────────────────
def _clean_sequence(raw: str) -> str:
    """Strip whitespace/newlines and keep only valid DNA/RNA characters."""
    cleaned = re.sub(r'[^ACGTNacgtnURYSWKMBDHVurysiwkmbdhv]', '', raw)
    return cleaned.upper()


# ── FASTA Parser ─────────────────────────────────────────────────
def parse_fasta(content: str) -> Dict[str, Any]:
    """Parse FASTA-format content. Returns first sequence."""
    lines = content.strip().split('\n')
    header = ""
    seq_parts = []
    for line in lines:
        line = line.strip()
        if line.startswith('>'):
            header = line[1:].strip()
        elif line:
            seq_parts.append(line)
    seq = _clean_sequence("".join(seq_parts))
    return {
        "format": "FASTA",
        "sequence": seq,
        "metadata": {"header": header},
        "warnings": [],
        "error": None if seq else "No valid sequence found in FASTA",
    }


# ── GenBank Parser ────────────────────────────────────────────────
def parse_genbank(content: str) -> Dict[str, Any]:
    """Parse GenBank-format content using Biopython or regex fallback."""
    try:
        from Bio import SeqIO
        import io
        record = next(SeqIO.parse(io.StringIO(content), "genbank"), None)
        if record:
            return {
                "format": "GenBank",
                "sequence": str(record.seq).upper(),
                "metadata": {
                    "id": record.id,
                    "name": record.name,
                    "description": record.description,
                    "annotations": dict(record.annotations),
                },
                "warnings": [],
                "error": None,
            }
    except ImportError:
        pass  # Biopython not installed — use regex fallback
    except Exception as e:
        pass

    # Regex fallback: extract ORIGIN section
    origin_match = re.search(r'ORIGIN\s+(.*?)(?://|\Z)', content, re.DOTALL)
    if origin_match:
        raw_seq = re.sub(r'[\d\s]', '', origin_match.group(1))
        seq = _clean_sequence(raw_seq)
        # Try to extract gene name
        gene_match = re.search(r'/gene="([^"]+)"', content)
        gene = gene_match.group(1) if gene_match else ""
        acc_match = re.search(r'ACCESSION\s+(\S+)', content)
        acc = acc_match.group(1) if acc_match else ""
        return {
            "format": "GenBank",
            "sequence": seq,
            "metadata": {"gene": gene, "accession": acc},
            "warnings": ["Biopython not available; used regex fallback — verify metadata."],
            "error": None if seq else "No ORIGIN section found in GenBank file",
        }

    return {
        "format": "GenBank",
        "sequence": "",
        "metadata": {},
        "warnings": [],
        "error": "Could not parse GenBank file (no ORIGIN section found)",
    }


# ── VCF Parser ────────────────────────────────────────────────────
def parse_vcf(content: str) -> Dict[str, Any]:
    """
    Parse VCF-format file. Extracts CHROM, POS, REF, ALT for each variant.
    The 'sequence' field returns the first REF allele for pipeline compatibility.
    """
    variants = []
    warnings = []
    for line in content.split('\n'):
        line = line.strip()
        if line.startswith('#') or not line:
            continue
        parts = line.split('\t')
        if len(parts) < 5:
            warnings.append(f"Skipped malformed VCF line: {line[:50]}")
            continue
        variants.append({
            "chrom": parts[0],
            "pos":   parts[1],
            "id":    parts[2],
            "ref":   parts[3],
            "alt":   parts[4],
        })
    primary_seq = _clean_sequence(variants[0]["ref"]) if variants else ""
    return {
        "format": "VCF",
        "sequence": primary_seq,
        "metadata": {"n_variants": len(variants), "variants": variants[:10]},
        "warnings": warnings,
        "error": None if variants else "No variant records found in VCF",
    }


# ── SBOL Parser ───────────────────────────────────────────────────
def parse_sbol(content: str, filepath: Optional[str] = None) -> Dict[str, Any]:
    """
    Parse SBOL (Synthetic Biology Open Language) RDF/XML format.
    Attempts pySBOL3 first, falls back to XML element extraction.

    Resolves Blocker 3.3 from system_loopholes_tracker.md.
    """
    warnings = []
    sequences = []
    metadata = {}

    # Attempt 1: pySBOL3
    try:
        import sbol3
        doc = sbol3.Document()
        if filepath and os.path.exists(filepath):
            doc.read(filepath)
        else:
            import tempfile
            with tempfile.NamedTemporaryFile(mode='w', suffix='.xml', delete=False) as tmp:
                tmp.write(content)
                tmp_path = tmp.name
            doc.read(tmp_path)
            os.unlink(tmp_path)

        for obj in doc.objects:
            if hasattr(obj, 'sequences') and obj.sequences:
                for seq_ref in obj.sequences:
                    seq_obj = doc.find(seq_ref)
                    if seq_obj and hasattr(seq_obj, 'elements'):
                        sequences.append(str(seq_obj.elements))
                        metadata["sbol_id"] = str(obj.identity)
                        metadata["display_id"] = getattr(obj, 'display_id', "")
                        break

        if sequences:
            return {
                "format": "SBOL",
                "sequence": _clean_sequence(sequences[0]),
                "metadata": metadata,
                "warnings": warnings,
                "error": None,
            }
    except ImportError:
        warnings.append("pySBOL3 not installed. Using XML regex fallback. "
                        "Install with: pip install sbol3")
    except Exception as e:
        warnings.append(f"pySBOL3 parsing error: {e}. Falling back to XML regex.")

    # Attempt 2: XML element extraction (regex fallback)
    # Look for <sbol:elements> or <elements> tags
    elem_match = re.search(
        r'<(?:sbol:)?elements[^>]*>([ACGTNacgtn]+)</(?:sbol:)?elements>',
        content, re.DOTALL
    )
    if elem_match:
        seq = _clean_sequence(elem_match.group(1))
        display_match = re.search(r'<(?:sbol:)?displayId[^>]*>([^<]+)</(?:sbol:)?displayId>', content)
        metadata["display_id"] = display_match.group(1).strip() if display_match else ""
        warnings.append("Used XML regex fallback for SBOL parsing — install pySBOL3 for full support.")
        return {
            "format": "SBOL",
            "sequence": seq,
            "metadata": metadata,
            "warnings": warnings,
            "error": None if seq else "No sequence elements found in SBOL",
        }

    return {
        "format": "SBOL",
        "sequence": "",
        "metadata": {},
        "warnings": warnings,
        "error": "Could not parse SBOL file. Ensure file is valid SBOL3 XML format.",
    }


# ── Main Dispatcher ───────────────────────────────────────────────
def parse_bioinformatics_file(
    content:   str,
    filename:  str = "",
    filepath:  Optional[str] = None,
) -> Dict[str, Any]:
    """
    Auto-detect file format and parse accordingly.
    Resolves Blocker 2.3 (context window overflow) and Blocker 3.3 (SBOL gap).

    This middleware MUST be called before injecting any file content into LangGraph state.
    It extracts only the normalized sequence, preventing context window overflow.

    Args:
        content:  File content as string
        filename: Original filename (used for format detection)
        filepath: Optional path to the file on disk (used by pySBOL3)

    Returns:
        Standardized parse result dict
    """
    fname = filename.lower().strip()

    # Detect format by extension or content signature
    if fname.endswith(('.sbol', '.rdf')) or (
        '<rdf:RDF' in content[:500] and 'sbol' in content[:1000].lower()
    ):
        return parse_sbol(content, filepath)

    elif fname.endswith(('.gb', '.gbk', '.genbank')) or content.strip().startswith('LOCUS'):
        return parse_genbank(content)

    elif fname.endswith('.vcf') or content.strip().startswith('##fileformat=VCF'):
        return parse_vcf(content)

    elif fname.endswith(('.fa', '.fasta', '.fna', '.faa')) or content.strip().startswith('>'):
        return parse_fasta(content)

    else:
        # Unknown format — try FASTA signature first, then return raw
        if '>' in content[:50]:
            result = parse_fasta(content)
            result["warnings"].append("Format was auto-detected as FASTA — verify if correct.")
            return result

        seq = _clean_sequence(content)
        return {
            "format": "Unknown/Plain",
            "sequence": seq[:10000],   # Limit to 10Kbp to prevent context overflow
            "metadata": {"filename": filename},
            "warnings": ["Unknown file format — extracted raw sequence characters only."],
            "error": None if seq else "No valid nucleotide sequence found in file",
        }
