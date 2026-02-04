import os
import json
import faiss
import numpy as np
import pdfplumber
from sentence_transformers import SentenceTransformer
from typing import List, Dict

class RAGService:
    def __init__(self, data_dir: str = "data2"):
        self.data_dir = data_dir
        self.encoder = SentenceTransformer('all-MiniLM-L6-v2')
        self.index = None
        self.documents = []
        self.cache_dir = "cache"
        self.index_path = os.path.join(self.cache_dir, "index_cache.faiss")
        self.docs_path = os.path.join(self.cache_dir, "documents_cache.json")
        
        if not os.path.exists(self.cache_dir):
            os.makedirs(self.cache_dir)
            
        if self._load_cache_from_disk():
            print("Loaded RAG index and documents from cache.")
        else:
            self._load_data()
            self._build_index()
            self._save_cache()

    def _save_cache(self):
        """Saves documents and FAISS index to disk."""
        print("Saving cache to disk...")
        try:
            # Save documents
            with open(self.docs_path, 'w', encoding='utf-8') as f:
                json.dump(self.documents, f, ensure_ascii=False, indent=2)
            
            # Save FAISS index
            if self.index:
                faiss.write_index(self.index, self.index_path)
            print("Cache saved successfully.")
        except Exception as e:
            print(f"Error saving cache: {e}")

    def _load_cache_from_disk(self) -> bool:
        """Attempts to load documents and FAISS index from disk."""
        if not os.path.exists(self.index_path) or not os.path.exists(self.docs_path):
            return False
        
        print("Loading cache from disk...")
        try:
            # Load documents
            with open(self.docs_path, 'r', encoding='utf-8') as f:
                self.documents = json.load(f)
            
            # Load FAISS index
            self.index = faiss.read_index(self.index_path)
            
            print(f"Loaded {len(self.documents)} documents and index with {self.index.ntotal} vectors.")
            return True
        except Exception as e:
            print(f"Error loading cache: {e}")
            return False

    def _load_data(self):
        """Loads data from JSON and PDF files in the data directory."""
        print(f"Loading data from {self.data_dir}...")
        
        # Load IPC JSON
        ipc_path = os.path.join(self.data_dir, "ipc.json")
        if os.path.exists(ipc_path):
            try:
                with open(ipc_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    # Assuming typical IPC JSON structure where sections are items
                    # Adjust parsing based on actual structure if needed
                    # If it's a list:
                    if isinstance(data, list):
                        for item in data:
                            self._add_document(item)
                    # If it's a dict:
                    elif isinstance(data, dict):
                         # Try to find a list value or iterate keys
                         for key, value in data.items():
                             self._add_document(value)
            except Exception as e:
                print(f"Error loading IPC JSON: {e}")

        # Load IC PDF
        pdf_path = os.path.join(self.data_dir, "ic.pdf")
        if os.path.exists(pdf_path):
            try:
                with pdfplumber.open(pdf_path) as pdf:
                    for i, page in enumerate(pdf.pages):
                        text = page.extract_text()
                        if text:
                            # Chunking PDF text by paragraphs or length could be better
                            # For now, treat each page as a document
                            doc = {
                                "source": "ic.pdf",
                                "page": i + 1,
                                "text": text,
                                "section": f"Page {i+1}"
                            }
                            self.documents.append(doc)
            except Exception as e:
                print(f"Error loading PDF: {e}")
                
        # Load BNS JSON if exists
        bns_path = os.path.join(self.data_dir, "bns.json")
        if os.path.exists(bns_path):
            try:
                 with open(bns_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    if isinstance(data, list):
                        for item in data:
                            self._add_document(item)
            except Exception as e:
                print(f"Error loading BNS JSON: {e}")

        print(f"Loaded {len(self.documents)} documents.")

    def _add_document(self, item):
        """Helper to standardize document format and ensure section numbers are in the text."""
        text_content = ""
        section_id = ""
        section_title = ""
        
        if isinstance(item, dict):
            # Extract section number and title for explicit prefixing
            section_id = str(item.get("Section", item.get("section", "")))
            section_title = str(item.get("section_title", item.get("title", "")))
            
            # Build a rich text content that includes the section number
            text_parts = []
            if section_id:
                text_parts.append(f"Section {section_id}")
            if section_title:
                text_parts.append(section_title)
            
            # Add other relevant fields
            for k, v in item.items():
                if k.lower() not in ["section", "section_title", "title"] and isinstance(v, str):
                    text_parts.append(v)
            
            text_content = ": ".join(text_parts[:2]) + "\n" + "\n".join(text_parts[2:])
            section_name = f"Section {section_id}: {section_title}" if section_id and section_title else (section_title or f"Section {section_id}" or "Unknown")
            
            if text_content.strip():
                self.documents.append({
                    "text": text_content,
                    "section": section_name,
                    "metadata": item
                })
        elif isinstance(item, str):
             self.documents.append({
                "text": item,
                "section": "Raw Text",
                "metadata": {}
            })

    def _build_index(self):
        """Encodes documents and builds the FAISS index."""
        if not self.documents:
            print("No documents to index.")
            return

        print("Encoding documents...")
        texts = [doc['text'] for doc in self.documents]
        embeddings = self.encoder.encode(texts)
        
        dimension = embeddings.shape[1]
        self.index = faiss.IndexFlatL2(dimension)
        self.index.add(np.array(embeddings).astype('float32'))
        print(f"Index built with {self.index.ntotal} vectors.")

    def retrieve(self, query: str, k: int = 3) -> List[Dict]:
        """Retrieves top k relevant documents for the query."""
        if not self.index or not self.documents:
            return []

        query_vector = self.encoder.encode([query])
        distances, indices = self.index.search(np.array(query_vector).astype('float32'), k)
        
        results = []
        for i in range(k):
            idx = indices[0][i]
            if idx != -1 and idx < len(self.documents):
                results.append(self.documents[idx])
        
        return results

# Singleton instance
rag_service = RAGService()
