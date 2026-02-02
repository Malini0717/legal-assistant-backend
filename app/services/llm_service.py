"""
FIXED Multi-LLM Service with CONVERSATION MEMORY
This version properly maintains conversation history for context-aware responses
"""

import json
from typing import Dict, Any, List
from app.core.config import get_settings
from app.prompts.templates import SYSTEM_PROMPT, ANALYSIS_PROMPT, STRATEGY_PROMPT

settings = get_settings()

class MultiLLMService:
    """
    Multi-LLM service with conversation memory and automatic fallback
    KEY FIX: Now properly maintains conversation history
    """
    
    def __init__(self):
        self.llms = []
        self.conversation_history = {}  # ✅ NEW: Store conversations by session
        print("🔧 Initializing Multi-LLM Service with Memory...")
        
        # Initialize Groq (Primary - Fastest)
        try:
            from groq import Groq
            self.groq_client = Groq(api_key=settings.GROQ_API_KEY)
            self.groq_model = 'llama-3.3-70b-versatile'
            self.llms.append('groq')
            print("✅ Groq initialized (Primary)")
        except Exception as e:
            print(f"⚠️ Groq unavailable: {str(e)}")
            self.groq_client = None
        
        # Initialize Gemini (Secondary - Reliable)
        try:
            import google.generativeai as genai
            genai.configure(api_key=settings.GEMINI_API_KEY)
            self.gemini_model = genai.GenerativeModel('gemini-2.5-flash')
            self.llms.append('gemini')
            print("✅ Gemini initialized (Secondary)")
        except Exception as e:
            print(f"⚠️ Gemini unavailable: {str(e)}")
            self.gemini_model = None
        
        # Initialize ChatGPT (Tertiary - Backup)
        try:
            from openai import OpenAI
            self.openai_client = OpenAI(api_key=settings.OPENAI_API_KEY)
            self.openai_model = 'gpt-4o-mini'
            self.llms.append('chatgpt')
            print("✅ ChatGPT initialized (Backup)")
        except Exception as e:
            print(f"⚠️ ChatGPT unavailable: {str(e)}")
            self.openai_client = None
        
        if not self.llms:
            raise Exception("❌ No LLMs available! Check your API keys.")
        
        print(f"🎯 Multi-LLM Ready! Available: {', '.join(self.llms)}")
    
    def _get_conversation_history(self, session_id: str) -> List[Dict]:
        """✅ NEW: Get conversation history for session"""
        if session_id not in self.conversation_history:
            self.conversation_history[session_id] = []
        return self.conversation_history[session_id]
    
    def _add_to_history(self, session_id: str, role: str, content: str):
        """✅ NEW: Add message to conversation history"""
        if session_id not in self.conversation_history:
            self.conversation_history[session_id] = []
        
        self.conversation_history[session_id].append({
            "role": role,
            "content": content
        })
        
        # Keep only last 20 messages to avoid token limits
        if len(self.conversation_history[session_id]) > 20:
            self.conversation_history[session_id] = self.conversation_history[session_id][-20:]
    
    def _call_groq(self, messages: List[Dict], temperature: float = 0.7, max_tokens: int = 1500, json_mode: bool = False) -> str:
        """Call Groq API"""
        kwargs = {
            "model": self.groq_model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens
        }
        if json_mode:
            kwargs["response_format"] = {"type": "json_object"}
        
        completion = self.groq_client.chat.completions.create(**kwargs)
        return completion.choices[0].message.content
    
    def _call_gemini(self, messages: List[Dict], temperature: float = 0.7) -> str:
        """Call Gemini API with conversation history"""
        # Convert messages to Gemini format
        chat = self.gemini_model.start_chat(history=[])
        
        # Add system prompt if present
        full_prompt = ""
        for msg in messages:
            if msg["role"] == "system":
                full_prompt = msg["content"] + "\n\n"
            elif msg["role"] == "user":
                full_prompt += f"User: {msg['content']}\n"
            elif msg["role"] == "assistant":
                full_prompt += f"Assistant: {msg['content']}\n"
        
        response = self.gemini_model.generate_content(
            full_prompt,
            generation_config={"temperature": temperature}
        )
        return response.text
    
    def _call_chatgpt(self, messages: List[Dict], temperature: float = 0.7, max_tokens: int = 1500, json_mode: bool = False) -> str:
        """Call ChatGPT API"""
        kwargs = {
            "model": self.openai_model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens
        }
        if json_mode:
            kwargs["response_format"] = {"type": "json_object"}
        
        completion = self.openai_client.chat.completions.create(**kwargs)
        return completion.choices[0].message.content
    
    def chat(self, message: str, session_id: str, context_data: Dict = None) -> str:
        """
        ✅ FIXED: Chat with conversation memory
        
        Args:
            message: User's message
            session_id: Session ID for tracking conversation
            context_data: Optional collected data for context
        """
        try:
            # Get conversation history
            history = self._get_conversation_history(session_id)
            
            # Build messages with history
            messages = [{"role": "system", "content": SYSTEM_PROMPT}]
            
            # Add recent conversation history (last 10 exchanges)
            for msg in history[-10:]:
                messages.append(msg)
            
            # Add context if provided
            if context_data:
                context_str = self._format_context(context_data)
                messages.append({
                    "role": "system",
                    "content": f"COLLECTED DATA SO FAR:\n{context_str}\n\nUSE THIS TO AVOID ASKING DUPLICATE QUESTIONS."
                })
            
            # Add current message
            messages.append({"role": "user", "content": message})
            
            # Try LLMs in order
            response = None
            errors = []
            
            # Try Groq first
            if self.groq_client:
                try:
                    print("🔹 Trying Groq...")
                    response = self._call_groq(messages, temperature=0.7, max_tokens=500)
                    print("✅ Groq succeeded")
                except Exception as e:
                    errors.append(f"Groq: {str(e)}")
                    print(f"⚠️ Groq failed: {str(e)}")
            
            # Try Gemini if Groq failed
            if not response and self.gemini_model:
                try:
                    print("🔹 Trying Gemini...")
                    response = self._call_gemini(messages, temperature=0.7)
                    print("✅ Gemini succeeded")
                except Exception as e:
                    errors.append(f"Gemini: {str(e)}")
                    print(f"⚠️ Gemini failed: {str(e)}")
            
            # Try ChatGPT if both failed
            if not response and self.openai_client:
                try:
                    print("🔹 Trying ChatGPT...")
                    response = self._call_chatgpt(messages, temperature=0.7)
                    print("✅ ChatGPT succeeded")
                except Exception as e:
                    errors.append(f"ChatGPT: {str(e)}")
                    print(f"⚠️ ChatGPT failed: {str(e)}")
            
            if not response:
                raise Exception(f"All LLMs failed: {'; '.join(errors)}")
            
            # ✅ NEW: Save to history
            self._add_to_history(session_id, "user", message)
            self._add_to_history(session_id, "assistant", response)
            
            return response
            
        except Exception as e:
            raise Exception(f"Chat error: {str(e)}")
    
    def _format_context(self, context_data: Dict) -> str:
        """Format collected data for context"""
        parts = []
        
        if context_data.get('dispute_type'):
            parts.append(f"Dispute Type: {context_data['dispute_type']}")
        
        if context_data.get('claim_amount') is not None:
            parts.append(f"Claim Amount: ₹{context_data['claim_amount']:,}")
        
        if context_data.get('evidence'):
            parts.append(f"Evidence: {', '.join(context_data['evidence'][:5])}")
        
        if context_data.get('timeline'):
            parts.append(f"Timeline: {context_data['timeline']}")
        
        if context_data.get('asked_fields'):
            parts.append(f"Already Asked About: {', '.join(list(context_data['asked_fields']))}")
        
        return "\n".join(parts) if parts else "No data collected yet"
    
    def clear_history(self, session_id: str):
        """✅ NEW: Clear conversation history for session"""
        if session_id in self.conversation_history:
            del self.conversation_history[session_id]
            print(f"🗑️  Cleared history for session {session_id}")
    
    def analyze_dispute(self, dispute_details: Dict[str, Any], legal_context: str = "") -> Dict:
        """Analyze a legal dispute with JSON response - ENHANCED with evidence-based scoring"""
        try:
            # Calculate expected score based on evidence
            evidence_list = dispute_details.get('evidence_list', [])
            claim_amount = dispute_details.get('claim_amount', 0)
            
            # Calculate base score using formula from prompt
            expected_score = self._calculate_expected_evidence_score(evidence_list, dispute_details)
            
            prompt = ANALYSIS_PROMPT.format(
                dispute_description=dispute_details.get('dispute_description', ''),
                claim_amount=claim_amount,
                evidence_list=', '.join(evidence_list) if evidence_list else 'No documentary evidence provided',
                opponent_type=dispute_details.get('opponent_type', 'individual'),
                legal_context=legal_context or "No legal precedents retrieved from database. Use general legal knowledge."
            )
            
            # Add score guidance to prompt
            prompt += f"\n\nIMPORTANT: Based on the evidence provided, the legal_readiness score should be approximately {expected_score}±10. Justify any deviation from this range."
            
            print(f"🔹 Analyzing dispute... (Expected score: {expected_score})")
            
            messages = [{"role": "user", "content": prompt}]
            errors = []
            
            # Try Groq with JSON mode
            if self.groq_client:
                try:
                    response = self._call_groq(messages, temperature=0.3, max_tokens=3000, json_mode=True)
                    print("✅ Analysis complete (Groq)")
                    result = self._parse_json(response)
                    
                    # Validate and adjust score if needed
                    result = self._validate_and_adjust_scores(result, expected_score, evidence_list)
                    return result
                except Exception as e:
                    errors.append(f"Groq: {str(e)}")
            
            # Try Gemini
            if self.gemini_model:
                try:
                    response = self._call_gemini(messages, temperature=0.3)
                    print("✅ Analysis complete (Gemini)")
                    result = self._parse_json(response)
                    result = self._validate_and_adjust_scores(result, expected_score, evidence_list)
                    return result
                except Exception as e:
                    errors.append(f"Gemini: {str(e)}")
            
            # Try ChatGPT with JSON mode
            if self.openai_client:
                try:
                    response = self._call_chatgpt(messages, temperature=0.3, max_tokens=3000, json_mode=True)
                    print("✅ Analysis complete (ChatGPT)")
                    result = self._parse_json(response)
                    result = self._validate_and_adjust_scores(result, expected_score, evidence_list)
                    return result
                except Exception as e:
                    errors.append(f"ChatGPT: {str(e)}")
            
            raise Exception(f"Analysis failed: {'; '.join(errors)}")
            
        except Exception as e:
            raise Exception(f"Analysis error: {str(e)}")
    
    def _calculate_expected_evidence_score(self, evidence_list: List[str], dispute_details: Dict) -> int:
        """
        Calculate expected evidence score based on actual evidence provided
        This ensures dynamic scoring instead of always returning 40%
        """
        base_score = 50
        
        # Convert evidence to lowercase for checking
        evidence_lower = [e.lower() for e in evidence_list]
        
        # Check for key evidence types
        has_written_agreement = any('agreement' in e or 'contract' in e for e in evidence_lower)
        has_financial_proof = any(
            any(word in e for word in ['receipt', 'bill', 'invoice', 'bank', 'transaction', 'salary slip', 'payslip'])
            for e in evidence_lower
        )
        has_communication = any(
            any(word in e for word in ['email', 'whatsapp', 'message', 'letter', 'chat'])
            for e in evidence_lower
        )
        has_witnesses = any('witness' in e for e in evidence_lower)
        has_recordings = any('recording' in e or 'video' in e or 'audio' in e for e in evidence_lower)
        
        # Timeline check (if available in dispute details)
        timeline = dispute_details.get('timeline', '')
        is_recent = False
        is_very_old = False
        if timeline:
            if any(word in timeline.lower() for word in ['month', 'week', 'day', 'recent']):
                is_recent = True
            elif 'year' in timeline.lower():
                # Extract years
                import re
                years_match = re.search(r'(\d+)\s*year', timeline.lower())
                if years_match and int(years_match.group(1)) >= 3:
                    is_very_old = True
        
        # Add points
        if has_written_agreement:
            base_score += 20
        if has_financial_proof:
            base_score += 15
        if has_communication:
            base_score += 10
        if is_recent:
            base_score += 10
        if has_witnesses:
            base_score += 5
        if has_recordings:
            base_score += 5
        
        # Subtract points
        if not evidence_list or len(evidence_list) == 0:
            base_score -= 20
        if is_very_old:
            base_score -= 15
        if not has_written_agreement and not has_financial_proof:
            base_score -= 10
        
        # Cap between 15 and 95
        return max(15, min(95, base_score))
    
    def _validate_and_adjust_scores(self, result: Dict, expected_score: int, evidence_list: List[str]) -> Dict:
        """Validate LLM output and adjust scores if they're unrealistic"""
        
        # Check legal_readiness
        if 'legal_readiness' in result:
            llm_score = result['legal_readiness']
            
            # If LLM is way off, adjust it
            if abs(llm_score - expected_score) > 25:
                print(f"⚠️  Adjusting score: LLM said {llm_score}, expected ~{expected_score}")
                result['legal_readiness'] = expected_score
        
        # Sync evidence_score.overall_score with legal_readiness
        if 'evidence_score' in result:
            result['evidence_score']['overall_score'] = result.get('legal_readiness', expected_score)
        
        # Ensure strengths mention actual evidence
        if 'evidence_score' in result and 'strengths' in result['evidence_score']:
            # If strengths don't mention any actual evidence, add them
            strengths = result['evidence_score']['strengths']
            mentions_evidence = any(
                any(ev.lower() in str(strength).lower() for ev in evidence_list)
                for strength in strengths
            )
            
            if not mentions_evidence and evidence_list:
                # Prepend actual evidence to strengths
                result['evidence_score']['strengths'].insert(
                    0,
                    f"You have: {', '.join(evidence_list[:3])}{'...' if len(evidence_list) > 3 else ''}"
                )
        
        return result
    
    def generate_strategies(self, case_info: Dict[str, Any], legal_context: str = "") -> Dict:
        """Generate strategic options with JSON response - ENHANCED with domain-specific strategies"""
        try:
            domain = case_info.get('domain', 'general')
            claim_amount = case_info.get('claim_amount', 0)
            evidence_score = case_info.get('evidence_score', 50)
            
            prompt = STRATEGY_PROMPT.format(
                domain=domain,
                claim_amount=claim_amount,
                evidence_score=evidence_score,
                legal_context=legal_context or "No legal precedents available. Use general legal knowledge for this domain."
            )
            
            # Add domain-specific guidance
            domain_guidance = self._get_domain_specific_guidance(domain, claim_amount, evidence_score)
            prompt += f"\n\n{domain_guidance}"
            
            print(f"🔹 Generating strategies for {domain} domain...")
            
            messages = [{"role": "user", "content": prompt}]
            errors = []
            
            # Try Groq with JSON mode
            if self.groq_client:
                try:
                    response = self._call_groq(messages, temperature=0.3, max_tokens=4000, json_mode=True)
                    print("✅ Strategies generated (Groq)")
                    result = self._parse_json(response)
                    return self._validate_strategies(result, domain, claim_amount, evidence_score)
                except Exception as e:
                    errors.append(f"Groq: {str(e)}")
            
            # Try Gemini
            if self.gemini_model:
                try:
                    response = self._call_gemini(messages, temperature=0.3)
                    print("✅ Strategies generated (Gemini)")
                    result = self._parse_json(response)
                    return self._validate_strategies(result, domain, claim_amount, evidence_score)
                except Exception as e:
                    errors.append(f"Gemini: {str(e)}")
            
            # Try ChatGPT with JSON mode
            if self.openai_client:
                try:
                    response = self._call_chatgpt(messages, temperature=0.3, max_tokens=4000, json_mode=True)
                    print("✅ Strategies generated (ChatGPT)")
                    result = self._parse_json(response)
                    return self._validate_strategies(result, domain, claim_amount, evidence_score)
                except Exception as e:
                    errors.append(f"ChatGPT: {str(e)}")
            
            raise Exception(f"Strategy generation failed: {'; '.join(errors)}")
            
        except Exception as e:
            raise Exception(f"Strategy error: {str(e)}")
    
    def _get_domain_specific_guidance(self, domain: str, claim_amount: int, evidence_score: int) -> str:
        """Get domain-specific strategy guidance"""
        
        guidance_map = {
            'employment': f"""
FOR EMPLOYMENT CASE:
- Must include: Labour Court complaint, Legal Notice, Industrial Disputes Act remedy
- Cost range: ₹15K-30K for labour court, ₹5K-10K for notice
- Timeline: 6-12 months for labour court
- Success rate: {min(90, evidence_score + 10)}% if evidence >= 70, else {max(40, evidence_score - 10)}%
""",
            'tenancy': f"""
FOR TENANCY CASE:
- Must include: Rent Control Court, Civil suit for recovery, Legal notice
- Cost range: ₹20K-40K for court, ₹5K-10K for notice
- Timeline: 8-18 months for court
- Success rate: {min(90, evidence_score + 10)}% if rental agreement present
""",
            'check_bounce': f"""
FOR CHECK BOUNCE CASE:
- CRITICAL: Section 138 NI Act criminal complaint (if within 30 days)
- Must include: Criminal complaint, Civil recovery, Negotiation
- Cost range: ₹15K-25K for criminal, ₹10K for notice
- Timeline: 6-12 months for criminal case
- Success rate: {min(95, evidence_score + 15)}% if original cheque + return memo available
""",
            'consumer': f"""
FOR CONSUMER CASE:
- Must include: Consumer Forum (appropriate jurisdiction based on amount)
- Amount <= ₹50L: District Forum (₹10K-15K cost, 6-12 months)
- Amount > ₹50L: State Commission (₹20K-30K cost, 12-18 months)
- Success rate: {min(90, evidence_score + 10)}% if bill/warranty present
""",
            'family': f"""
FOR FAMILY CASE:
- Must include: Family Court petition, Mutual consent option, Maintenance/custody applications
- Cost range: ₹20K-50K depending on complexity
- Timeline: 6-24 months depending on contested vs mutual
- Success rate varies by relief sought (divorce easier than contested custody)
"""
        }
        
        return guidance_map.get(domain, f"Generate {domain}-appropriate strategies with realistic costs and timelines.")
    
    def _validate_strategies(self, result: Dict, domain: str, claim_amount: int, evidence_score: int) -> Dict:
        """Validate strategy output for domain relevance and realistic numbers"""
        
        if 'strategies' not in result:
            return result
        
        # Check if strategies are domain-appropriate
        strategies = result['strategies']
        
        for strategy in strategies:
            # Validate cost is realistic
            cost = strategy.get('estimated_cost', 0)
            if cost < 1000 or cost > 100000:
                print(f"⚠️  Adjusting unrealistic cost: {cost}")
                strategy['estimated_cost'] = self._get_realistic_cost(domain, strategy.get('name', ''))
            
            # Validate success probability matches evidence
            success_prob = strategy.get('success_probability', 0.5)
            expected_success = evidence_score / 100
            if abs(success_prob - expected_success) > 0.3:
                print(f"⚠️  Adjusting success probability from {success_prob} to ~{expected_success}")
                strategy['success_probability'] = max(0.2, min(0.95, expected_success))
            
            # Recalculate net_gain
            strategy['expected_recovery'] = claim_amount * strategy['success_probability']
            strategy['net_gain'] = strategy['expected_recovery'] - strategy['estimated_cost']
        
        return result
    
    def _get_realistic_cost(self, domain: str, strategy_name: str) -> int:
        """Get realistic cost estimate based on domain and strategy type"""
        
        if 'negotiat' in strategy_name.lower() or 'notice' in strategy_name.lower():
            return 7500
        elif 'labour' in strategy_name.lower() or 'consumer' in strategy_name.lower():
            return 18000
        elif 'criminal' in strategy_name.lower():
            return 15000
        elif 'civil' in strategy_name.lower() or 'court' in strategy_name.lower():
            return 30000
        else:
            return 20000
    
    def _parse_json(self, text: str) -> Dict:
        """Parse JSON from LLM response"""
        try:
            # Remove markdown code blocks if present
            if '```json' in text:
                text = text.split('```json')[1].split('```')[0]
            elif '```' in text:
                text = text.split('```')[1].split('```')[0]
            
            return json.loads(text.strip())
        except json.JSONDecodeError as e:
            print(f"❌ JSON parse error: {str(e)}")
            print(f"Response preview: {text[:500]}")
            raise ValueError(f"Failed to parse JSON: {str(e)}")


# Singleton instances
gemini_service = MultiLLMService()
llm_service = gemini_service  # Alias for compatibility