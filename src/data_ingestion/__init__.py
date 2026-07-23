"""
Data Ingestion Module
"""
from .markdown_parser import (
    CompanyData,
    MarkdownParser,
    CompanyDataExtractor,
    load_company_data,
    load_all_companies
)

from .universal_parser import (
    UniversalDocumentParser,
    ExtractedData,
    MultiFileExtraction,
    parse_uploaded_files,
    parse_single_file,
    SUPPORTED_EXTENSIONS,
)

__all__ = [
    # Legacy markdown parser
    'CompanyData',
    'MarkdownParser', 
    'CompanyDataExtractor',
    'load_company_data',
    'load_all_companies',
    # New universal parser
    'UniversalDocumentParser',
    'ExtractedData',
    'MultiFileExtraction',
    'parse_uploaded_files',
    'parse_single_file',
    'SUPPORTED_EXTENSIONS',
]
