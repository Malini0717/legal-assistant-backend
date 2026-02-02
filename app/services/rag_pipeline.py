"""
FIXED RAG Pipeline - Properly retrieves legal precedents and formats context for LLM
Copy this to: app/services/rag_pipeline.py
"""

from app.services.legalbert_service import legalbert_service
from typing import Dict, List
import json

class RAGPipeline:
    """
    Retrieval-Augmented Generation Pipeline
    Combines LegalBERT (retrieval) + LLM (generation)
    """
    
    def __init__(self):
        self.legalbert = legalbert_service
        print("✅ RAG Pipeline initialized")
    
    async def query(self, user_query: str, domain: str = None, top_k: int = 10) -> Dict:
        """
        Main RAG pipeline:
        1. Use LegalBERT to retrieve relevant legal documents
        2. Format context for LLM consumption with proper structure
        """
        try:
            print(f"🔍 RAG Query: '{user_query[:100]}...'")
            
            # Step 1: Retrieve relevant documents using LegalBERT
            search_results = self.legalbert.search_relevant_laws(
                query=user_query,
                domain=domain or "general",
                top_k=top_k
            )
            
            print(f"📚 Retrieved {len(search_results)} legal precedents")
            
            # Step 2: Format retrieved context for LLM
            context = self._format_context_for_llm(search_results)
            
            # Step 3: Return structured response
            return {
                "context": context,
                "sources": search_results,
                "metadata": {
                    "total_results": len(search_results),
                    "domain": domain or "general",
                    "query": user_query,
                    "avg_relevance": sum(r.get('relevance_score', 0) for r in search_results) / len(search_results) if search_results else 0
                }
            }
            
        except Exception as e:
            print(f"❌ RAG Error: {str(e)}")
            import traceback
            traceback.print_exc()
            return {
                "context": "⚠️ ERROR: Legal database could not be accessed. Proceeding with general legal knowledge only.",
                "sources": [],
                "metadata": {
                    "error": str(e),
                    "total_results": 0
                }
            }
    
    def _format_context_for_llm(self, search_results: List[Dict]) -> str:
        """
        Format search results into structured legal context for LLM
        This is CRITICAL - LLM needs well-formatted precedents to cite laws properly
        """
        if not search_results:
            return """
═══════════════════════════════════════════════════════════════════════
⚠️  NO LEGAL PRECEDENTS FOUND IN DATABASE
═══════════════════════════════════════════════════════════════════════

The legal database did not return any relevant precedents for this query.
You MUST proceed with general legal knowledge and be EXTRA cautious about:
1. Not inventing specific case numbers or citations
2. Acknowledging limited precedent data
3. Focusing on general legal principles only

Analysis will be limited to general legal reasoning without specific precedents.
═══════════════════════════════════════════════════════════════════════
"""
        
        formatted_sections = []
        
        # Header
        formatted_sections.append("═" * 90)
        formatted_sections.append("📚 RETRIEVED LEGAL PRECEDENTS FROM VECTOR DATABASE")
        formatted_sections.append("═" * 90)
        formatted_sections.append(f"\nTotal Results: {len(search_results)}")
        formatted_sections.append(f"Query: {search_results[0].get('metadata', {}).get('original_query', 'N/A')}\n")
        formatted_sections.append("=" * 90)
        
        # Filter and format precedents
        high_relevance_count = 0
        
        for i, result in enumerate(search_results, 1):
            relevance = result.get('relevance_score', 0)
            
            # Only include results above 40% relevance (adjustable threshold)
            if relevance < 0.4:
                continue
            
            high_relevance_count += 1
            source = result.get('source', 'Unknown Document')
            content = result.get('content', 'No content available')
            metadata = result.get('metadata', {})
            
            # Truncate very long content but keep enough for context
            if len(content) > 1500:
                content = content[:1500] + "... [CONTENT TRUNCATED]"
            
            section = f"""
┌─────────────────────────────────────────────────────────────────────┐
│ PRECEDENT #{i}                                                       │
│ Relevance Score: {relevance:.1%}                                    │
├─────────────────────────────────────────────────────────────────────┤
│
│ 📄 SOURCE: {source}
│ 🏛️  TYPE: {metadata.get('type', 'Legal Document')}
│ 📍 DOMAIN: {metadata.get('domain', 'General Law')}
│
│ LEGAL CONTENT:
│ {self._format_multiline_with_prefix(content, '│ ')}
│
└─────────────────────────────────────────────────────────────────────┘
"""
            formatted_sections.append(section)
        
        # Summary footer
        formatted_sections.append("=" * 90)
        formatted_sections.append(f"✅ HIGHLY RELEVANT PRECEDENTS: {high_relevance_count}/{len(search_results)}")
        formatted_sections.append(f"📊 Average Relevance: {sum(r.get('relevance_score', 0) for r in search_results) / len(search_results):.1%}")
        formatted_sections.append("=" * 90)
        
        if high_relevance_count == 0:
            formatted_sections.append("\n⚠️  WARNING: No highly relevant precedents found (all below 40% threshold)")
            formatted_sections.append("Analysis will rely on general legal principles with limited case-specific precedents.\n")
        
        formatted_sections.append("\n🎯 INSTRUCTIONS FOR LLM:")
        formatted_sections.append("- Use ONLY the above precedents for legal citations")
        formatted_sections.append("- Cite specific acts/sections mentioned in the precedents")
        formatted_sections.append("- If precedents lack specific info, state 'insufficient precedent data for X'")
        formatted_sections.append("- Do NOT invent case numbers or citations not present above")
        formatted_sections.append("=" * 90)
        
        return "\n".join(formatted_sections)
    
    def _format_multiline_with_prefix(self, text: str, prefix: str) -> str:
        """Helper to format multi-line text with prefix on each line"""
        lines = text.split('\n')
        return '\n'.join([f"{prefix}{line}" for line in lines])
    
    async def get_case_specific_laws(self, dispute_type: str, claim_amount: int, evidence: List[str]) -> Dict:
        """
        Get laws specific to case type with enhanced querying
        """
        # Build comprehensive query
        evidence_str = ", ".join(evidence) if evidence else "minimal evidence"
        
        # Multi-part query for better retrieval
        queries = [
            f"{dispute_type} dispute applicable laws sections acts India",
            f"{dispute_type} case claim amount {claim_amount} rupees legal remedy",
            f"{dispute_type} evidence requirements {evidence_str}",
            f"{dispute_type} court jurisdiction success rate"
        ]
        
        # Retrieve from all queries and deduplicate
        all_results = []
        seen_content = set()
        
        for query in queries:
            results = await self.query(query, domain=dispute_type, top_k=3)
            for source in results.get('sources', []):
                content = source.get('content', '')
                if content and content not in seen_content:
                    seen_content.add(content)
                    all_results.append(source)
        
        # Sort by relevance and take top 8
        all_results.sort(key=lambda x: x.get('relevance_score', 0), reverse=True)
        top_results = all_results[:8]
        
        return {
            "context": self._format_context_for_llm(top_results),
            "sources": top_results,
            "metadata": {
                "total_results": len(top_results),
                "domain": dispute_type,
                "queries_used": len(queries)
            }
        }
    
    async def get_strategy_precedents(self, dispute_type: str, strategy_name: str, claim_amount: int) -> Dict:
        """
        Get precedents for specific strategy with success rate data
        """
        query = f"{dispute_type} {strategy_name} success rate cost time similar cases {claim_amount} rupees outcomes"
        return await self.query(query, domain=dispute_type, top_k=5)
    
    async def get_evidence_requirements(self, dispute_type: str, current_evidence: List[str]) -> Dict:
        """
        Get required evidence and documentation for case type
        """
        evidence_str = ", ".join(current_evidence) if current_evidence else "no evidence"
        query = f"{dispute_type} required evidence documents proof strong case {evidence_str} Indian law"
        return await self.query(query, domain=dispute_type, top_k=5)


# Create singleton instance
rag_pipeline = RAGPipeline()