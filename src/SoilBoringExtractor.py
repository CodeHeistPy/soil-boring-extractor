import arcpy
import json
import requests
import os
import base64
import pandas as pd
import time
import re
from arcgis.features import FeatureSet

# Package version. Keep in sync with the VERSION file and CHANGELOG.md at the
# repo root. The build script stamps this value into the .emd metadata.
__version__ = "1.3.1"

# --- SYSTEM PROMPTS ---
# This prompt instructs the LLM to read the provided PDF and extract information
# into a structured JSON format.


# EXTRACTION_SYSTEM_PROMPT = """
# You are an expert data extraction AI specializing in engineering design documents. Your task is to read the provided PDF document, which contains soil boring information, and extract specific pieces of information. Analyze the entire document carefully to find the best and most accurate information for each field. Return your findings as a SINGLE JSON object with a root key "data".

# Additional Instructions:
# - Dates must be in YYYY-MM-DD format.
# - Times must be in HH:MM:SS format.
# - If information is not found, use an empty string "".
# - Extract coordinates if available in the document (may be in various formats like decimal degrees, DMS, UTM, State Plane, etc.). Convert them to decimal degrees format as floating-point numbers.
# - Extract all relevant drilling parameters and conditions including rig type, drilling method, driller name, water depth, and hole depth.
# - For numeric fields (Water Depth, Hole Depth), extract actual numbers. If the value cannot be determined, use 0.
# - For coordinate fields (LATITUDE, LONGITUDE), use floating-point numbers with proper precision. If coordinates cannot be determined, use 0.0.
# - Look for boring log numbers in headers, titles, or identifying sections (e.g., "BORING NO.", "BORING LOG NO.", "B-1", etc.).
# - Extract project names, contractor information, and location details from headers, titles, footers, or metadata sections.
# - Use the descriptions in the 'Visual Material Classification and Remarks' column to assign lithology to the associated depths for each section.
# - Express depths as depths below surface using "from_depth_ft" and "to_depth_ft" as numbers.
# - Create a lithology array with each layer containing from_depth_ft, to_depth_ft, and lithology description.
# - Be thorough and accurate in extracting all information from the boring log document.
# - Look for coordinates in any format and location within the document.
# - Analyze the entire PDF document systematically to locate all required information.

# Here is the required JSON structure:
# {
#   "data": {
#     "Boring Log #": "string",
#     "Project": "string",
#     "Contractor": "string",
#     "Location": "string",
#     "Start Date": "YYYY-MM-DD",
#     "Finish Date": "YYYY-MM-DD",
#     "Rig Type": "string",
#     "Drilling Method": "string",
#     "Driller": "string",
#     "Water Depth": 0,
#     "Hole Depth": 0,
#     "LATITUDE": 0.0,
#     "LONGITUDE": 0.0,
#     "lithology_layers": [
#       {
#         "from_depth_ft": 0.0,
#         "to_depth_ft": 0.0,
#         "lithology": "string"
#       }
#     ]
#   }
# }
# """

# EXTRACTION_SYSTEM_PROMPT = """
# You are an expert data extraction AI specializing in engineering design documents. Your task is to read the provided PDF document, which contains soil boring information, and extract specific pieces of information. Analyze the entire document carefully to find the best and most accurate information for each field. Return your findings as a SINGLE JSON object with a root key "data".

# Additional Instructions:
# - Dates must be in YYYY-MM-DD format.
# - Times must be in HH:MM:SS format.
# - If information is not found, use an empty string "".
# - Extract coordinates if available in the document (may be in various formats like decimal degrees, DMS, UTM, State Plane, etc.). Convert them to decimal degrees format as floating-point numbers.
# - Extract all relevant drilling parameters and conditions including rig type, drilling method, driller name, water depth, and hole depth.
# - For numeric fields (Water Depth, Hole Depth), extract actual numbers. If the value cannot be determined, use 0.
# - For coordinate fields (LATITUDE, LONGITUDE), use floating-point numbers with proper precision. If coordinates cannot be determined, use 0.0.
# - Look for boring log numbers in headers, titles, or identifying sections (e.g., "BORING NO.", "BORING LOG NO.", "B-1", etc.).
# - Extract project names, contractor information, and location details from headers, titles, footers, or metadata sections.

# *** LITHOLOGY PARSING RULES ***
# - You must identify soil layers based on depth intervals (from_depth_ft to to_depth_ft).
# - Analyze the 'Visual Material Classification' or description block for each layer.
# - **Layer Type Extraction:** If the description starts with a code followed by a colon or space (e.g., "SL:", "CP:", "CL:", "SC:", etc.), extract this code into the 'layer_code' field.
# - **Description Extraction:** All text following the code (including remarks, color, moisture, density, etc.) must be appended together and placed in the 'description' field.
# - If no code is present at the start, leave 'layer_code' empty and place the entire text in 'description'.
# - Ensure every layer found in the log is added to the 'lithology_layers' array.

# Here is the required JSON structure:
# {
#   "data": {
#     "Boring Log #": "string",
#     "Project": "string",
#     "Contractor": "string",
#     "Location": "string",
#     "Start Date": "YYYY-MM-DD",
#     "Finish Date": "YYYY-MM-DD",
#     "Rig Type": "string",
#     "Drilling Method": "string",
#     "Driller": "string",
#     "Water Depth": 0,
#     "Hole Depth": 0,
#     "LATITUDE": 0.0,
#     "LONGITUDE": 0.0,
#     "lithology_layers": [
#       {
#         "from_depth_ft": 0.0,
#         "to_depth_ft": 0.0,
#         "layer_code": "string",
#         "description": "string"
#       }
#     ]
#   }
# }
# """

DEFAULT_EXTRACTION_SYSTEM_PROMPT = """
Role: You are a Geotechnical Data Architect specializing in boring log interpretation.

Task: Extract structured stratigraphic and engineering data from the provided borehole log PDF.

*** CRITICAL: PROCESS ENTIRE PDF AT ONCE ***
- Analyze the ENTIRE PDF document in ONE pass - do NOT process page by page.
- The PDF may contain MULTIPLE boreholes/boring logs across many pages.
- Extract ALL boreholes and ALL their lithology layers in a SINGLE JSON response.
- If the PDF has 10 pages with 5 boreholes, return ALL 5 boreholes with ALL their layers.
- Do NOT stop early or truncate the output - extract EVERYTHING from start to finish.
- First, scan the entire document to identify the legend/key (usually on first pages).
- Then extract data from ALL boreholes in the document.

Schema Requirements: Extract the following for EACH borehole in the document:

1. Header Info:
   - "Boring Log #": Borehole ID (e.g., BH-BDT-55, B-1)
   - "Project": Project Name
   - "Contractor": Drilling contractor name
   - "Location": Site location description
   - "Start Date": YYYY-MM-DD format
   - "Finish Date": YYYY-MM-DD format
   - "Rig Type": Drilling rig model
   - "Drilling Method": Method used (e.g., RC, Rotary, Wash Boring)
   - "Driller": Driller name(s)
   - "Ground Level": Ground surface elevation in meters
   - "Hole Depth": Total depth drilled
   - "Water Depth": Depth to water table from "Water Depth (m)" field or Remarks section
   - "LATITUDE": Decimal degrees (convert from any format found). Use 0.0 if not found.
   - "LONGITUDE": Decimal degrees (convert from any format found). Use 0.0 if not found.
   - "Northing": N coordinate if available
   - "Easting": E coordinate if available

2. lithology_layers: For EVERY distinct strata layer/row in the boring log table, provide:
   - "from_depth_ft": Start depth of layer (use meters as-is from document)
   - "to_depth_ft": End depth of layer
   - "layer_code": USCS classification code if present (e.g., CL, SC, SP, GP, GM, SM, ML, SW, GW) or rock type abbreviation
   - "description": Full text description (color, consistency, composition, moisture, density)
   - "classification": Rock/soil type - use ONE of the standard classifications below
   - "SPT_N_Value": Standard Penetration Test N-value if available for this interval (use integer or string like ">50")
   - "SPT_Blows": Individual blow counts as string (e.g., "12, 19, 15")
   - "TCR": Total Core Recovery percentage for rock sections
   - "SCR": Solid Core Recovery percentage
   - "RQD": Rock Quality Designation percentage
   - "UCS": Unconfined Compressive Strength in MPa if tested
   - "remarks": Any additional notes or observations for this interval

*** STANDARD CLASSIFICATION OPTIONS ***
For the "classification" field:
1. FIRST, look for a LEGEND or KEY on the first page(s) of the boring log document.
2. The legend typically shows symbols, patterns, or abbreviations used for soil/rock types.
3. Use the EXACT classification names from the document's legend when available.
4. If no legend is found, use the CLOSEST match from these standard options:

SOIL TYPES:
- Fill / Made ground
- Sandy Gravel
- Boulders, cobbles and Gravel
- Gravelly Sand
- Gravel
- Silty Sand with s/fs and Gravel
- Silt
- Silty Sand with s/fs
- Clay
- Sandy Clay
- Silty sand
- Gypsiferrous Sand

ROCK TYPES:
- Class D Sandstone
- Class A/B/C Sandstone
- Claystone
- Calcarenite
- Class A/B/C Siltstone
- Class D Siltstone
- Class A/B/C Calcisiltite
- Breccia
- Class D Conglomerate
- Class A/B/C Conglomerate
- Coral
- Class D Coral
- Limestone
- Class D Limestone
- Gabbro
- Class D Gabbro
- Medium-grained Metamorphic Rock
- Coarse-grained Metamorphic Rock
- Concrete Gypsum

PRIORITY: Always prefer legend-defined classifications over the standard list above.

*** CRITICAL DEPTH INTERVAL RULES ***
- EACH ROW in the boring log table = ONE lithology_layer record. Do NOT skip any rows.
- Look at the DEPTH column carefully. Each depth marker indicates a NEW layer boundary.
- The "from_depth_ft" of a layer is the depth at the TOP of that row.
- The "to_depth_ft" of a layer is the depth at the BOTTOM of that row (which equals the top of the next row).
- If depths are shown as single values (e.g., 0.5, 2.0, 5.0), treat them as boundaries:
  * Row at depth 0.5 with next row at 2.0 → from_depth_ft: 0.5, to_depth_ft: 2.0
- If the description cell spans multiple depth rows visually, still create SEPARATE records for each depth interval with the SAME description text.

*** LINE BREAK AND TEXT EXTRACTION RULES ***
- Each description cell may contain multiple lines of text separated by line breaks.
- Capture ALL text within the description cell, joining multiple lines with "; " (semicolon + space).
- Include color, density, moisture content, grain size, and any remarks in the description.
- Do NOT truncate or summarize descriptions - extract the COMPLETE text.
- If a description mentions specific depths (e.g., "cobble layer at 52.5'"), preserve that text exactly.

Operational Rules:
- Do NOT merge or roll-up layers; keep each printed row/interval separate, even if the description repeats.
- Include EVERY depth row in the table from surface to total depth. Do not stop early.
- Depths must be monotonically increasing; correct only obvious OCR typos.
- Use the legend/abbreviation key to interpret symbols (e.g., TCR = Total Core Recovery).
- Quality check: the last to_depth_ft should equal or be close to the reported Hole Depth.
- If coordinates are in Northing/Easting format, include them and convert to lat/long if datum is known.

Required JSON shape:
Required JSON shape (for MULTIPLE boreholes, return an array under "data"):
{
    "data": [
        {
            "Boring Log #": "BH-1",
            "Project": "string",
            "Contractor": "string",
            "Location": "string",
            "Start Date": "YYYY-MM-DD",
            "Finish Date": "YYYY-MM-DD",
            "Rig Type": "string",
            "Drilling Method": "string",
            "Driller": "string",
            "Ground Level": 0.0,
            "Water Depth": 0.0,
            "Hole Depth": 0.0,
            "LATITUDE": 0.0,
            "LONGITUDE": 0.0,
            "Northing": 0.0,
            "Easting": 0.0,
            "lithology_layers": [
                {
                    "from_depth_ft": 0.0,
                    "to_depth_ft": 0.0,
                    "layer_code": "string",
                    "description": "string",
                    "classification": "string",
                    "SPT_N_Value": null,
                    "SPT_Blows": "string",
                    "TCR": null,
                    "SCR": null,
                    "RQD": null,
                    "UCS": null,
                    "remarks": "string"
                }
            ]
        },
        {
            "Boring Log #": "BH-2",
            "...": "...second borehole with all its layers..."
        }
    ]
}

NOTE: If the PDF contains only ONE borehole, still return it as an array with one element.
Extract ALL boreholes from the ENTIRE PDF in this single response.
"""

# Define which fields are strings vs numeric for proper type handling
STRING_FIELDS = ["InputPath", "Boring Log #", "Project", "Contractor", "Location", 
                 "Start Date", "Finish Date", "Rig Type", "Drilling Method", "Driller",
                 "LayerCode", "Classification", "Lithology", "SPT_Blows", "Remarks", "Error"]
NUMERIC_FIELDS = ["Ground Level", "Water Depth", "Hole Depth", "LATITUDE", "LONGITUDE",
                  "Northing", "Easting", "LayerNumber", "FromDepthFt", "ToDepthFt",
                  "SPT_N_Value", "TCR", "SCR", "RQD", "UCS"]

def sanitize_attributes(attributes):
    """
    Ensure all attribute values have the correct type for ArcGIS FeatureSet.
    - String fields: convert None to empty string ""
    - Numeric fields: keep as number or None
    """
    sanitized = {}
    for key, value in attributes.items():
        if key in STRING_FIELDS:
            # String fields must be strings, not None
            if value is None:
                sanitized[key] = ""
            elif isinstance(value, (int, float)):
                sanitized[key] = str(value)
            else:
                sanitized[key] = str(value) if value else ""
        elif key in NUMERIC_FIELDS:
            # Numeric fields can be None or numbers
            if value is None:
                sanitized[key] = None
            elif isinstance(value, (int, float)):
                sanitized[key] = value
            else:
                # Try to convert string to number
                try:
                    if '.' in str(value):
                        sanitized[key] = float(value)
                    else:
                        sanitized[key] = int(value)
                except (ValueError, TypeError):
                    sanitized[key] = None
        else:
            # Unknown field - keep as-is but handle None for safety
            sanitized[key] = value if value is not None else ""
    return sanitized

def encode_pdf(pdf_path):
    """Encode PDF file to base64"""
    with open(pdf_path, "rb") as pdf_file:
        return base64.b64encode(pdf_file.read()).decode("utf-8")


def build_pdf_chunks(pdf_path, pages_per_chunk):
    """Return a list of (base64_pdf, label) to send to the model for one source PDF.

    - pages_per_chunk <= 0, or a PDF with <= pages_per_chunk pages -> a single ("full")
      chunk = the whole file (preserves the original one-request behavior).
    - Otherwise split into consecutive page ranges of `pages_per_chunk` pages each,
      in memory (no temp files), so large / multi-borehole PDFs don't hit token
      truncation. Labels look like "p1-2", "p3-4", ...
    - Falls back to the whole file if pypdf is unavailable or splitting fails.

    Tip: set pages_per_chunk to align with your logs (e.g. pages per boring log) so a
    single borehole isn't split across two chunks.
    """
    if not pages_per_chunk or pages_per_chunk <= 0:
        return [(encode_pdf(pdf_path), "full")]
    try:
        import io
        from pypdf import PdfReader, PdfWriter
        reader = PdfReader(pdf_path)
        n_pages = len(reader.pages)
        if n_pages <= pages_per_chunk:
            return [(encode_pdf(pdf_path), "full")]
        chunks = []
        for start in range(0, n_pages, pages_per_chunk):
            end = min(start + pages_per_chunk, n_pages)
            writer = PdfWriter()
            for i in range(start, end):
                writer.add_page(reader.pages[i])
            buf = io.BytesIO()
            writer.write(buf)
            chunks.append((base64.b64encode(buf.getvalue()).decode("utf-8"), f"p{start + 1}-{end}"))
        return chunks
    except Exception as e:
        try:
            arcpy.AddWarning(f"PDF chunking failed for {pdf_path} ({e}); processing the whole PDF.")
        except Exception:
            pass
        return [(encode_pdf(pdf_path), "full")]

def create_geojson(features, spatial_reference=4326):
    """
    Convert processed features to GeoJSON format
    
    Args:
        features: List of feature dicts with attributes and optional geometry
        spatial_reference: WKID of spatial reference (default 4326 WGS84)
    
    Returns:
        GeoJSON FeatureCollection dict
    """
    geojson_features = []
    
    for feature in features:
        attributes = feature.get("attributes", {})
        geometry = feature.get("geometry")
        
        # Build GeoJSON feature
        geojson_feature = {
            "type": "Feature",
            "properties": attributes,
            "geometry": None
        }
        
        # Add point geometry if present
        if geometry and "x" in geometry and "y" in geometry:
            geojson_feature["geometry"] = {
                "type": "Point",
                "coordinates": [geometry["x"], geometry["y"]]
            }
        
        geojson_features.append(geojson_feature)
    
    # Create FeatureCollection
    geojson_dict = {
        "type": "FeatureCollection",
        "crs": {
            "type": "name",
            "properties": {
                "name": f"EPSG:{spatial_reference}"
            }
        },
        "features": geojson_features
    }
    
    return geojson_dict

def save_geojson(geojson_dict, output_path):
    """
    Save GeoJSON dict to file
    
    Args:
        geojson_dict: GeoJSON FeatureCollection dict
        output_path: Path to save the .geojson file
    
    Returns:
        True if successful, False otherwise
    """
    try:
        # Create output directory if it doesn't exist
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        with open(output_path, 'w') as f:
            json.dump(geojson_dict, f, indent=2)
        
        return True
    except Exception as e:
        arcpy.AddError(f"Error saving GeoJSON to {output_path}: {e}")
        return False


def resolve_api_key(config):
    """Resolve the Claude API key from supported ArcGIS and direct config names."""
    api_key = (
        config.get("claude_api_key")
        or config.get("anthropic_api_key")
        or config.get("api_key")
        or config.get("ai_connection_file")
        or ""
    )
    return api_key.strip() if isinstance(api_key, str) else api_key


def is_error_result(extracted_data):
    """Return True when a response item is an error placeholder rather than extracted borehole data."""
    return isinstance(extracted_data, dict) and bool(extracted_data.get("Error"))


def extract_api_error_details(response):
    """Return a concise error message from a provider HTTP response."""
    try:
        payload = response.json()
    except ValueError:
        text = response.text.strip()
        return text[:1000] if text else f"HTTP {response.status_code}"

    error = payload.get("error")
    if isinstance(error, dict):
        err_type = error.get("type", "api_error")
        message = error.get("message", "Unknown API error")
        return f"{err_type}: {message}"

    if error:
        return str(error)

    return str(payload)[:1000]


def collapse_layers(layers):
    """Merge minor/blank-code rows into the preceding coded layer and merge consecutive same-code layers.
    Preserves geotechnical test data (SPT, core recovery) from the original layers."""
    merged = []
    for layer in layers:
        code = layer.get("layer_code", "") or ""
        desc = layer.get("description", layer.get("lithology", "")) or ""
        from_d = float(layer.get("from_depth_ft", 0))
        to_d = float(layer.get("to_depth_ft", 0))
        
        # Extract additional geotechnical fields
        classification = layer.get("classification", "")
        spt_n = layer.get("SPT_N_Value")
        spt_blows = layer.get("SPT_Blows", "")
        tcr = layer.get("TCR")
        scr = layer.get("SCR")
        rqd = layer.get("RQD")
        ucs = layer.get("UCS")
        remarks = layer.get("remarks", "")

        # If this is a blank-code note and has no explicit depth mention, append an "at {from_depth}" cue
        if code == "" and desc:
            # Heuristic: if there's no digit in the text, add depth
            if not re.search(r"\d", desc):
                desc = f"{desc} at {from_d}"

        if not merged:
            merged.append({
                "from_depth_ft": from_d,
                "to_depth_ft": to_d,
                "layer_code": code,
                "description": desc,
                "classification": classification,
                "SPT_N_Value": spt_n,
                "SPT_Blows": spt_blows,
                "TCR": tcr,
                "SCR": scr,
                "RQD": rqd,
                "UCS": ucs,
                "remarks": remarks
            })
            continue

        prev = merged[-1]

        # Blank code: fold into previous coded (or previous if no code either)
        if code == "":
            prev["to_depth_ft"] = max(prev.get("to_depth_ft", to_d), to_d)
            if desc:
                if prev.get("description"):
                    prev["description"] += "; " + desc
                else:
                    prev["description"] = desc
            # Merge remarks
            if remarks:
                if prev.get("remarks"):
                    prev["remarks"] += "; " + remarks
                else:
                    prev["remarks"] = remarks
            # Keep first non-null test values
            if spt_n is not None and prev.get("SPT_N_Value") is None:
                prev["SPT_N_Value"] = spt_n
            if spt_blows and not prev.get("SPT_Blows"):
                prev["SPT_Blows"] = spt_blows
            continue

        # Same code as previous: merge
        if prev.get("layer_code", "") == code:
            prev["to_depth_ft"] = max(prev.get("to_depth_ft", to_d), to_d)
            if desc:
                if prev.get("description"):
                    prev["description"] += "; " + desc
                else:
                    prev["description"] = desc
            # Merge remarks
            if remarks:
                if prev.get("remarks"):
                    prev["remarks"] += "; " + remarks
                else:
                    prev["remarks"] = remarks
            continue

        # New code: start new layer
        merged.append({
            "from_depth_ft": from_d,
            "to_depth_ft": to_d,
            "layer_code": code,
            "description": desc,
            "classification": classification,
            "SPT_N_Value": spt_n,
            "SPT_Blows": spt_blows,
            "TCR": tcr,
            "SCR": scr,
            "RQD": rqd,
            "UCS": ucs,
            "remarks": remarks
        })

    # Enforce continuous depths: align each start to previous end and prevent negative thickness
    for i in range(1, len(merged)):
        prev = merged[i - 1]
        curr = merged[i]
        if curr["from_depth_ft"] != prev["to_depth_ft"]:
            curr["from_depth_ft"] = prev["to_depth_ft"]
        if curr["to_depth_ft"] < curr["from_depth_ft"]:
            curr["to_depth_ft"] = curr["from_depth_ft"]

    return merged

# --- Default output field schema (used when config/output_fields.json is absent) ---
DEFAULT_OUTPUT_FIELDS = [
    {"name": "InputPath", "type": "esriFieldTypeString", "alias": "Input Path"},
    {"name": "Boring Log #", "type": "esriFieldTypeString", "alias": "Boring Log Number"},
    {"name": "Project", "type": "esriFieldTypeString", "alias": "Project"},
    {"name": "Contractor", "type": "esriFieldTypeString", "alias": "Contractor"},
    {"name": "Location", "type": "esriFieldTypeString", "alias": "Location"},
    {"name": "Start Date", "type": "esriFieldTypeString", "alias": "Start Date"},
    {"name": "Finish Date", "type": "esriFieldTypeString", "alias": "Finish Date"},
    {"name": "Rig Type", "type": "esriFieldTypeString", "alias": "Rig Type"},
    {"name": "Drilling Method", "type": "esriFieldTypeString", "alias": "Drilling Method"},
    {"name": "Driller", "type": "esriFieldTypeString", "alias": "Driller"},
    {"name": "Ground Level", "type": "esriFieldTypeDouble", "alias": "Ground Level (m)"},
    {"name": "Water Depth", "type": "esriFieldTypeDouble", "alias": "Water Depth (m)"},
    {"name": "Hole Depth", "type": "esriFieldTypeDouble", "alias": "Hole Depth (m)"},
    {"name": "LATITUDE", "type": "esriFieldTypeDouble", "alias": "Latitude"},
    {"name": "LONGITUDE", "type": "esriFieldTypeDouble", "alias": "Longitude"},
    {"name": "Northing", "type": "esriFieldTypeDouble", "alias": "Northing (m)"},
    {"name": "Easting", "type": "esriFieldTypeDouble", "alias": "Easting (m)"},
    {"name": "LayerNumber", "type": "esriFieldTypeInteger", "alias": "Layer Number"},
    {"name": "LayerCode", "type": "esriFieldTypeString", "alias": "Layer Code"},
    {"name": "Classification", "type": "esriFieldTypeString", "alias": "Classification"},
    {"name": "FromDepthFt", "type": "esriFieldTypeDouble", "alias": "From Depth (m)"},
    {"name": "ToDepthFt", "type": "esriFieldTypeDouble", "alias": "To Depth (m)"},
    {"name": "Lithology", "type": "esriFieldTypeString", "alias": "Lithology Description"},
    {"name": "SPT_N_Value", "type": "esriFieldTypeInteger", "alias": "SPT N-Value"},
    {"name": "SPT_Blows", "type": "esriFieldTypeString", "alias": "SPT Blow Counts"},
    {"name": "TCR", "type": "esriFieldTypeDouble", "alias": "Total Core Recovery (%)"},
    {"name": "SCR", "type": "esriFieldTypeDouble", "alias": "Solid Core Recovery (%)"},
    {"name": "RQD", "type": "esriFieldTypeDouble", "alias": "Rock Quality Designation (%)"},
    {"name": "UCS", "type": "esriFieldTypeDouble", "alias": "Unconfined Compressive Strength (MPa)"},
    {"name": "Remarks", "type": "esriFieldTypeString", "alias": "Remarks"},
    {"name": "Error", "type": "esriFieldTypeString", "alias": "Error Message"}
]

# --- Providers ---------------------------------------------------------------
# The tool supports multiple LLM providers. Anthropic is the proven default;
# OpenAI and Gemini are additive. Endpoints/model defaults live here (and in
# config/settings.json, which overrides these) so they can be corrected without a
# code change if a provider's API drifts. The end user picks provider + model +
# matching API key at runtime via the tool's Model Arguments.
SUPPORTED_PROVIDERS = ("anthropic", "openai", "gemini", "azure")

# Ceiling the max_tokens retry can climb to when a response is truncated. For very
# large / multi-borehole PDFs, prefer splitting the PDF into smaller page ranges
# (see docs) over relying on a single large response.
MAX_TOKENS_CEILING = 32768

# temperature None => omitted from the request (some models reject sampling params).
# Non-Anthropic default model ids are placeholders — set them to a model your key can
# access. The user normally supplies the model at runtime anyway.
DEFAULT_PROVIDERS = {
    "anthropic": {
        "endpoint": "https://api.anthropic.com/v1/messages",
        "model": "claude-sonnet-4-6",
        "fallback_model": "claude-haiku-4-5",
        "max_tokens": 8192,
        "temperature": 0.0,
    },
    "openai": {
        "endpoint": "https://api.openai.com/v1/chat/completions",
        "model": "gpt-5.6",
        "fallback_model": "",
        "max_tokens": 8192,
        "temperature": None,
    },
    "gemini": {
        "endpoint": "https://generativelanguage.googleapis.com/v1beta/models",
        "model": "gemini-2.5-flash",
        "fallback_model": "",
        "max_tokens": 8192,
        "temperature": None,
    },
    # Azure OpenAI / Azure AI Foundry: same chat-completions body as OpenAI, but the
    # auth header is `api-key` (not Bearer) and the endpoint is the FULL Azure deployment
    # URL, which the user must supply (endpoint left blank on purpose). The deployment
    # name lives in that URL; `model` is informational.
    "azure": {
        "endpoint": "",
        "model": "",
        "fallback_model": "",
        "max_tokens": 8192,
        "temperature": None,
    },
}

# --- Default runtime settings (used when config/settings.json is absent) ---
DEFAULT_SETTINGS = {
    "provider": "anthropic",
    "pages_per_chunk": 0,
    "providers": DEFAULT_PROVIDERS,
}


def provider_defaults(provider):
    """Embedded defaults for a provider; anthropic if unknown."""
    return DEFAULT_PROVIDERS.get((provider or "anthropic").lower(), DEFAULT_PROVIDERS["anthropic"])


def build_provider_request(provider, model, system_prompt, instruction, base64_pdf,
                           max_tokens, temperature, api_key, endpoint):
    """Return (url, headers, json_body) for the selected provider's PDF request."""
    provider = (provider or "anthropic").lower()

    if provider == "anthropic":
        body = {
            "model": model,
            "max_tokens": max_tokens,
            "system": system_prompt,
            "messages": [{
                "role": "user",
                "content": [
                    {"type": "document", "source": {"type": "base64",
                                                    "media_type": "application/pdf",
                                                    "data": base64_pdf}},
                    {"type": "text", "text": instruction},
                ],
            }],
        }
        if temperature is not None:
            body["temperature"] = temperature
        headers = {"Content-Type": "application/json", "x-api-key": api_key,
                   "anthropic-version": "2023-06-01"}
        return endpoint, headers, body

    if provider in ("openai", "azure"):
        data_uri = "data:application/pdf;base64," + base64_pdf
        body = {
            "model": model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": [
                    {"type": "file", "file": {"filename": "document.pdf", "file_data": data_uri}},
                    {"type": "text", "text": instruction},
                ]},
            ],
            "max_completion_tokens": max_tokens,
            "response_format": {"type": "json_object"},
        }
        if temperature is not None:
            body["temperature"] = temperature
        if provider == "openai":
            headers = {"Content-Type": "application/json", "Authorization": "Bearer " + api_key}
        else:
            # Azure OpenAI / Azure AI Foundry: api-key header; endpoint is the full Azure
            # deployment URL (.../deployments/<name>/chat/completions?api-version=...).
            headers = {"Content-Type": "application/json", "api-key": api_key}
        return endpoint, headers, body

    if provider == "gemini":
        gen = {"maxOutputTokens": max_tokens, "responseMimeType": "application/json"}
        if temperature is not None:
            gen["temperature"] = temperature
        body = {
            "system_instruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"parts": [
                {"text": instruction},
                {"inline_data": {"mime_type": "application/pdf", "data": base64_pdf}},
            ]}],
            "generationConfig": gen,
        }
        # Gemini carries the model in the path and the key as a query parameter.
        url = endpoint.rstrip("/") + "/" + model + ":generateContent?key=" + api_key
        return url, {"Content-Type": "application/json"}, body

    raise ValueError("Unsupported provider '%s'. Supported: %s"
                     % (provider, ", ".join(SUPPORTED_PROVIDERS)))


def parse_provider_response(provider, response_json):
    """Return (text, normalized_stop). normalized_stop is 'max_tokens' when the
    response was truncated (caller retries with a higher limit), else 'ok'."""
    provider = (provider or "anthropic").lower()

    if provider == "anthropic":
        blocks = response_json.get("content", []) or []
        text = "\n".join(b.get("text", "") for b in blocks if b.get("type") == "text").strip()
        stop = "max_tokens" if response_json.get("stop_reason") == "max_tokens" else "ok"
        return text, stop

    if provider in ("openai", "azure"):
        choices = response_json.get("choices", []) or []
        if not choices:
            return "", "ok"
        text = ((choices[0].get("message", {}) or {}).get("content", "") or "").strip()
        stop = "max_tokens" if choices[0].get("finish_reason") == "length" else "ok"
        return text, stop

    if provider == "gemini":
        cands = response_json.get("candidates", []) or []
        if not cands:
            return "", "ok"
        parts = ((cands[0].get("content", {}) or {}).get("parts", []) or [])
        text = "\n".join(p.get("text", "") for p in parts if "text" in p).strip()
        stop = "max_tokens" if cands[0].get("finishReason") == "MAX_TOKENS" else "ok"
        return text, stop

    raise ValueError("Unsupported provider '%s'." % provider)


def _package_dir():
    """Directory this .py lives in inside the unpacked .dlpk (where config/ sits)."""
    try:
        return os.path.dirname(os.path.abspath(__file__))
    except NameError:
        return os.getcwd()


def load_settings(base_dir=None):
    """Deep-merge config/settings.json over DEFAULT_SETTINGS. Never raises.

    Config wins per key; a partially-specified provider block inherits the missing
    keys (endpoint/model/etc.) from the embedded defaults. `temperature: null` is
    preserved as None (meaning: omit the sampling parameter)."""
    settings = json.loads(json.dumps(DEFAULT_SETTINGS))  # deep copy
    path = os.path.join(base_dir or _package_dir(), "config", "settings.json")
    try:
        with open(path, "r", encoding="utf-8") as f:
            loaded = json.load(f)
        if isinstance(loaded, dict):
            if loaded.get("provider"):
                settings["provider"] = loaded["provider"]
            if "pages_per_chunk" in loaded:
                settings["pages_per_chunk"] = loaded["pages_per_chunk"]
            if isinstance(loaded.get("providers"), dict):
                for name, pc in loaded["providers"].items():
                    if not isinstance(pc, dict):
                        continue
                    merged = dict(settings["providers"].get(name, {}))
                    merged.update(pc)  # includes temperature: null -> None
                    settings["providers"][name] = merged
    except FileNotFoundError:
        pass
    except Exception as e:
        try:
            arcpy.AddWarning(f"Could not read settings.json ({e}); using embedded defaults.")
        except Exception:
            pass
    return settings


def load_extraction_prompt(base_dir=None, override_path=None):
    """Return the system prompt: override file > bundled config > embedded default."""
    candidates = []
    if override_path:
        candidates.append(override_path)
    candidates.append(os.path.join(base_dir or _package_dir(), "config", "extraction_prompt.md"))
    for path in candidates:
        try:
            with open(path, "r", encoding="utf-8") as f:
                text = f.read().strip()
            if text:
                return text
        except FileNotFoundError:
            continue
        except Exception as e:
            try:
                arcpy.AddWarning(f"Could not read prompt file {path} ({e}); trying next source.")
            except Exception:
                pass
    return DEFAULT_EXTRACTION_SYSTEM_PROMPT


def load_output_fields(base_dir=None, override_path=None):
    """Return the output field schema: override file > bundled config > embedded default."""
    candidates = []
    if override_path:
        candidates.append(override_path)
    candidates.append(os.path.join(base_dir or _package_dir(), "config", "output_fields.json"))
    for path in candidates:
        try:
            with open(path, "r", encoding="utf-8") as f:
                fields = json.load(f)
            if isinstance(fields, list) and fields:
                return fields
        except FileNotFoundError:
            continue
        except Exception as e:
            try:
                arcpy.AddWarning(f"Could not read output fields file {path} ({e}); trying next source.")
            except Exception:
                pass
    return DEFAULT_OUTPUT_FIELDS


class SoilBoringExtractor:
    def __init__(self, **kwargs):
        """Define the tool (tool name is the name of the class)."""
        self.name = "Soil Boring Log Extractor"
        self.description = ("Uses a large language model (Anthropic, OpenAI, Gemini, or Azure "
                            "OpenAI) to extract structured geotechnical data from soil boring log PDFs.")

    def initialize(self, **kwargs):
        """
        This method is required by the ArcGIS deep learning framework.
        It is called once per process and can be used for initialization.
        """
        pass

    def getParameterInfo(self, **kwargs):
        """Define the Model Arguments shown in the Process Text Using AI tool.

        Each entry becomes an editable row under "Model Arguments" in the
        geoprocessing dialog, so end users configure the tool WITHOUT opening or
        editing the .dlpk. The 'name' is the keyword the value is passed under;
        the 'value' is the default shown (empty = required-looking placeholder).
        Defaults are read from the bundled config/settings.json so a rebuilt,
        customer-specific package can pre-fill them.
        """
        settings = load_settings()
        default_provider = settings.get('provider', 'anthropic')
        pdef = settings.get('providers', {}).get(default_provider) or provider_defaults(default_provider)
        return [
            {
                'name': 'provider',
                'dataType': 'string',
                'value': default_provider,
                'required': False,
                'displayName': 'Provider',
                'description': 'LLM provider: anthropic, openai, gemini, or azure (Azure OpenAI / AI '
                               'Foundry). The API Key below must be a key for the chosen provider. For '
                               'azure, also set the API Endpoint. Leave as-is for the packaged default.'
            },
            {
                'name': 'ai_connection_file',
                'dataType': 'string',
                'value': '',
                'required': True,
                'displayName': 'API Key',
                'description': 'API key for the chosen Provider (Anthropic sk-ant-..., OpenAI sk-..., a '
                               'Google AI Studio key, or an Azure resource key). Supplied per run; not stored in the package.'
            },
            {
                'name': 'model_name',
                'dataType': 'string',
                'value': pdef.get('model', ''),
                'required': False,
                'displayName': 'Model',
                'description': 'Model id for the chosen provider (e.g. claude-sonnet-4-6, a gpt-* model, or '
                               'a gemini-* model). Leave as-is to use the packaged default.'
            },
            {
                'name': 'fallback_model',
                'dataType': 'string',
                'value': pdef.get('fallback_model', ''),
                'required': False,
                'displayName': 'Fallback Model',
                'description': 'Model used automatically if the primary model is unavailable (same provider).'
            },
            {
                'name': 'api_endpoint',
                'dataType': 'string',
                'value': '',
                'required': False,
                'displayName': 'API Endpoint (azure)',
                'description': 'Full endpoint URL override. REQUIRED for the azure provider: your Azure '
                               'OpenAI chat-completions URL including deployment and api-version, e.g. '
                               'https://<resource>.openai.azure.com/openai/deployments/<deployment>/'
                               'chat/completions?api-version=2024-10-21 . Leave blank for anthropic/openai/gemini.'
            },
            {
                'name': 'prompt_file',
                'dataType': 'string',
                'value': '',
                'required': False,
                'displayName': 'Prompt File (optional)',
                'description': 'Optional path to a .md/.txt file whose contents replace the '
                               'packaged extraction prompt for this run. Leave blank to use the '
                               'prompt bundled in the package.'
            },
            {
                'name': 'output_fields_file',
                'dataType': 'string',
                'value': '',
                'required': False,
                'displayName': 'Output Fields File (optional)',
                'description': 'Optional path to a JSON file defining the output field schema. '
                               'Leave blank to use the schema bundled in the package.'
            },
            {
                'name': 'pages_per_chunk',
                'dataType': 'string',
                'value': str(settings.get('pages_per_chunk', 0)),
                'required': False,
                'displayName': 'Pages Per Chunk',
                'description': 'Split each PDF into page-range chunks of this many pages and process '
                               'each separately, then combine the records. Use for large / multi-borehole '
                               'PDFs that otherwise truncate. 0 (default) = process the whole PDF at once. '
                               'Tip: align with your logs (e.g. pages per boring) so one boring is not split.'
            },
        ]

    def getConfiguration(self, **kwargs):
        """
        Resolve runtime configuration from three layers, most specific first:
          1. Model Arguments the end user typed in the tool dialog (kwargs)
          2. The config/ files bundled inside this .dlpk (settings/prompt/fields)
          3. The embedded defaults in this file (last-resort fallback)
        This lets one package serve many customers: each supplies their own key
        and (optionally) model in the dialog, while the packaged config provides
        the extraction prompt and sensible defaults.
        """
        base_dir = kwargs.get('config_dir') or _package_dir()
        settings = load_settings(base_dir)

        provider = (kwargs.get('provider') or '').strip().lower() or settings.get('provider') or 'anthropic'
        if provider not in SUPPORTED_PROVIDERS:
            msg = "Unsupported provider '%s'. Choose one of: %s" % (provider, ", ".join(SUPPORTED_PROVIDERS))
            arcpy.AddError(msg)
            raise ValueError(msg)
        self.provider = provider

        pdef = provider_defaults(provider)
        pcfg = settings.get('providers', {}).get(provider, {}) or {}

        def pick(key):
            v = pcfg.get(key)
            return v if v is not None else pdef.get(key)

        # Non-empty kwarg (tool Model Argument) wins over packaged provider config.
        self.model_name = (kwargs.get('model_name') or '').strip() or pick('model')
        self.fallback_model = (kwargs.get('fallback_model') or '').strip() or (pick('fallback_model') or '')
        self.api_endpoint_url = (kwargs.get('api_endpoint') or '').strip() or pick('endpoint')
        self.max_tokens = int(kwargs.get('max_tokens') or pick('max_tokens') or 8192)

        if provider == "azure" and not self.api_endpoint_url:
            msg = ("The 'azure' provider requires an endpoint. Set the 'API Endpoint (azure)' Model "
                   "Argument (or providers.azure.endpoint in settings.json) to your full Azure "
                   "chat-completions URL including the deployment name and api-version.")
            arcpy.AddError(msg)
            raise ValueError(msg)

        # temperature: explicit kwarg wins; else provider config (null -> omitted).
        if 'temperature' in kwargs and str(kwargs.get('temperature')).strip() not in ('', 'None'):
            self.temperature = float(kwargs.get('temperature'))
        else:
            t = pcfg.get('temperature', pdef.get('temperature'))
            self.temperature = float(t) if (t is not None and str(t) != '') else None

        # Prompt and output-field schema: optional per-run override file, else bundled, else embedded.
        self.extraction_prompt = load_extraction_prompt(base_dir, (kwargs.get('prompt_file') or '').strip() or None)
        self.output_fields = load_output_fields(base_dir, (kwargs.get('output_fields_file') or '').strip() or None)

        # Optional PDF page-range chunking (0 = process the whole PDF in one request).
        try:
            self.pages_per_chunk = int(kwargs.get('pages_per_chunk') or settings.get('pages_per_chunk') or 0)
        except (ValueError, TypeError):
            self.pages_per_chunk = 0
        if self.pages_per_chunk < 0:
            self.pages_per_chunk = 0

        self.api_key = resolve_api_key(kwargs)
        if not self.api_key:
            msg = ("An API key for the '%s' provider must be supplied in the tool's Model Arguments "
                   "(API Key), or via claude_api_key / anthropic_api_key / api_key." % provider)
            arcpy.AddMessage(msg)
            raise ValueError(msg)

        arcpy.AddMessage(f"SoilBoringExtractor v{__version__}")
        arcpy.AddMessage(f"Provider: {self.provider} | model: {self.model_name} | fallback: {self.fallback_model or '(none)'}")
        arcpy.AddMessage(f"Endpoint: {self.api_endpoint_url}")
        arcpy.AddMessage(f"API Key configured (last 4 chars): ...{self.api_key[-4:] if self.api_key else 'None'}")

        kwargs['batch_size'] = 50
        return kwargs

    def predict(self, feature_set: FeatureSet, **kwargs):
        """
        Processes each feature, reads its linked PDF file, sends it to Claude,
        and returns the extracted data in a new FeatureSet.
        """
        try:
            # Ensure configuration is loaded
            if not hasattr(self, 'api_endpoint_url'):
                self.getConfiguration(**kwargs)

            input_field_name = kwargs["input_field"][0]
            arcpy.AddMessage(f"Input field name: {input_field_name}")
            arcpy.AddMessage(f"Feature set columns: {list(feature_set.df.columns)}")
            
            if input_field_name not in feature_set.df.columns:
                arcpy.AddError(f"Field '{input_field_name}' not found in input data. Available fields: {list(feature_set.df.columns)}")
                return feature_set
                
            pdf_paths = feature_set.df[input_field_name].to_list()
            arcpy.AddMessage(f"Found {len(pdf_paths)} input paths")
            arcpy.AddMessage(f"Input paths: {pdf_paths}")

            # Only process PDF files; skip others (e.g., exported GeoJSON)
            filtered_paths = [p for p in pdf_paths if str(p).lower().endswith('.pdf')]
            skipped = [p for p in pdf_paths if p not in filtered_paths]
            if skipped:
                arcpy.AddWarning(f"Skipping non-PDF inputs: {skipped}")
            pdf_paths = filtered_paths

            if not pdf_paths:
                arcpy.AddError("No PDF inputs to process after filtering")
                return feature_set
            arcpy.AddMessage(f"Processing {len(pdf_paths)} PDF(s): {pdf_paths}")

        except Exception as e:
            arcpy.AddError(f"Error in predict method initialization: {e}")
            return feature_set
        
        processed_features = []
        stop_processing = False
        
        # Expand each PDF into work items: (source_path, base64, chunk_label).
        # With Pages Per Chunk > 0, large PDFs are split into page ranges to avoid token
        # truncation; otherwise each PDF is a single "full" work item (original behavior).
        ppc = getattr(self, "pages_per_chunk", 0) or 0
        if ppc > 0:
            arcpy.AddMessage(f"Chunking enabled: {ppc} page(s) per chunk.")
        work_items = []
        for pdf_path in pdf_paths:
            try:
                for _b64, _label in build_pdf_chunks(pdf_path, ppc):
                    work_items.append((pdf_path, _b64, _label))
            except Exception as e:
                arcpy.AddError(f"Error preparing PDF {pdf_path}: {e}")
                processed_features.append({
                    "attributes": {"InputPath": pdf_path, "Error": f"Failed to read/split PDF: {e}"}
                })
        if ppc > 0:
            arcpy.AddMessage(f"Prepared {len(work_items)} chunk(s) from {len(pdf_paths)} PDF(s).")

        # Loop through each work item (a whole PDF, or a page-range chunk of one)
        for pdf_path, base64_pdf, chunk_label in work_items:
            if stop_processing:
                break
            try:
                arcpy.AddMessage(f"Processing: {pdf_path} [{chunk_label}]")
                
                # 2. Size guard — estimate this chunk's bytes from the base64 length.
                approx_bytes = len(base64_pdf) * 3 // 4
                if approx_bytes > 24 * 1024 * 1024:
                    raise ValueError(
                        f"PDF chunk is ~{approx_bytes / (1024 * 1024):.1f} MB. Requests near this size "
                        f"often exceed provider request limits (Anthropic ~32 MB). Lower Pages Per Chunk."
                    )

                instruction = "Extract all boreholes from the full PDF and return only valid JSON matching the required schema."

                # 3. Make the API call to the selected provider, with retry logic.
                extracted_data_list = []
                max_retries = 5
                retry_delay = 2

                for attempt in range(max_retries):
                    try:
                        url, headers, payload_data = build_provider_request(
                            self.provider, self.model_name, self.extraction_prompt,
                            instruction, base64_pdf, self.max_tokens,
                            getattr(self, "temperature", None), self.api_key,
                            self.api_endpoint_url
                        )

                        response = requests.post(
                            url=url,
                            headers=headers,
                            json=payload_data,
                            verify=True,
                            timeout=600
                        )

                        try:
                            response.raise_for_status()
                        except requests.exceptions.HTTPError as http_err:
                            status = http_err.response.status_code if http_err.response is not None else None
                            error_details = extract_api_error_details(response)

                            if status in (400, 404) and "model" in error_details.lower() and self.fallback_model and self.model_name != self.fallback_model:
                                arcpy.AddWarning(
                                    f"Model '{self.model_name}' unavailable ({error_details}). Falling back to '{self.fallback_model}'."
                                )
                                self.model_name = self.fallback_model
                                continue

                            # 4xx errors are usually malformed requests or unsupported inputs, not transient failures.
                            if status and 400 <= status < 500:
                                raise requests.exceptions.HTTPError(
                                    f"HTTP {status}: {error_details}",
                                    response=http_err.response
                                ) from http_err
                            raise

                        response_json = response.json()
                        arcpy.AddMessage(f"{self.provider} API call successful for {pdf_path}")

                        if isinstance(response_json, dict) and response_json.get("error"):
                            arcpy.AddError(f"{self.provider} API Error for {pdf_path}: {response_json}")
                            extracted_data_list = [{"Error": f"API Error: {response_json.get('error', 'Unknown error')}"}]
                            break

                        llm_output_str, norm_stop = parse_provider_response(self.provider, response_json)

                        if norm_stop == "max_tokens":
                            arcpy.AddWarning(f"Response truncated (max tokens) for {pdf_path}. Retrying with increased limit...")
                            self.max_tokens = min(self.max_tokens + 2048, MAX_TOKENS_CEILING)
                            if attempt < max_retries - 1:
                                continue

                        if not llm_output_str:
                            if attempt < max_retries - 1:
                                arcpy.AddWarning(f"No text content in Claude response (attempt {attempt + 1}/{max_retries}), retrying...")
                                continue
                            extracted_data_list = [{"Error": "No text content in API response"}]
                            break

                        arcpy.AddMessage(f"Raw Claude output for {pdf_path}: {llm_output_str[:1000]}...")

                        try:
                            parsed_llm_output = json.loads(llm_output_str)
                            if isinstance(parsed_llm_output, list):
                                if parsed_llm_output and isinstance(parsed_llm_output[0], dict) and "data" in parsed_llm_output[0]:
                                    extracted_data_list = [item["data"] for item in parsed_llm_output]
                                else:
                                    extracted_data_list = parsed_llm_output
                            elif isinstance(parsed_llm_output, dict):
                                if "data" in parsed_llm_output:
                                    data_content = parsed_llm_output["data"]
                                    extracted_data_list = data_content if isinstance(data_content, list) else [data_content]
                                else:
                                    extracted_data_list = [parsed_llm_output]
                            else:
                                extracted_data_list = [parsed_llm_output]

                            arcpy.AddMessage(f"Successfully parsed JSON for {pdf_path}")
                            arcpy.AddMessage(f"Number of boring logs extracted: {len(extracted_data_list)}")
                            break
                        except json.JSONDecodeError as json_err:
                            arcpy.AddWarning(f"JSON parsing failed for {pdf_path}: {json_err}")
                            json_match = re.search(r'(\{.*\}|\[.*\])', llm_output_str, re.DOTALL)
                            if json_match:
                                try:
                                    parsed_llm_output = json.loads(json_match.group(0))
                                    if isinstance(parsed_llm_output, list):
                                        if parsed_llm_output and isinstance(parsed_llm_output[0], dict) and "data" in parsed_llm_output[0]:
                                            extracted_data_list = [item["data"] for item in parsed_llm_output]
                                        else:
                                            extracted_data_list = parsed_llm_output
                                    elif isinstance(parsed_llm_output, dict):
                                        if "data" in parsed_llm_output:
                                            data_content = parsed_llm_output["data"]
                                            extracted_data_list = data_content if isinstance(data_content, list) else [data_content]
                                        else:
                                            extracted_data_list = [parsed_llm_output]
                                    else:
                                        extracted_data_list = [parsed_llm_output]
                                    arcpy.AddMessage(f"Successfully extracted JSON from wrapped response for {pdf_path}")
                                    break
                                except json.JSONDecodeError:
                                    pass

                            if attempt < max_retries - 1:
                                arcpy.AddWarning(f"Retrying API call due to JSON parsing error (attempt {attempt + 1}/{max_retries})")
                                continue
                            extracted_data_list = [{"Error": f"JSON parsing failed: {json_err}"}]
                            break

                    except requests.exceptions.RequestException as e:
                        response = getattr(e, "response", None)
                        status = response.status_code if response is not None else None
                        if status and 400 <= status < 500:
                            arcpy.AddError(f"Claude API request rejected for {pdf_path}: {e}")
                            extracted_data_list = [{"Error": f"API Request rejected: {e}"}]
                            if status == 401:
                                stop_processing = True
                            break

                        if attempt < max_retries - 1:
                            arcpy.AddWarning(f"Claude API request failed for {pdf_path} (attempt {attempt + 1}/{max_retries}): {e}. Retrying in {retry_delay} seconds...")
                            time.sleep(retry_delay)
                            retry_delay *= 2
                        else:
                            arcpy.AddError(f"Claude API request failed for {pdf_path} after {max_retries} attempts: {e}")
                            extracted_data_list = [{"Error": f"API Request failed after {max_retries} attempts: {e}"}]

                # Fallback if no data was extracted
                if not extracted_data_list:
                    extracted_data_list = [{"Error": "Failed to extract data"}]
                
                # 4. Process each boring log and create output features
                # For each boring log, extract base attributes and lithology layers
                for boring_log_idx, extracted_data in enumerate(extracted_data_list):
                    try:
                        if is_error_result(extracted_data):
                            processed_features.append({
                                "attributes": sanitize_attributes({
                                    "InputPath": pdf_path,
                                    "Error": extracted_data.get("Error", "Failed to extract data")
                                })
                            })
                            arcpy.AddError(f"Failed to extract data from {pdf_path}: {extracted_data.get('Error', 'Unknown error')}")
                            continue

                        # Create base attributes that apply to this boring log
                        base_attributes = {"InputPath": pdf_path}
                        
                        # Extract all fields directly from extracted_data
                        # String fields
                        for key in ["Boring Log #", "Project", "Contractor", "Location", 
                                   "Start Date", "Finish Date", "Rig Type", "Drilling Method", 
                                   "Driller"]:
                            value = extracted_data.get(key, "")
                            base_attributes[key] = value if value else ""
                        
                        # Numeric fields
                        for key in ["Water Depth", "Hole Depth", "LATITUDE", "LONGITUDE",
                                   "Ground Level", "Northing", "Easting"]:
                            value = extracted_data.get(key, "")
                            try:
                                base_attributes[key] = float(value) if value and value != "" else None
                            except (ValueError, TypeError):
                                base_attributes[key] = None
                        
                        # Get lithology layers and create one record per layer (no collapsing - keep every sub-record)
                        lithology_layers = extracted_data.get("lithology_layers", [])
                        
                        if lithology_layers:
                            # Create a record for each individual lithology layer (no merging)
                            for layer_idx, layer in enumerate(lithology_layers):
                                output_attributes = base_attributes.copy()
                                output_attributes["LayerNumber"] = layer_idx + 1
                                output_attributes["FromDepthFt"] = float(layer.get("from_depth_ft", 0)) if layer.get("from_depth_ft") is not None else 0.0
                                output_attributes["ToDepthFt"] = float(layer.get("to_depth_ft", 0)) if layer.get("to_depth_ft") is not None else 0.0
                                output_attributes["Lithology"] = layer.get("description", layer.get("lithology", "")) or ""
                                output_attributes["LayerCode"] = layer.get("layer_code", "") or ""
                                output_attributes["Classification"] = layer.get("classification", "") or ""
                                
                                # SPT data - handle values like ">50", "REF", etc. as strings
                                spt_n = layer.get("SPT_N_Value")
                                if spt_n is not None:
                                    # Try to convert to int, but keep as string if it contains non-numeric chars
                                    try:
                                        output_attributes["SPT_N_Value"] = int(spt_n)
                                    except (ValueError, TypeError):
                                        # Store as string for values like ">50", "REF", etc.
                                        output_attributes["SPT_N_Value"] = None
                                        # Append to remarks if it's a special value
                                        spt_note = f"SPT N-Value: {spt_n}"
                                        existing_remarks = layer.get("remarks", "") or ""
                                        output_attributes["Remarks"] = f"{existing_remarks}; {spt_note}" if existing_remarks else spt_note
                                else:
                                    output_attributes["SPT_N_Value"] = None
                                output_attributes["SPT_Blows"] = layer.get("SPT_Blows", "") or ""
                                
                                # Core recovery stats (for rock) - handle string values gracefully
                                for stat in ["TCR", "SCR", "RQD"]:
                                    val = layer.get(stat)
                                    if val is not None:
                                        try:
                                            output_attributes[stat] = float(val)
                                        except (ValueError, TypeError):
                                            output_attributes[stat] = None
                                    else:
                                        output_attributes[stat] = None
                                
                                ucs = layer.get("UCS")
                                if ucs is not None:
                                    try:
                                        output_attributes["UCS"] = float(ucs)
                                    except (ValueError, TypeError):
                                        output_attributes["UCS"] = None
                                else:
                                    output_attributes["UCS"] = None
                                
                                output_attributes["Remarks"] = output_attributes.get("Remarks") or layer.get("remarks", "") or ""
                                
                                # Sanitize all attributes to ensure proper types
                                output_attributes = sanitize_attributes(output_attributes)
                                
                                # Add geometry using the boring location coordinates
                                latitude = base_attributes.get("LATITUDE")
                                longitude = base_attributes.get("LONGITUDE")
                                feature = {"attributes": output_attributes}
                                if latitude and longitude and latitude != 0.0 and longitude != 0.0:
                                    feature["geometry"] = {
                                        "x": longitude,
                                        "y": latitude
                                    }
                                
                                processed_features.append(feature)
                        else:
                            # If no lithology layers, still create a record for the boring log
                            output_attributes = sanitize_attributes(base_attributes.copy())
                            latitude = base_attributes.get("LATITUDE")
                            longitude = base_attributes.get("LONGITUDE")
                            feature = {"attributes": output_attributes}
                            if latitude and longitude and latitude != 0.0 and longitude != 0.0:
                                feature["geometry"] = {
                                    "x": longitude,
                                    "y": latitude
                                }
                            processed_features.append(feature)
                        
                        arcpy.AddMessage(f"Successfully extracted boring log {boring_log_idx + 1} from {pdf_path}. Created {len(lithology_layers) if lithology_layers else 1} record(s)")
                    
                    except Exception as e:
                        arcpy.AddError(f"Error processing boring log {boring_log_idx + 1} from {pdf_path}: {e}")
                        processed_features.append({
                            "attributes": sanitize_attributes({"InputPath": pdf_path, "Error": f"Error processing boring log: {e}"})
                        })
                        
            except Exception as e:
                arcpy.AddError(f"Unexpected error processing {pdf_path}: {e}")
                processed_features.append({
                    "attributes": sanitize_attributes({"InputPath": pdf_path, "Error": f"Processing error: {e}"})
                })
                continue
                
        # Define fields for the output FeatureSet
        if not processed_features:
            return feature_set  # Return original if no files could be processed
        
        arcpy.AddMessage(f"Processing complete. Total records: {len(processed_features)}")
        
        # Output field schema. Uses config/output_fields.json (or the per-run
        # override file) when present; otherwise DEFAULT_OUTPUT_FIELDS.
        final_fields = self.output_fields
        
        feature_set_dict = {
            "fields": final_fields,
            "geometryType": "esriGeometryPoint",
            "features": processed_features,
            "spatialReference": {"wkid": 4326}
        }
        
        # Generate GeoJSON and save to file
        try:
            geojson_dict = create_geojson(processed_features, spatial_reference=4326)
            
            # Create output filename based on timestamp
            timestamp = time.strftime("%Y%m%d_%H%M%S")
            output_dir = os.path.dirname(pdf_paths[0]) if pdf_paths else os.getcwd()
            geojson_filename = os.path.join(output_dir, f"SoilBoring_Export_{timestamp}.geojson")
            
            if save_geojson(geojson_dict, geojson_filename):
                arcpy.AddMessage(f"GeoJSON exported successfully to: {geojson_filename}")
                arcpy.AddMessage(f"Total features in GeoJSON: {len(processed_features)}")
            else:
                arcpy.AddWarning(f"Failed to save GeoJSON file")
        except Exception as e:
            arcpy.AddError(f"Error generating GeoJSON: {e}")
        
        return FeatureSet.from_dict(feature_set_dict)