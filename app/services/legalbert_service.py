from sentence_transformers import SentenceTransformer
import chromadb
from typing import List, Dict
import os
from app.core.config import get_settings

config = get_settings()

class LegalBERTService:
    """
    LegalBERT-powered semantic search librarian
    Finds relevant legal precedents, acts, and case laws
    """

    def __init__(self, persist_directory: str = None):
        print("🔧 Initializing LegalBERT Librarian...")

        # Use config path if not provided
        if persist_directory is None:
            persist_directory = config.VECTOR_STORE_PATH

        # Ensure directory exists
        os.makedirs(persist_directory, exist_ok=True)

        # 🔥 Faster embedding model (no logic change, only speed improvement)
        self.model = SentenceTransformer(
            "all-MiniLM-L6-v2",
            device="cpu"
        )

        # Initialize ChromaDB with PERSISTENT CLIENT
        self.client = chromadb.PersistentClient(path=persist_directory)

        # Create collections for each legal domain
        self.collections = {
            "consumer": self._get_or_create_collection("consumer_disputes"),
            "employment": self._get_or_create_collection("employment_labour"),
            "tenancy": self._get_or_create_collection("tenancy_rent"),
            "check_bounce": self._get_or_create_collection("check_bounce"),
            "family": self._get_or_create_collection("family_maintenance"),
            "general": self._get_or_create_collection("general_indian_law")
        }

        print("✅ LegalBERT Librarian ready!")

    def _get_or_create_collection(self, name: str):
        """Get existing collection or create new one"""
        try:
            return self.client.get_collection(name)
        except:
            return self.client.create_collection(
                name=name,
                metadata={"hnsw:space": "cosine"}  # Cosine similarity
            )

    def search_relevant_laws(
        self,
        query: str,
        domain: str = "general",
        top_k: int = 5
    ) -> List[Dict]:
        """
        Search for relevant legal precedents
        """

        # Faster + normalized query embedding
        query_embedding = self.model.encode(
            query,
            normalize_embeddings=True
        ).tolist()

        # Search in domain-specific collection
        collection = self.collections.get(domain, self.collections["general"])

        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            include=["documents", "metadatas", "distances"]
        )

        # Format results
        formatted_results = []
        if results and results["documents"] and results["documents"][0]:
            for i, doc in enumerate(results["documents"][0]):
                formatted_results.append({
                    "content": doc,
                    "metadata": results["metadatas"][0][i] if results["metadatas"] else {},
                    "relevance_score": 1 - results["distances"][0][i],
                    "source": results["metadatas"][0][i].get("source", "Unknown") if results["metadatas"] else "Unknown"
                })

        return formatted_results

    def search_similar_cases(
        self,
        case_description: str,
        domain: str,
        top_k: int = 3
    ) -> List[Dict]:
        """
        Find similar past cases for precedent analysis
        """
        return self.search_relevant_laws(case_description, domain, top_k)

    def get_applicable_acts(
        self,
        dispute_type: str,
        keywords: List[str] = None
    ) -> List[Dict]:
        """
        Get applicable acts and sections for dispute type
        """
        act_mappings = {
            "consumer": "Consumer Protection Act 2019",
            "employment": "Industrial Disputes Act Labour Codes",
            "tenancy": "Rent Control Act",
            "check_bounce": "Negotiable Instruments Act Section 138",
            "family": "Section 125 CrPC Hindu Marriage Act"
        }

        query = act_mappings.get(dispute_type, dispute_type)
        if keywords:
            query += " " + " ".join(keywords)

        return self.search_relevant_laws(query, dispute_type, top_k=3)

    def add_document(
        self,
        domain: str,
        document: str,
        metadata: Dict,
        doc_id: str = None
    ):
        """
        Add a document to the vector store
        Used during dataset ingestion
        """
        collection = self.collections.get(domain, self.collections["general"])

        # Faster + normalized embedding
        embedding = self.model.encode(
            document,
            normalize_embeddings=True
        ).tolist()

        collection.add(
            embeddings=[embedding],
            documents=[document],
            metadatas=[metadata],
            ids=[doc_id or f"{domain}_{collection.count() + 1}"]
        )

    def batch_add_documents(
        self,
        domain: str,
        documents: List[str],
        metadatas: List[Dict],
        ids: List[str] = None
    ):
        """
        Batch add documents (much faster for large datasets)
        """
        collection = self.collections.get(domain, self.collections["general"])

        print(f"🔄 Generating embeddings for {len(documents)} documents...")

        embeddings = self.model.encode(
            documents,
            batch_size=64,
            show_progress_bar=True,
            normalize_embeddings=True
        ).tolist()

        print(f"💾 Adding to {domain} collection...")
        collection.add(
            embeddings=embeddings,
            documents=documents,
            metadatas=metadatas,
            ids=ids or [f"{domain}_{i}" for i in range(len(documents))]
        )

        print(f"✅ Added {len(documents)} documents to {domain}")

    def get_collection_stats(self, domain: str = None) -> Dict:
        """Get statistics about collections"""
        if domain:
            collection = self.collections.get(domain)
            return {
                "domain": domain,
                "count": collection.count() if collection else 0
            }
        else:
            return {
                domain: coll.count()
                for domain, coll in self.collections.items()
            }

# Singleton instance
legalbert_service = LegalBERTService()
