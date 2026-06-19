# src/nlp/extractor.py
import os
import pdfplumber

class PolicyExtractor:
    """Handles deterministic text extraction from the raw PDF compliance document."""
    def __init__(self, pdf_path: str):
        self.pdf_path = pdf_path
        if not os.path.exists(pdf_path):
            raise FileNotFoundError(f"Target compliance PDF not found at: {pdf_path}")

    def extract_clean_text(self) -> str:
        """Extracts text page-by-page, removing extraneous trailing whitespace."""
        extracted_pages = []
        with pdfplumber.open(self.pdf_path) as pdf:
            for page_num, page in enumerate(pdf.pages, start=1):
                text = page.extract_text()
                if text:
                    cleaned_text = "\n".join(line.strip() for line in text.split("\n") if line.strip())
                    extracted_pages.append(f"--- PAGE {page_num} ---\n{cleaned_text}")
        
        return "\n\n".join(extracted_pages)

if __name__ == "__main__":
    # Quick standalone validation
    extractor = PolicyExtractor("compliance_policy.pdf")
    raw_text = extractor.extract_clean_text()
    print(f"Extracted {len(raw_text)} characters from the policy manual.")