import pdfplumber
import json
import re
import fitz  # PyMuPDF for image/chart extraction
from typing import List, Dict, Any


class PDFParser:
    def __init__(self):
        self.current_section = None
        self.current_subsection = None
        self.section_hierarchy = []

    def extract_content_from_pdf(self, pdf_path: str) -> Dict[str, Any]:
        """
        Extract structured content from PDF file
        """
        structured_content = {"pages": []}

        try:
            with pdfplumber.open(pdf_path) as pdf:
                for page_num, page in enumerate(pdf.pages, 1):
                    page_content = self._process_page(page, page_num, pdf_path)
                    structured_content["pages"].append(page_content)
        except Exception as e:
            raise Exception(f"Error processing PDF: {e}")

        return structured_content

    def _process_page(self, page, page_num: int, pdf_path: str) -> Dict[str, Any]:
        """
        Process individual page content
        """
        page_content = {
            "page_number": page_num,
            "content": []
        }

        # Extract text and tables
        text = page.extract_text()
        tables = page.extract_tables()

        if text:
            self._process_text_content(text, page_content)

        if tables:
            self._process_tables(tables, page_content)

        # Extract charts/images
        self._process_charts(pdf_path, page_num, page_content)

        return page_content

    def _process_text_content(self, text: str, page_content: Dict[str, Any]):
        """
        Process text content and identify sections/paragraphs
        """
        lines = text.split('\n')

        for line in lines:
            line = line.strip()
            if not line:
                continue

            # Check for section headers
            section_match = self._identify_section(line)
            if section_match:
                self._update_section_hierarchy(section_match, line)
                continue

            # Check for subsection headers
            subsection_match = self._identify_subsection(line)
            if subsection_match:
                self.current_subsection = line
                continue

            # Regular paragraph content
            if line and len(line) > 10:
                paragraph = {
                    "type": "paragraph",
                    "section": self.current_section,
                    "sub_section": self.current_subsection,
                    "text": line
                }
                page_content["content"].append(paragraph)

    def _identify_section(self, text: str) -> bool:
        """
        Identify if text is a section header
        """
        section_patterns = [
            r'^[A-Z][A-Z\s]+$',
            r'^\d+\.\s+[A-Z]',
            r'^[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*:$'
        ]

        for pattern in section_patterns:
            if re.match(pattern, text):
                return True
        return False

    def _identify_subsection(self, text: str) -> bool:
        """
        Identify if text is a subsection header
        """
        subsection_patterns = [
            r'^\d+\.\d+\.',
            r'^[a-z]\)',
            r'^\-[A-Z]'
        ]

        for pattern in subsection_patterns:
            if re.match(pattern, text):
                return True
        return False

    def _update_section_hierarchy(self, is_section: bool, text: str):
        """
        Update current section hierarchy
        """
        if is_section:
            self.current_section = text
            self.current_subsection = None
            self.section_hierarchy.append(text)

    def _process_tables(self, tables: List, page_content: Dict[str, Any]):
        """
        Process tables found in the page
        """
        for table in tables:
            if table and any(any(cell for cell in row) for row in table):
                table_data = {
                    "type": "table",
                    "section": self.current_section,
                    "sub_section": self.current_subsection,
                    "table_data": table
                }
                page_content["content"].append(table_data)

    def _process_charts(self, pdf_path: str, page_num: int, page_content: Dict[str, Any]):
        """
        Extract images from the PDF page and treat them as charts
        """
        doc = fitz.open(pdf_path)
        page = doc[page_num - 1]
        images = page.get_images(full=True)

        for idx, _ in enumerate(images, start=1):
            chart_data = {
                "type": "chart",
                "section": self.current_section,
                "sub_section": self.current_subsection,
                "description": "Embedded image detected - possible chart",
                "image_index": idx
            }
            page_content["content"].append(chart_data)

        doc.close()

    def save_to_json(self, data: Dict[str, Any], output_path: str):
        """
        Save extracted content to JSON file
        """
        try:
            with open(output_path, 'w', encoding='utf-8') as json_file:
                json.dump(data, json_file, indent=2, ensure_ascii=False)
        except Exception as e:
            raise Exception(f"Error saving JSON: {e}")
