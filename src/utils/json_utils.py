"""
JSON Utilities - Robust JSON Parsing for LLM Outputs
=====================================================

Provides robust JSON parsing that handles common LLM output issues:
- Trailing commas
- Single quotes instead of double quotes
- Markdown code block markers
- Unescaped characters
- Truncated JSON
"""

import json
import re
from typing import Any, Optional, Dict, List, Union


def clean_json_string(json_str: str) -> str:
    """
    Clean up common JSON issues from LLM output.
    
    Args:
        json_str: Raw JSON string from LLM
        
    Returns:
        Cleaned JSON string
    """
    if not json_str:
        return json_str
    
    # Remove markdown code block markers
    json_str = re.sub(r'```json\s*', '', json_str)
    json_str = re.sub(r'```\s*', '', json_str)
    
    # Remove trailing commas before } or ]
    json_str = re.sub(r',\s*}', '}', json_str)
    json_str = re.sub(r',\s*]', ']', json_str)
    
    # Replace single quotes with double quotes for string values
    # This handles mixed quote scenarios
    # First, protect escaped quotes
    json_str = json_str.replace("\\'", "__SINGLE_QUOTE__")
    json_str = json_str.replace('\\"', "__DOUBLE_QUOTE__")
    
    # Convert single-quoted strings to double-quoted
    json_str = re.sub(r"'([^']*)'", r'"\1"', json_str)
    
    # Restore protected quotes
    json_str = json_str.replace("__SINGLE_QUOTE__", "'")
    json_str = json_str.replace("__DOUBLE_QUOTE__", '\\"')
    
    # Fix unquoted keys (common LLM issue)
    # e.g., {query: "value"} -> {"query": "value"}
    json_str = re.sub(r'(\{|\,)\s*([a-zA-Z_][a-zA-Z0-9_]*)\s*:', r'\1"\2":', json_str)
    
    # Remove any control characters except newlines and tabs
    json_str = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]', '', json_str)
    
    return json_str


def safe_json_loads(
    text: str, 
    default: Any = None,
    extract_from_text: bool = True
) -> Optional[Any]:
    """
    Safely parse JSON from text, with automatic cleanup and extraction.
    
    Args:
        text: Text that may contain JSON
        default: Default value if parsing fails
        extract_from_text: Whether to try extracting JSON from surrounding text
        
    Returns:
        Parsed JSON or default value
    """
    if not text:
        return default
    
    # Try direct parse first
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    
    # Extract JSON from text if needed
    if extract_from_text:
        # Try to find JSON object or array
        json_match = re.search(r'(\{[\s\S]*\}|\[[\s\S]*\])', text)
        if json_match:
            text = json_match.group(1)
    
    # Clean and try again
    cleaned = clean_json_string(text)
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass
    
    # Try to find the largest valid JSON substring
    # Start with full text and reduce
    for end in range(len(cleaned), 0, -10):
        try:
            # Try to find a valid JSON endpoint
            test_str = cleaned[:end]
            # Count braces/brackets
            open_braces = test_str.count('{')
            close_braces = test_str.count('}')
            open_brackets = test_str.count('[')
            close_brackets = test_str.count(']')
            
            # Add missing closers
            if open_braces > close_braces:
                test_str += '}' * (open_braces - close_braces)
            if open_brackets > close_brackets:
                test_str += ']' * (open_brackets - close_brackets)
            
            result = json.loads(test_str)
            return result
        except:
            continue
    
    return default


def extract_json_object(text: str, default: Dict = None) -> Optional[Dict]:
    """
    Extract a JSON object from text.
    
    Args:
        text: Text containing a JSON object
        default: Default value if extraction fails
        
    Returns:
        Extracted dict or default
    """
    result = safe_json_loads(text, default)
    if isinstance(result, dict):
        return result
    return default


def extract_json_array(text: str, default: List = None) -> Optional[List]:
    """
    Extract a JSON array from text.
    
    Args:
        text: Text containing a JSON array
        default: Default value if extraction fails
        
    Returns:
        Extracted list or default
    """
    result = safe_json_loads(text, default)
    if isinstance(result, list):
        return result
    return default


def extract_field_values(text: str, field_name: str) -> List[str]:
    """
    Extract values for a specific field from potentially malformed JSON.
    Useful when JSON is broken but we need specific values.
    
    Args:
        text: Text containing field values
        field_name: Name of the field to extract
        
    Returns:
        List of extracted values
    """
    values = []
    
    # Pattern for "field": "value" or "field": value
    patterns = [
        rf'"{field_name}"\s*:\s*"([^"]*)"',  # String value
        rf'"{field_name}"\s*:\s*(\d+(?:\.\d+)?)',  # Number value
        rf'"{field_name}"\s*:\s*(true|false|null)',  # Boolean/null
        rf"'{field_name}'\s*:\s*'([^']*)'",  # Single-quoted
    ]
    
    for pattern in patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        values.extend(matches)
    
    return values


def parse_llm_json_response(
    response: str,
    expected_type: str = "object"
) -> Union[Dict, List, None]:
    """
    Parse a JSON response from an LLM with robust error handling.
    
    Args:
        response: Raw LLM response text
        expected_type: "object" for dict, "array" for list
        
    Returns:
        Parsed JSON data or None
    """
    if expected_type == "array":
        return extract_json_array(response, [])
    return extract_json_object(response, {})
