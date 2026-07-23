"""
Universal Document Parser - Multi-format, AI-Enhanced Data Extraction
======================================================================

Handles ANY file type with intelligent parsing strategies:
- Structured: Excel, CSV, JSON, XML, YAML
- Documents: PDF, Word, Markdown, Text, HTML
- Images: JPG, PNG (with OCR)
- Archives: ZIP (extracts and processes all contents)
- Messy/Unstructured: Auto-detects and intelligently extracts

Uses AI (Janus) to understand and structure unorganized data.
"""

import asyncio
import base64
import io
import json
import mimetypes
import os
import re
import tempfile
import zipfile
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union
import sys

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from config.settings import DATA_DIR

# =============================================================================
# SUPPORTED FILE TYPES
# =============================================================================

SUPPORTED_EXTENSIONS = {
    # Documents
    '.md': 'markdown',
    '.txt': 'text',
    '.pdf': 'pdf',
    '.docx': 'word',
    '.doc': 'word',
    '.rtf': 'rtf',
    '.html': 'html',
    '.htm': 'html',
    
    # Spreadsheets
    '.xlsx': 'excel',
    '.xls': 'excel',
    '.csv': 'csv',
    '.tsv': 'tsv',
    
    # Data formats
    '.json': 'json',
    '.xml': 'xml',
    '.yaml': 'yaml',
    '.yml': 'yaml',
    
    # Images (OCR)
    '.jpg': 'image',
    '.jpeg': 'image',
    '.png': 'image',
    '.gif': 'image',
    '.bmp': 'image',
    '.tiff': 'image',
    '.webp': 'image',
    
    # Archives
    '.zip': 'archive',
    '.rar': 'archive',
    '.7z': 'archive',
    '.tar': 'archive',
    '.gz': 'archive',
    
    # Presentations
    '.pptx': 'powerpoint',
    '.ppt': 'powerpoint',
    
    # Email
    '.eml': 'email',
    '.msg': 'email',
}

# MIME type fallbacks
MIME_TYPE_MAP = {
    'application/pdf': 'pdf',
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document': 'word',
    'application/msword': 'word',
    'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': 'excel',
    'application/vnd.ms-excel': 'excel',
    'text/csv': 'csv',
    'application/json': 'json',
    'text/xml': 'xml',
    'application/xml': 'xml',
    'text/html': 'html',
    'text/plain': 'text',
    'text/markdown': 'markdown',
    'image/jpeg': 'image',
    'image/png': 'image',
    'application/zip': 'archive',
}


# =============================================================================
# DATA STRUCTURES
# =============================================================================

@dataclass
class ExtractedData:
    """Container for extracted data from any file"""
    source_file: str = ""
    file_type: str = ""
    extraction_method: str = ""
    
    # Core content
    raw_text: str = ""
    structured_data: Dict[str, Any] = field(default_factory=dict)
    tables: List[Dict[str, Any]] = field(default_factory=list)
    
    # Metadata
    metadata: Dict[str, str] = field(default_factory=dict)
    confidence_score: float = 0.0
    
    # Errors and warnings
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    
    # AI-enhanced extraction
    ai_summary: str = ""
    ai_extracted_entities: Dict[str, List[str]] = field(default_factory=dict)
    ai_structured_output: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'source_file': self.source_file,
            'file_type': self.file_type,
            'extraction_method': self.extraction_method,
            'raw_text': self.raw_text[:10000] if self.raw_text else "",
            'structured_data': self.structured_data,
            'tables': self.tables,
            'metadata': self.metadata,
            'confidence_score': self.confidence_score,
            'errors': self.errors,
            'warnings': self.warnings,
            'ai_summary': self.ai_summary,
            'ai_extracted_entities': self.ai_extracted_entities,
            'ai_structured_output': self.ai_structured_output,
        }


@dataclass
class MultiFileExtraction:
    """Container for data extracted from multiple files"""
    files: List[ExtractedData] = field(default_factory=list)
    combined_text: str = ""
    combined_structured_data: Dict[str, Any] = field(default_factory=dict)
    combined_tables: List[Dict[str, Any]] = field(default_factory=list)
    
    # AI-consolidated data
    consolidated_summary: str = ""
    consolidated_company_data: Dict[str, Any] = field(default_factory=dict)
    
    total_files: int = 0
    successful_extractions: int = 0
    failed_files: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'files': [f.to_dict() for f in self.files],
            'combined_text': self.combined_text[:20000] if self.combined_text else "",
            'combined_structured_data': self.combined_structured_data,
            'combined_tables': self.combined_tables,
            'consolidated_summary': self.consolidated_summary,
            'consolidated_company_data': self.consolidated_company_data,
            'total_files': self.total_files,
            'successful_extractions': self.successful_extractions,
            'failed_files': self.failed_files,
        }


# =============================================================================
# UNIVERSAL PARSER CLASS
# =============================================================================

class UniversalDocumentParser:
    """
    Universal parser that handles any document type with AI enhancement.
    
    Features:
    - Auto-detects file types from extension, content, or MIME type
    - Uses specialized parsers for each format
    - Falls back to AI extraction for unknown/messy formats
    - Consolidates data from multiple files
    - Structures unstructured data using LLM
    """
    
    def __init__(self, use_ai: bool = True, verbose: bool = True):
        self.use_ai = use_ai
        self.verbose = verbose
        self._janus = None
        
    def log(self, message: str, level: str = "INFO"):
        if self.verbose:
            emoji = {"INFO": "📄", "SUCCESS": "✅", "WARNING": "⚠️", "ERROR": "❌"}.get(level, "📌")
            print(f"  {emoji} [UniversalParser] {message}")
    
    @property
    def janus(self):
        """Lazy load Janus engine"""
        if self._janus is None and self.use_ai:
            try:
                from src.vision.janus_engine import get_janus_engine
                self._janus = get_janus_engine()
            except ImportError:
                self.log("Janus engine not available - AI features disabled", "WARNING")
        return self._janus
    
    # =========================================================================
    # MAIN PARSING METHODS
    # =========================================================================
    
    async def parse_file(self, file_path: Union[str, Path], file_bytes: Optional[bytes] = None) -> ExtractedData:
        """
        Parse a single file of any type.
        
        Args:
            file_path: Path to the file or filename for type detection
            file_bytes: Optional file content as bytes (for uploaded files)
            
        Returns:
            ExtractedData object with all extracted information
        """
        file_path = Path(file_path)
        result = ExtractedData(source_file=str(file_path))
        
        try:
            # Determine file type
            file_type = self._detect_file_type(file_path, file_bytes)
            result.file_type = file_type
            self.log(f"Processing {file_path.name} as {file_type}")
            
            # Read file content if not provided
            if file_bytes is None and file_path.exists():
                file_bytes = file_path.read_bytes()
            
            if file_bytes is None:
                result.errors.append(f"Could not read file: {file_path}")
                return result
            
            # Route to appropriate parser
            parser_method = self._get_parser_method(file_type)
            
            if parser_method:
                result = await parser_method(file_path, file_bytes, result)
                result.extraction_method = f"specialized_{file_type}"
            else:
                # Fallback to AI extraction for unknown types
                result = await self._parse_with_ai(file_bytes, result)
                result.extraction_method = "ai_fallback"
            
            # If we have raw text but no structured data, use AI to structure it
            if self.use_ai and result.raw_text and not result.structured_data:
                result = await self._enhance_with_ai(result)
            
            result.confidence_score = self._calculate_confidence(result)
            
        except Exception as e:
            result.errors.append(f"Parsing error: {str(e)}")
            self.log(f"Error parsing {file_path.name}: {e}", "ERROR")
        
        return result
    
    async def parse_multiple_files(
        self, 
        file_paths: List[Union[str, Path, Tuple[str, bytes]]]
    ) -> MultiFileExtraction:
        """
        Parse multiple files and consolidate the extracted data.
        
        Args:
            file_paths: List of file paths, or tuples of (filename, bytes)
            
        Returns:
            MultiFileExtraction with combined data from all files
        """
        result = MultiFileExtraction()
        result.total_files = len(file_paths)
        
        self.log(f"Processing {len(file_paths)} files...")
        
        # Parse all files
        for item in file_paths:
            try:
                if isinstance(item, tuple):
                    filename, file_bytes = item
                    extracted = await self.parse_file(filename, file_bytes)
                else:
                    extracted = await self.parse_file(item)
                
                if not extracted.errors:
                    result.files.append(extracted)
                    result.successful_extractions += 1
                else:
                    result.failed_files.append(str(item[0] if isinstance(item, tuple) else item))
                    result.files.append(extracted)  # Still include for partial data
                    
            except Exception as e:
                self.log(f"Failed to process file: {e}", "ERROR")
                result.failed_files.append(str(item[0] if isinstance(item, tuple) else item))
        
        # Combine extracted data
        result = self._combine_extractions(result)
        
        # AI consolidation if multiple files
        if self.use_ai and len(result.files) > 1:
            result = await self._ai_consolidate(result)
        
        self.log(f"Processed {result.successful_extractions}/{result.total_files} files successfully", 
                "SUCCESS" if result.successful_extractions == result.total_files else "WARNING")
        
        return result
    
    # =========================================================================
    # FILE TYPE DETECTION
    # =========================================================================
    
    def _detect_file_type(self, file_path: Path, file_bytes: Optional[bytes] = None) -> str:
        """Detect file type from extension, MIME type, or content analysis"""
        
        # Try extension first
        ext = file_path.suffix.lower()
        if ext in SUPPORTED_EXTENSIONS:
            return SUPPORTED_EXTENSIONS[ext]
        
        # Try MIME type
        mime_type, _ = mimetypes.guess_type(str(file_path))
        if mime_type and mime_type in MIME_TYPE_MAP:
            return MIME_TYPE_MAP[mime_type]
        
        # Content-based detection if bytes available
        if file_bytes:
            return self._detect_from_content(file_bytes)
        
        return 'unknown'
    
    def _detect_from_content(self, content: bytes) -> str:
        """Detect file type from content magic bytes or patterns"""
        
        # PDF
        if content[:4] == b'%PDF':
            return 'pdf'
        
        # ZIP/Office documents
        if content[:4] == b'PK\x03\x04':
            # Could be xlsx, docx, pptx, or zip
            try:
                with zipfile.ZipFile(io.BytesIO(content)) as zf:
                    names = zf.namelist()
                    if any('[Content_Types].xml' in n for n in names):
                        if any('xl/' in n for n in names):
                            return 'excel'
                        elif any('word/' in n for n in names):
                            return 'word'
                        elif any('ppt/' in n for n in names):
                            return 'powerpoint'
                    return 'archive'
            except:
                return 'archive'
        
        # Image formats
        if content[:3] == b'\xff\xd8\xff':
            return 'image'  # JPEG
        if content[:8] == b'\x89PNG\r\n\x1a\n':
            return 'image'  # PNG
        if content[:6] in (b'GIF87a', b'GIF89a'):
            return 'image'  # GIF
        
        # Try text-based detection
        try:
            text = content[:2000].decode('utf-8', errors='ignore')
            
            # JSON
            if text.strip().startswith(('{', '[')):
                try:
                    json.loads(content.decode('utf-8'))
                    return 'json'
                except:
                    pass
            
            # XML/HTML
            if text.strip().startswith('<?xml') or text.strip().startswith('<'):
                if '<html' in text.lower():
                    return 'html'
                return 'xml'
            
            # CSV (check for comma/tab patterns)
            lines = text.split('\n')[:5]
            if lines and all(',' in line or '\t' in line for line in lines if line.strip()):
                if '\t' in lines[0]:
                    return 'tsv'
                return 'csv'
            
            # Markdown
            if re.search(r'^#{1,6}\s', text, re.MULTILINE) or re.search(r'\*\*.+\*\*', text):
                return 'markdown'
            
            # Plain text
            return 'text'
            
        except:
            pass
        
        return 'unknown'
    
    def _get_parser_method(self, file_type: str):
        """Get the appropriate parser method for a file type"""
        parsers = {
            'markdown': self._parse_markdown,
            'text': self._parse_text,
            'pdf': self._parse_pdf,
            'word': self._parse_word,
            'excel': self._parse_excel,
            'csv': self._parse_csv,
            'tsv': self._parse_tsv,
            'json': self._parse_json,
            'xml': self._parse_xml,
            'yaml': self._parse_yaml,
            'html': self._parse_html,
            'image': self._parse_image,
            'archive': self._parse_archive,
            'powerpoint': self._parse_powerpoint,
            'rtf': self._parse_rtf,
            'email': self._parse_email,
        }
        return parsers.get(file_type)
    
    # =========================================================================
    # SPECIALIZED PARSERS
    # =========================================================================
    
    async def _parse_markdown(self, file_path: Path, content: bytes, result: ExtractedData) -> ExtractedData:
        """Parse Markdown files"""
        text = content.decode('utf-8', errors='ignore')
        result.raw_text = text
        
        # Extract sections
        sections = {}
        current_section = "header"
        section_content = []
        
        for line in text.split('\n'):
            header_match = re.match(r'^(#{1,6})\s+(.+)$', line)
            if header_match:
                if section_content:
                    sections[current_section] = '\n'.join(section_content).strip()
                current_section = header_match.group(2).strip()
                section_content = []
            else:
                section_content.append(line)
        
        if section_content:
            sections[current_section] = '\n'.join(section_content).strip()
        
        result.structured_data['sections'] = sections
        
        # Extract tables
        result.tables = self._extract_markdown_tables(text)
        
        # Extract metadata
        result.metadata = {
            'title': list(sections.keys())[0] if sections else '',
            'section_count': len(sections),
            'table_count': len(result.tables),
            'word_count': len(text.split()),
        }
        
        return result
    
    async def _parse_text(self, file_path: Path, content: bytes, result: ExtractedData) -> ExtractedData:
        """Parse plain text files"""
        text = content.decode('utf-8', errors='ignore')
        result.raw_text = text
        
        # Try to detect structure
        lines = text.split('\n')
        
        # Look for key-value patterns
        kv_pattern = re.compile(r'^([^:]+):\s*(.+)$')
        key_values = {}
        
        for line in lines:
            match = kv_pattern.match(line.strip())
            if match:
                key_values[match.group(1).strip()] = match.group(2).strip()
        
        if key_values:
            result.structured_data['key_values'] = key_values
        
        result.metadata = {
            'line_count': len(lines),
            'word_count': len(text.split()),
            'char_count': len(text),
        }
        
        return result
    
    async def _parse_pdf(self, file_path: Path, content: bytes, result: ExtractedData) -> ExtractedData:
        """Parse PDF files"""
        text = ""
        tables = []
        
        try:
            import fitz  # PyMuPDF
            
            doc = fitz.open(stream=content, filetype="pdf")
            
            for page_num, page in enumerate(doc):
                page_text = page.get_text()
                text += f"\n--- Page {page_num + 1} ---\n{page_text}"
                
                # Try to extract tables
                try:
                    page_tables = page.find_tables()
                    for table in page_tables:
                        table_data = table.extract()
                        if table_data and len(table_data) > 1:
                            # Convert to list of dicts using first row as headers
                            headers = [str(h).strip() for h in table_data[0]]
                            for row in table_data[1:]:
                                if any(cell for cell in row):
                                    row_dict = {headers[i]: str(row[i]).strip() 
                                              for i in range(min(len(headers), len(row)))}
                                    tables.append(row_dict)
                except:
                    pass
            
            doc.close()
            
            result.metadata = {
                'page_count': len(doc),
                'word_count': len(text.split()),
            }
            
        except ImportError:
            self.log("PyMuPDF not available, trying fallback", "WARNING")
            try:
                import PyPDF2
                reader = PyPDF2.PdfReader(io.BytesIO(content))
                for page in reader.pages:
                    text += page.extract_text() or ""
                result.metadata = {'page_count': len(reader.pages)}
            except ImportError:
                result.warnings.append("No PDF parser available")
                text = content.decode('utf-8', errors='ignore')[:5000]
        
        result.raw_text = text
        result.tables = tables
        
        return result
    
    async def _parse_word(self, file_path: Path, content: bytes, result: ExtractedData) -> ExtractedData:
        """Parse Word documents (.docx)"""
        text = ""
        tables = []
        
        try:
            from docx import Document
            
            doc = Document(io.BytesIO(content))
            
            # Extract paragraphs
            for para in doc.paragraphs:
                text += para.text + "\n"
            
            # Extract tables
            for table in doc.tables:
                headers = [cell.text.strip() for cell in table.rows[0].cells]
                for row in table.rows[1:]:
                    row_data = {headers[i]: row.cells[i].text.strip() 
                              for i in range(min(len(headers), len(row.cells)))}
                    tables.append(row_data)
            
            result.metadata = {
                'paragraph_count': len(doc.paragraphs),
                'table_count': len(doc.tables),
            }
            
        except ImportError:
            result.warnings.append("python-docx not available")
            # Try to extract text from ZIP structure
            try:
                with zipfile.ZipFile(io.BytesIO(content)) as zf:
                    if 'word/document.xml' in zf.namelist():
                        xml_content = zf.read('word/document.xml').decode('utf-8')
                        text = re.sub(r'<[^>]+>', ' ', xml_content)
            except:
                pass
        
        result.raw_text = text
        result.tables = tables
        
        return result
    
    async def _parse_excel(self, file_path: Path, content: bytes, result: ExtractedData) -> ExtractedData:
        """Parse Excel files"""
        all_text = []
        all_tables = []
        sheets_data = {}
        
        try:
            import pandas as pd
            
            excel_file = pd.ExcelFile(io.BytesIO(content))
            
            for sheet_name in excel_file.sheet_names:
                df = pd.read_excel(excel_file, sheet_name=sheet_name)
                
                # Store sheet data
                sheets_data[sheet_name] = df.to_dict('records')
                
                # Add to tables
                all_tables.extend(df.to_dict('records'))
                
                # Convert to text
                all_text.append(f"\n=== Sheet: {sheet_name} ===\n")
                all_text.append(df.to_string())
            
            result.metadata = {
                'sheet_count': len(excel_file.sheet_names),
                'sheet_names': excel_file.sheet_names,
                'total_rows': sum(len(sheets_data[s]) for s in sheets_data),
            }
            
        except ImportError:
            result.warnings.append("pandas not available for Excel parsing")
            try:
                import openpyxl
                wb = openpyxl.load_workbook(io.BytesIO(content))
                for sheet in wb.sheetnames:
                    ws = wb[sheet]
                    all_text.append(f"\n=== Sheet: {sheet} ===\n")
                    for row in ws.iter_rows(values_only=True):
                        all_text.append('\t'.join(str(c) if c else '' for c in row))
                result.metadata = {'sheet_count': len(wb.sheetnames)}
            except:
                result.errors.append("Could not parse Excel file")
        
        result.raw_text = '\n'.join(all_text)
        result.tables = all_tables
        result.structured_data['sheets'] = sheets_data
        
        return result
    
    async def _parse_csv(self, file_path: Path, content: bytes, result: ExtractedData) -> ExtractedData:
        """Parse CSV files"""
        import csv
        
        text = content.decode('utf-8', errors='ignore')
        result.raw_text = text
        
        try:
            # Detect delimiter
            sample = text[:2000]
            dialect = csv.Sniffer().sniff(sample)
            
            reader = csv.DictReader(io.StringIO(text), dialect=dialect)
            rows = list(reader)
            
            result.tables = rows
            result.structured_data['columns'] = reader.fieldnames
            result.metadata = {
                'row_count': len(rows),
                'column_count': len(reader.fieldnames) if reader.fieldnames else 0,
            }
            
        except Exception as e:
            result.warnings.append(f"CSV parsing issue: {e}")
            # Fallback to simple split
            lines = text.split('\n')
            if lines:
                headers = lines[0].split(',')
                for line in lines[1:]:
                    values = line.split(',')
                    if len(values) == len(headers):
                        result.tables.append(dict(zip(headers, values)))
        
        return result
    
    async def _parse_tsv(self, file_path: Path, content: bytes, result: ExtractedData) -> ExtractedData:
        """Parse TSV files"""
        text = content.decode('utf-8', errors='ignore')
        result.raw_text = text
        
        lines = text.split('\n')
        if lines:
            headers = lines[0].split('\t')
            for line in lines[1:]:
                values = line.split('\t')
                if len(values) == len(headers):
                    result.tables.append(dict(zip(headers, values)))
        
        result.metadata = {'row_count': len(result.tables)}
        
        return result
    
    async def _parse_json(self, file_path: Path, content: bytes, result: ExtractedData) -> ExtractedData:
        """Parse JSON files"""
        text = content.decode('utf-8', errors='ignore')
        result.raw_text = text
        
        try:
            data = json.loads(text)
            result.structured_data = data if isinstance(data, dict) else {'data': data}
            
            # If it's an array, treat as table
            if isinstance(data, list):
                result.tables = data
            
            result.metadata = {
                'type': type(data).__name__,
                'keys': list(data.keys()) if isinstance(data, dict) else None,
            }
            
        except json.JSONDecodeError as e:
            result.errors.append(f"JSON parsing error: {e}")
        
        return result
    
    async def _parse_xml(self, file_path: Path, content: bytes, result: ExtractedData) -> ExtractedData:
        """Parse XML files"""
        import xml.etree.ElementTree as ET
        
        text = content.decode('utf-8', errors='ignore')
        result.raw_text = text
        
        try:
            root = ET.fromstring(content)
            
            # Convert XML to dict
            def xml_to_dict(element):
                result_dict = {}
                for child in element:
                    child_data = xml_to_dict(child) if len(child) else child.text
                    if child.tag in result_dict:
                        if not isinstance(result_dict[child.tag], list):
                            result_dict[child.tag] = [result_dict[child.tag]]
                        result_dict[child.tag].append(child_data)
                    else:
                        result_dict[child.tag] = child_data
                return result_dict
            
            result.structured_data = xml_to_dict(root)
            result.metadata = {'root_tag': root.tag}
            
        except ET.ParseError as e:
            result.errors.append(f"XML parsing error: {e}")
        
        return result
    
    async def _parse_yaml(self, file_path: Path, content: bytes, result: ExtractedData) -> ExtractedData:
        """Parse YAML files"""
        text = content.decode('utf-8', errors='ignore')
        result.raw_text = text
        
        try:
            import yaml
            data = yaml.safe_load(text)
            result.structured_data = data if isinstance(data, dict) else {'data': data}
            
        except ImportError:
            result.warnings.append("PyYAML not available")
        except Exception as e:
            result.errors.append(f"YAML parsing error: {e}")
        
        return result
    
    async def _parse_html(self, file_path: Path, content: bytes, result: ExtractedData) -> ExtractedData:
        """Parse HTML files"""
        text = content.decode('utf-8', errors='ignore')
        
        try:
            from bs4 import BeautifulSoup
            
            soup = BeautifulSoup(text, 'html.parser')
            
            # Extract text
            result.raw_text = soup.get_text(separator='\n', strip=True)
            
            # Extract title
            title = soup.find('title')
            if title:
                result.metadata['title'] = title.get_text()
            
            # Extract tables
            for table in soup.find_all('table'):
                headers = [th.get_text(strip=True) for th in table.find_all('th')]
                for row in table.find_all('tr'):
                    cells = row.find_all(['td', 'th'])
                    if cells and len(cells) == len(headers):
                        row_data = {headers[i]: cells[i].get_text(strip=True) 
                                  for i in range(len(headers))}
                        result.tables.append(row_data)
            
            # Extract meta data
            for meta in soup.find_all('meta'):
                name = meta.get('name') or meta.get('property', '')
                content = meta.get('content', '')
                if name and content:
                    result.metadata[name] = content
                    
        except ImportError:
            result.warnings.append("BeautifulSoup not available")
            # Basic HTML text extraction
            result.raw_text = re.sub(r'<[^>]+>', ' ', text)
        
        return result
    
    async def _parse_image(self, file_path: Path, content: bytes, result: ExtractedData) -> ExtractedData:
        """Parse images using OCR"""
        result.metadata['image_size'] = len(content)
        
        # Try Janus for image understanding
        if self.use_ai and self.janus and self.janus.is_available():
            try:
                # Use Janus multimodal capabilities
                result.raw_text = await self._extract_text_from_image_with_ai(content)
                result.extraction_method = "janus_vision"
                return result
            except:
                pass
        
        # Fallback to Tesseract OCR
        try:
            from PIL import Image
            import pytesseract
            
            image = Image.open(io.BytesIO(content))
            result.raw_text = pytesseract.image_to_string(image)
            result.metadata['ocr_engine'] = 'tesseract'
            
        except ImportError:
            result.warnings.append("OCR libraries not available (PIL/pytesseract)")
        
        return result
    
    async def _extract_text_from_image_with_ai(self, image_bytes: bytes) -> str:
        """Use Janus vision to extract text/info from image"""
        if not self.janus:
            return ""
        
        # Encode image
        import base64
        image_b64 = base64.b64encode(image_bytes).decode('utf-8')
        
        prompt = """Analyze this image and extract ALL text and information visible.
If it's a document/chart/table, structure the content appropriately.
If it's a screenshot or data visualization, describe the key data points.

Extract and return:
1. All visible text
2. Any numbers, metrics, or data points
3. Table data if present (format as | col1 | col2 |)
4. Key information summary"""
        
        try:
            # Use Janus multimodal
            response = self.janus.generate_with_image(prompt, image_b64)
            return response or ""
        except:
            return ""
    
    async def _parse_archive(self, file_path: Path, content: bytes, result: ExtractedData) -> ExtractedData:
        """Parse archive files by extracting and processing all contents"""
        extracted_files = []
        
        try:
            with zipfile.ZipFile(io.BytesIO(content)) as zf:
                for name in zf.namelist():
                    if not name.endswith('/'):  # Skip directories
                        try:
                            file_content = zf.read(name)
                            extracted_files.append((name, file_content))
                        except:
                            result.warnings.append(f"Could not extract: {name}")
            
            # Process all extracted files
            if extracted_files:
                multi_result = await self.parse_multiple_files(extracted_files)
                
                result.raw_text = multi_result.combined_text
                result.structured_data = multi_result.combined_structured_data
                result.tables = multi_result.combined_tables
                result.metadata = {
                    'files_in_archive': len(extracted_files),
                    'files_processed': multi_result.successful_extractions,
                }
                
        except zipfile.BadZipFile:
            result.errors.append("Invalid archive file")
        
        return result
    
    async def _parse_powerpoint(self, file_path: Path, content: bytes, result: ExtractedData) -> ExtractedData:
        """Parse PowerPoint files"""
        text_parts = []
        
        try:
            from pptx import Presentation
            
            prs = Presentation(io.BytesIO(content))
            
            for slide_num, slide in enumerate(prs.slides, 1):
                text_parts.append(f"\n=== Slide {slide_num} ===")
                for shape in slide.shapes:
                    if hasattr(shape, "text"):
                        text_parts.append(shape.text)
            
            result.metadata = {'slide_count': len(prs.slides)}
            
        except ImportError:
            result.warnings.append("python-pptx not available")
            # Try extracting from ZIP
            try:
                with zipfile.ZipFile(io.BytesIO(content)) as zf:
                    for name in zf.namelist():
                        if 'slide' in name and name.endswith('.xml'):
                            xml_content = zf.read(name).decode('utf-8')
                            text = re.sub(r'<[^>]+>', ' ', xml_content)
                            text_parts.append(text)
            except:
                pass
        
        result.raw_text = '\n'.join(text_parts)
        
        return result
    
    async def _parse_rtf(self, file_path: Path, content: bytes, result: ExtractedData) -> ExtractedData:
        """Parse RTF files"""
        text = content.decode('utf-8', errors='ignore')
        
        # Basic RTF stripping
        text = re.sub(r'\\[a-z]+\d*\s?', '', text)
        text = re.sub(r'[{}]', '', text)
        
        result.raw_text = text
        
        return result
    
    async def _parse_email(self, file_path: Path, content: bytes, result: ExtractedData) -> ExtractedData:
        """Parse email files (.eml, .msg)"""
        import email
        from email import policy
        
        try:
            msg = email.message_from_bytes(content, policy=policy.default)
            
            result.metadata = {
                'from': msg.get('From', ''),
                'to': msg.get('To', ''),
                'subject': msg.get('Subject', ''),
                'date': msg.get('Date', ''),
            }
            
            # Get body
            if msg.is_multipart():
                for part in msg.walk():
                    if part.get_content_type() == 'text/plain':
                        result.raw_text += part.get_payload(decode=True).decode('utf-8', errors='ignore')
            else:
                result.raw_text = msg.get_payload(decode=True).decode('utf-8', errors='ignore')
                
        except Exception as e:
            result.errors.append(f"Email parsing error: {e}")
        
        return result
    
    # =========================================================================
    # AI ENHANCEMENT
    # =========================================================================
    
    async def _parse_with_ai(self, content: bytes, result: ExtractedData) -> ExtractedData:
        """Use AI to parse unknown/messy file formats"""
        
        # Try to decode as text
        try:
            text = content.decode('utf-8', errors='ignore')
        except:
            text = str(content[:5000])
        
        result.raw_text = text
        
        if self.use_ai and self.janus and self.janus.is_available():
            result = await self._enhance_with_ai(result)
        
        return result
    
    async def _enhance_with_ai(self, result: ExtractedData) -> ExtractedData:
        """Use AI to enhance extraction with structured understanding"""
        
        if not self.janus or not self.janus.is_available():
            return result
        
        text_sample = result.raw_text[:8000] if result.raw_text else ""
        
        if not text_sample:
            return result
        
        # Generate AI summary
        summary_prompt = f"""Analyze this document content and provide a concise summary:

{text_sample}

Provide a 2-3 sentence summary of the key information."""

        try:
            result.ai_summary = self.janus.generate_text(summary_prompt, max_tokens=300) or ""
        except:
            pass
        
        # Extract structured entities
        entity_prompt = f"""Extract key entities from this document:

{text_sample[:4000]}

Return a JSON object with these keys (include only what's found):
{{
  "company_names": [],
  "people_names": [],
  "locations": [],
  "dates": [],
  "financial_figures": [],
  "percentages": [],
  "products_services": [],
  "contact_info": []
}}

JSON:"""

        try:
            response = self.janus.generate_text(entity_prompt, temperature=0.1, max_tokens=800)
            if response:
                json_match = re.search(r'\{[^}]+\}', response, re.DOTALL)
                if json_match:
                    result.ai_extracted_entities = json.loads(json_match.group())
        except:
            pass
        
        # Structure unstructured data
        if not result.structured_data:
            structure_prompt = f"""Convert this unstructured content into a structured format:

{text_sample[:4000]}

Identify and organize:
- Company information (name, description, sector)
- Financial data (revenue, growth, metrics)
- Key highlights and achievements
- Contact/location information

Return as JSON:"""

            try:
                response = self.janus.generate_text(structure_prompt, temperature=0.1, max_tokens=1500)
                if response:
                    json_match = re.search(r'\{.*\}', response, re.DOTALL)
                    if json_match:
                        result.ai_structured_output = json.loads(json_match.group())
            except:
                pass
        
        return result
    
    async def _ai_consolidate(self, result: MultiFileExtraction) -> MultiFileExtraction:
        """Use AI to consolidate data from multiple files"""
        
        if not self.janus or not self.janus.is_available():
            return result
        
        # Combine summaries from all files
        file_summaries = []
        for f in result.files[:10]:  # Limit to 10 files for context
            if f.ai_summary:
                file_summaries.append(f"- {f.source_file}: {f.ai_summary}")
            elif f.raw_text:
                file_summaries.append(f"- {f.source_file}: {f.raw_text[:500]}...")
        
        if not file_summaries:
            return result
        
        consolidation_prompt = f"""Consolidate information from these multiple documents into a unified company profile:

{chr(10).join(file_summaries)}

Create a comprehensive summary that:
1. Identifies the company name and core business
2. Consolidates all financial information
3. Lists key products/services
4. Notes important achievements and metrics
5. Resolves any conflicting information

Return as JSON with keys: company_name, description, sector, financials, products_services, key_metrics, highlights"""

        try:
            response = self.janus.generate_text(consolidation_prompt, temperature=0.2, max_tokens=2000)
            if response:
                json_match = re.search(r'\{.*\}', response, re.DOTALL)
                if json_match:
                    result.consolidated_company_data = json.loads(json_match.group())
                    result.consolidated_summary = result.consolidated_company_data.get('description', '')
        except:
            pass
        
        return result
    
    # =========================================================================
    # HELPER METHODS
    # =========================================================================
    
    def _combine_extractions(self, result: MultiFileExtraction) -> MultiFileExtraction:
        """Combine data from multiple file extractions"""
        
        all_text = []
        all_tables = []
        combined_data = {}
        
        for f in result.files:
            if f.raw_text:
                all_text.append(f"=== {f.source_file} ===\n{f.raw_text}")
            
            all_tables.extend(f.tables)
            
            # Merge structured data
            for key, value in f.structured_data.items():
                if key not in combined_data:
                    combined_data[key] = value
                elif isinstance(value, list) and isinstance(combined_data[key], list):
                    combined_data[key].extend(value)
                elif isinstance(value, dict) and isinstance(combined_data[key], dict):
                    combined_data[key].update(value)
        
        result.combined_text = '\n\n'.join(all_text)
        result.combined_tables = all_tables
        result.combined_structured_data = combined_data
        
        return result
    
    def _calculate_confidence(self, result: ExtractedData) -> float:
        """Calculate confidence score for extraction quality"""
        score = 0.0
        
        if result.raw_text and len(result.raw_text) > 100:
            score += 0.3
        if result.structured_data:
            score += 0.2
        if result.tables:
            score += 0.2
        if result.ai_summary:
            score += 0.15
        if result.ai_extracted_entities:
            score += 0.15
        if not result.errors:
            score += 0.1
        
        return min(1.0, score)
    
    def _extract_markdown_tables(self, text: str) -> List[Dict[str, str]]:
        """Extract tables from Markdown text"""
        tables = []
        
        # Find table blocks
        table_pattern = re.compile(r'(\|[^\n]+\|\n)+')
        
        for match in table_pattern.finditer(text):
            table_text = match.group()
            lines = [l.strip() for l in table_text.split('\n') if l.strip()]
            
            if len(lines) < 2:
                continue
            
            # Parse headers
            headers = [h.strip() for h in lines[0].split('|') if h.strip()]
            
            # Parse rows (skip separator row)
            for line in lines[1:]:
                if '---' in line or not line.strip():
                    continue
                
                cells = [c.strip() for c in line.split('|') if c.strip() or '|' in line]
                if len(cells) == len(headers):
                    tables.append(dict(zip(headers, cells)))
        
        return tables


# =============================================================================
# CONVENIENCE FUNCTIONS
# =============================================================================

async def parse_uploaded_files(files: List[Tuple[str, bytes]], use_ai: bool = True) -> MultiFileExtraction:
    """
    Convenience function to parse multiple uploaded files.
    
    Args:
        files: List of (filename, bytes) tuples
        use_ai: Whether to use AI enhancement
        
    Returns:
        MultiFileExtraction with all extracted data
    """
    parser = UniversalDocumentParser(use_ai=use_ai)
    return await parser.parse_multiple_files(files)


async def parse_single_file(file_path: Union[str, Path], file_bytes: Optional[bytes] = None, 
                           use_ai: bool = True) -> ExtractedData:
    """
    Convenience function to parse a single file.
    """
    parser = UniversalDocumentParser(use_ai=use_ai)
    return await parser.parse_file(file_path, file_bytes)


# =============================================================================
# TEST
# =============================================================================

if __name__ == "__main__":
    import asyncio
    
    async def test():
        parser = UniversalDocumentParser(use_ai=False, verbose=True)
        
        # Test with sample files if they exist
        test_dir = Path(__file__).parent.parent.parent / "Company Data"
        
        if test_dir.exists():
            files = list(test_dir.rglob("*.md"))[:2]
            if files:
                result = await parser.parse_multiple_files([str(f) for f in files])
                print(f"\n📊 Processed {result.successful_extractions}/{result.total_files} files")
                print(f"📝 Combined text length: {len(result.combined_text)} chars")
                print(f"📋 Tables found: {len(result.combined_tables)}")
    
    asyncio.run(test())
