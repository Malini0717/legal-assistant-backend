"""
Smart Dataset Ingestion Script
- Auto-classifies legal documents into domains
- Loads ALL files from app/data/datasets/ (no subfolders needed!)
- Uses keyword matching to determine legal domain

Supported formats: JSON, JSONL, CSV, TXT
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.legalbert_service import legalbert_service
import json
import pandas as pd
from pathlib import Path
from tqdm import tqdm
import re

# PDF libraries
try:
    import pdfplumber
    PDF_SUPPORT = True
except ImportError:
    PDF_SUPPORT = False
    print("⚠️  PDF support not available. Install with: pip install pdfplumber")

class SmartDatasetIngester:
    def __init__(self):
        self.legalbert = legalbert_service
        self.datasets_dir = Path("app/data/datasets")
        
        # Domain classification keywords
        self.domain_keywords = {
            "consumer": [
                "consumer", "defect", "warranty", "product", "service", "refund",
                "consumer protection act", "unfair trade", "compensation", "deficiency",
                "grahak", "सामान", "वस्तु", "सेवा"
            ],
            "employment": [
                "employment", "labour", "labor", "salary", "wages", "termination",
                "dismissal", "industrial dispute", "workman", "employer", "employee",
                "retrenchment", "unfair labor practice", "श्रम", "मजदूर", "वेतन"
            ],
            "tenancy": [
                "tenant", "landlord", "rent", "lease", "eviction", "deposit",
                "security deposit", "rental agreement", "rent control", "possession",
                "किराया", "मकान मालिक", "किरायेदार"
            ],
            "check_bounce": [
                "cheque", "check", "dishonour", "dishonor", "bounced", "section 138",
                "negotiable instruments act", "drawer", "drawee", "payee",
                "चेक", "बाउंस"
            ],
            "family": [
                "maintenance", "alimony", "divorce", "custody", "section 125",
                "hindu marriage act", "matrimonial", "husband", "wife", "child custody",
                "guardianship", "तलाक", "गुजारा भत्ता", "भरण-पोषण"
            ]
        }
    
    def classify_text(self, text: str) -> str:
        """
        Auto-classify text into legal domain based on keywords
        
        Returns: domain name (consumer/employment/tenancy/check_bounce/family/general)
        """
        text_lower = text.lower()
        
        # Count keyword matches for each domain
        domain_scores = {}
        for domain, keywords in self.domain_keywords.items():
            score = sum(1 for keyword in keywords if keyword in text_lower)
            domain_scores[domain] = score
        
        # Get domain with highest score
        if max(domain_scores.values()) > 0:
            return max(domain_scores, key=domain_scores.get)
        else:
            return "general"  # Default if no keywords match
    
    def ingest_all_datasets(self):
        """Ingest all datasets from app/data/datasets/ with auto-classification"""
        print("🚀 Starting smart dataset ingestion...")
        print("📂 Scanning app/data/datasets/ for files...")
        
        # Get all files directly from datasets folder
        files = list(self.datasets_dir.glob("*"))
        files = [f for f in files if f.is_file()]  # Only files, not folders
        
        if not files:
            print("\n⚠️  No files found in app/data/datasets/")
            print("Place your dataset files (JSON/CSV/TXT/JSONL) directly in app/data/datasets/")
            return
        
        print(f"Found {len(files)} files to process\n")
        
        # Statistics
        total_docs = 0
        domain_counts = {
            "consumer": 0,
            "employment": 0,
            "tenancy": 0,
            "check_bounce": 0,
            "family": 0,
            "general": 0
        }
        
        # Process each file
        for file_path in files:
            print(f"📄 Processing {file_path.name}...")
            
            try:
                if file_path.suffix == '.json':
                    docs_added, domains = self.ingest_json(file_path)
                elif file_path.suffix == '.jsonl':
                    docs_added, domains = self.ingest_jsonl(file_path)
                elif file_path.suffix == '.csv':
                    docs_added, domains = self.ingest_csv(file_path)
                elif file_path.suffix == '.txt':
                    docs_added, domains = self.ingest_txt(file_path)
                elif file_path.suffix == '.pdf':
                    if PDF_SUPPORT:
                        docs_added, domains = self.ingest_pdf(file_path)
                    else:
                        print(f"   ⚠️  PDF support not installed. Run: pip install pdfplumber")
                        continue
                else:
                    print(f"   ⚠️  Unsupported format: {file_path.suffix}")
                    continue
                
                total_docs += docs_added
                for domain, count in domains.items():
                    domain_counts[domain] += count
                
                print(f"   ✅ Added {docs_added} documents")
                
            except Exception as e:
                print(f"   ❌ Error processing {file_path.name}: {e}")
        
        print("\n" + "="*60)
        print("✅ Dataset ingestion complete!")
        print("="*60)
        print(f"\n📊 Classification Summary:")
        for domain, count in domain_counts.items():
            if count > 0:
                print(f"   {domain:15} : {count:4} documents")
        print(f"\n   {'TOTAL':15} : {total_docs:4} documents")
        
        self.print_stats()
    
    def ingest_json(self, file_path: Path) -> tuple:
        """Ingest JSON file with auto-classification"""
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        domain_counts = {}
        
        if isinstance(data, list):
            for i, item in enumerate(data):
                if isinstance(item, dict):
                    # Try multiple fields for text
                    text = (item.get('text') or 
                           item.get('content') or 
                           item.get('description') or
                           item.get('case_text') or
                           item.get('judgment') or
                           item.get('facts') or
                           str(item))
                    
                    # Auto-classify
                    domain = self.classify_text(text)
                    
                    metadata = {
                        "source": file_path.name,
                        "domain": domain,
                        "index": i,
                        **{k: v for k, v in item.items() 
                           if k not in ['text', 'content', 'description'] 
                           and isinstance(v, (str, int, float, bool))}
                    }
                    
                    # Add to appropriate domain collection
                    doc_id = f"{domain}_{file_path.stem}_{i}"
                    self.legalbert.add_document(domain, text, metadata, doc_id)
                    
                    # Track counts
                    domain_counts[domain] = domain_counts.get(domain, 0) + 1
        
        return sum(domain_counts.values()), domain_counts
    
    def ingest_jsonl(self, file_path: Path) -> tuple:
        """Ingest JSONL file with auto-classification"""
        domain_counts = {}
        
        with open(file_path, 'r', encoding='utf-8') as f:
            for i, line in enumerate(f):
                try:
                    item = json.loads(line)
                    
                    text = (item.get('text') or 
                           item.get('content') or 
                           item.get('description') or
                           str(item))
                    
                    # Auto-classify
                    domain = self.classify_text(text)
                    
                    metadata = {
                        "source": file_path.name,
                        "domain": domain,
                        "line": i,
                        **{k: v for k, v in item.items() 
                           if k not in ['text', 'content'] 
                           and isinstance(v, (str, int, float, bool))}
                    }
                    
                    doc_id = f"{domain}_{file_path.stem}_{i}"
                    self.legalbert.add_document(domain, text, metadata, doc_id)
                    
                    domain_counts[domain] = domain_counts.get(domain, 0) + 1
                    
                except json.JSONDecodeError:
                    print(f"   ⚠️  Skipping invalid JSON at line {i}")
                    continue
        
        return sum(domain_counts.values()), domain_counts
    
    def ingest_csv(self, file_path: Path) -> tuple:
        """Ingest CSV file with auto-classification"""
        df = pd.read_csv(file_path)
        domain_counts = {}
        
        # Try to find text column
        text_columns = ['text', 'content', 'description', 'case', 'judgment', 
                       'case_text', 'facts', 'summary']
        text_col = next((col for col in text_columns if col in df.columns), None)
        
        if text_col is None:
            # Use first column as fallback
            text_col = df.columns[0]
            print(f"   ℹ️  Using column '{text_col}' as text field")
        
        for i, row in df.iterrows():
            text = str(row[text_col])
            
            if len(text) < 20:  # Skip very short entries
                continue
            
            # Auto-classify
            domain = self.classify_text(text)
            
            metadata = {
                "source": file_path.name,
                "domain": domain,
                "row": int(i),
                **{k: str(v) for k, v in row.items() 
                   if k != text_col and pd.notna(v)}
            }
            
            doc_id = f"{domain}_{file_path.stem}_{i}"
            self.legalbert.add_document(domain, text, metadata, doc_id)
            
            domain_counts[domain] = domain_counts.get(domain, 0) + 1
        
        return sum(domain_counts.values()), domain_counts
    
    def ingest_txt(self, file_path: Path) -> tuple:
        """Ingest plain text file with auto-classification"""
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        domain_counts = {}
        
        # Split by double newlines (paragraphs) or single if no doubles
        if '\n\n' in content:
            chunks = [p.strip() for p in content.split('\n\n') if p.strip()]
        else:
            chunks = [p.strip() for p in content.split('\n') if p.strip()]
        
        for i, chunk in enumerate(chunks):
            if len(chunk) < 50:  # Skip very short chunks
                continue
            
            # Auto-classify
            domain = self.classify_text(chunk)
            
            metadata = {
                "source": file_path.name,
                "domain": domain,
                "chunk": i
            }
            
            doc_id = f"{domain}_{file_path.stem}_{i}"
            self.legalbert.add_document(domain, chunk, metadata, doc_id)
            
            domain_counts[domain] = domain_counts.get(domain, 0) + 1
        
        return sum(domain_counts.values()), domain_counts
    
    def ingest_pdf(self, file_path: Path) -> tuple:
        """Ingest PDF file with auto-classification"""
        domain_counts = {}
        
        try:
            with pdfplumber.open(file_path) as pdf:
                print(f"   📖 Reading {len(pdf.pages)} pages...")
                
                # Extract text from all pages
                full_text = ""
                for page_num, page in enumerate(pdf.pages):
                    page_text = page.extract_text()
                    if page_text:
                        full_text += page_text + "\n\n"
                
                # Split into chunks (by page or paragraph)
                chunks = full_text.split('\n\n')
                chunks = [c.strip() for c in chunks if len(c.strip()) > 100]
                
                if not chunks:
                    print(f"   ⚠️  No text extracted from PDF")
                    return 0, {}
                
                # Process each chunk
                for i, chunk in enumerate(chunks):
                    # Auto-classify
                    domain = self.classify_text(chunk)
                    
                    metadata = {
                        "source": file_path.name,
                        "domain": domain,
                        "chunk": i,
                        "type": "pdf"
                    }
                    
                    doc_id = f"{domain}_{file_path.stem}_{i}"
                    self.legalbert.add_document(domain, chunk, metadata, doc_id)
                    
                    domain_counts[domain] = domain_counts.get(domain, 0) + 1
        
        except Exception as e:
            print(f"   ❌ Error reading PDF: {e}")
            return 0, {}
        
        return sum(domain_counts.values()), domain_counts
    
    def print_stats(self):
        """Print collection statistics"""
        print("\n📊 Vector Database Statistics:")
        stats = self.legalbert.get_collection_stats()
        
        total = 0
        for domain, count in stats.items():
            print(f"   {domain:15} : {count:4} documents")
            total += count
        
        print(f"\n   {'TOTAL':15} : {total:4} documents indexed")

def main():
    """
    SIMPLE USAGE:
    
    1. Place ALL your dataset files in app/data/datasets/:
       app/data/datasets/
       ├── consumer_cases.json
       ├── employment_data.csv
       ├── rent_disputes.jsonl
       ├── legal_docs.txt
       └── any_other_file.json
    
    2. Run this script:
       python scripts/ingest_datasets.py
    
    3. The script will:
       - Read each file
       - Auto-classify documents into domains
       - Generate embeddings
       - Store in vector database
    
    4. Your backend is ready with legal knowledge!
    """
    
    print("="*60)
    print("  LEGAL STRATEGIST AI - SMART DATASET INGESTION")
    print("="*60)
    print()
    
    ingester = SmartDatasetIngester()
    
    # Check if datasets folder exists
    if not ingester.datasets_dir.exists():
        print(f"❌ Error: {ingester.datasets_dir} not found!")
        print("\nCreating app/data/datasets/ folder...")
        ingester.datasets_dir.mkdir(parents=True, exist_ok=True)
        print("✅ Folder created!")
        print("\n📝 Next steps:")
        print("   1. Place your dataset files in app/data/datasets/")
        print("   2. Run this script again: python scripts/ingest_datasets.py")
        return
    
    # Check if folder has files
    files = list(ingester.datasets_dir.glob("*"))
    files = [f for f in files if f.is_file()]
    
    if not files:
        print(f"⚠️  No files found in {ingester.datasets_dir}")
        print("\n📝 Instructions:")
        print("   1. Place your dataset files directly in app/data/datasets/")
        print("   2. Supported formats: .json, .jsonl, .csv, .txt")
        print("   3. No need to organize into subfolders!")
        print("   4. The script will auto-classify each document")
        print("\nExample:")
        print("   app/data/datasets/")
        print("   ├── my_legal_data.json")
        print("   ├── cases.csv")
        print("   └── judgments.txt")
        return
    
    print(f"📁 Found {len(files)} files in {ingester.datasets_dir}")
    print("🤖 Auto-classification enabled - no manual sorting needed!\n")
    
    # Confirm before proceeding
    print("Ready to ingest datasets? This may take a few minutes.")
    response = input("Continue? (y/n): ").lower().strip()
    
    if response != 'y':
        print("❌ Ingestion cancelled")
        return
    
    print()
    ingester.ingest_all_datasets()
    
    print("\n✅ Ready to serve legal queries with precision!")
    print("\nYou can now start the server:")
    print("   uvicorn app.main:app --reload")

if __name__ == "__main__":
    main()