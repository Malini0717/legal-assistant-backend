"""
ENHANCED Strategy Engine - DYNAMIC QUESTION LIMITS
Each dispute type has custom question count based on complexity
✅ FIXED: Firebase saving removed from chat() - frontend handles it
✅ ONLY marks as analyzed when analyze_full_case() is called
"""

from app.models.schemas import *
from app.services.llm_service import llm_service
from app.services.rag_pipeline import rag_pipeline
from app.services.firebase_chat_history import firebase_chat_history  # ✅ Only for marking analyzed
from typing import Dict, List
import uuid
from datetime import datetime
import re

from app.prompts.templates import CASE_QUESTION_FLOWS

# ✅ DYNAMIC QUESTION LIMITS BY DISPUTE TYPE
DISPUTE_QUESTION_LIMITS = {
    'family': {
        'min': 8,
        'max': 12,
        'description': 'Family law requires detailed information about relationships, children, assets'
    },
    'employment': {
        'min': 7,
        'max': 10,
        'description': 'Employment disputes need employment type, termination details, salary info'
    },
    'tenancy': {
        'min': 6,
        'max': 9,
        'description': 'Tenancy cases need rental agreement, deposit, timeline, issue type'
    },
    'check_bounce': {
        'min': 5,
        'max': 8,
        'description': 'Check bounce cases are straightforward - cheque details, amount, timeline'
    },
    'consumer': {
        'min': 6,
        'max': 9,
        'description': 'Consumer disputes need product/service details, purchase info, complaint'
    },
    'default': {
        'min': 7,
        'max': 10,
        'description': 'General legal disputes require moderate detail'
    }
}

class StrategyEngine:
    """Core business logic with intelligent data collection"""
    
    def __init__(self):
        self.sessions = {}
        self.active_cases: Dict[str, Dict] = {}
    
    def _extract_collected_data(self, messages: List[Dict]) -> Dict:
        """Extract what data we've already collected - ENHANCED WITH BETTER EVIDENCE DETECTION"""
        combined_text = " ".join([m['content'] for m in messages if m['role'] == 'user']).lower()
        
        collected = {
            'dispute_type': None,
            'claim_amount': None,
            'evidence': [],
            'timeline': None,
            'opponent_type': None,
            'location': None,
            'question_count': 0,
            'asked_fields': set(),
            'case_specific_data': {}
        }
        
        # ===== DISPUTE TYPE DETECTION =====
        if any(w in combined_text for w in ['divorce', 'separated', 'custody', 'child custody', 'maintenance', 'alimony', 'husband', 'wife', 'spouse', 'marriage', 'matrimonial']):
            collected['dispute_type'] = 'family'
        elif any(w in combined_text for w in ['cheque', 'check', 'bounce', 'bounced', 'dishonor', 'dishonour', 'dishonored']):
            collected['dispute_type'] = 'check_bounce'
        elif any(w in combined_text for w in ['landlord', 'tenant', 'rent', 'deposit', 'lease', 'eviction', 'evict', 'rental', 'security deposit']):
            collected['dispute_type'] = 'tenancy'
        elif any(w in combined_text for w in ['employer', 'salary', 'termination', 'fired', 'job', 'employee', 'contractor', 'employment', 'workplace']):
            collected['dispute_type'] = 'employment'
        elif any(w in combined_text for w in ['product', 'defect', 'defective', 'warranty', 'consumer', 'refund', 'purchased', 'seller']):
            collected['dispute_type'] = 'consumer'
        
        # ===== CLAIM AMOUNT =====
        if any(phrase in combined_text for phrase in ['nothing', 'no amount', 'not seeking money', 'no money', '0 rupees', 'zero', 'not applicable', 'n/a']):
            collected['claim_amount'] = 0
        else:
            amount_patterns = [
                r'₹\s*(\d+[,\d]*)',
                r'rs\.?\s*(\d+[,\d]*)',
                r'(\d+[,\d]*)\s*rupees?',
                r'(\d+[,\d]*)\s*rs',
                r'amount.*?(\d+[,\d]*)',
                r'(\d+[,\d]*)\s*lakh',
                r'(\d+[,\d]*)\s*thousand',
            ]
            for pattern in amount_patterns:
                match = re.search(pattern, combined_text)
                if match:
                    try:
                        amount_str = match.group(1).replace(',', '')
                        amount = int(amount_str)
                        if 'lakh' in combined_text:
                            amount = amount * 100000
                        elif 'thousand' in combined_text:
                            amount = amount * 1000
                        collected['claim_amount'] = amount
                        break
                    except:
                        pass
        
        # ===== ENHANCED EVIDENCE EXTRACTION =====
        evidence_keywords = {
            'marriage certificate': ['marriage certificate', 'marriage cert', 'married certificate', 'marriage paper', 'marriage document', 'wedding certificate', 'marriage registration', 'nikah nama', 'marriage proof', 'marital certificate', 'certificate of marriage', 'have my marriage', 'got marriage', 'marriage and birth'],
            'birth certificate': ['birth certificate', 'birth cert', 'child birth certificate', 'birth paper', 'birth document', 'birth registration'],
            'rental agreement': ['rental agreement', 'lease agreement', 'tenancy agreement', 'rent contract'],
            'agreement': ['agreement', 'contract', 'signed contract', 'written agreement'],
            'receipt': ['receipt', 'bill', 'invoice', 'payment receipt'],
            'email': ['email', 'mail', 'e-mail', 'emails'],
            'whatsapp': ['whatsapp', 'chat', 'message', 'text message', 'whatsapp message'],
            'photo': ['photo', 'picture', 'image', 'photograph', 'photos'],
            'document': ['document', 'paper', 'papers', 'documentation'],
            'proof': ['proof', 'evidence'],
            'bank transfer': ['bank transfer', 'transaction', 'upi', 'neft', 'bank statement', 'payment proof'],
            'notice': ['notice', 'legal notice', 'demand notice'],
            'letter': ['letter', 'written letter', 'formal letter'],
            'salary slip': ['salary slip', 'pay slip', 'payslip', 'salary receipt'],
            'appointment letter': ['appointment letter', 'offer letter', 'joining letter'],
            'cheque': ['cheque', 'check', 'original cheque', 'cancelled cheque'],
            'return memo': ['return memo', 'bounce memo', 'cheque return', 'dishonor memo'],
            'witnesses': ['witness', 'witnesses', 'saw', 'someone saw'],
            'recording': ['recording', 'audio', 'video', 'voice recording'],
            'medical records': ['medical', 'hospital', 'doctor', 'medical report'],
            'police report': ['police', 'fir', 'police report', 'complaint'],
            'property deed': ['deed', 'property', 'title deed', 'ownership']
        }
        
        for evidence_type, keywords in evidence_keywords.items():
            for keyword_phrase in keywords:
                if keyword_phrase in combined_text:
                    if evidence_type not in collected['evidence']:
                        collected['evidence'].append(evidence_type)
                        print(f"   ✅ Evidence detected: '{evidence_type}' from phrase '{keyword_phrase}'")
                    break
        
        if 'marriage' in combined_text and 'birth' in combined_text:
            if 'marriage certificate' not in collected['evidence']:
                collected['evidence'].append('marriage certificate')
            if 'birth certificate' not in collected['evidence']:
                collected['evidence'].append('birth certificate')
        
        # ===== TIMELINE EXTRACTION =====
        timeline_patterns = [
            r'(\d+)\s*(month|year|week|day)s?\s*ago',
            r'(\d+)\s*(month|year|week|day)s?\s*back',
            r'separated\s+for\s+(?:more\s+than\s+)?(\d+)\s*(year|month)s?',
            r'(\d+)\s*(year|month)s?\s+separated',
            r'since\s+(\d+)\s*(year|month)s?',
            r'for\s+(\d+)\s*(year|month)s?',
            r'happened\s+(\d+)\s*(year|month|week|day)s?\s+ago',
            r'(january|february|march|april|may|june|july|august|september|october|november|december)\s+\d{4}',
            r'last\s+(week|month|year)',
        ]
        
        for pattern in timeline_patterns:
            match = re.search(pattern, combined_text)
            if match:
                if 'last' in match.group(0):
                    collected['timeline'] = f"last {match.group(1)}"
                elif len(match.groups()) >= 2:
                    num = match.group(1)
                    unit = match.group(2)
                    collected['timeline'] = f"{num} {unit}{'s' if int(num) > 1 else ''} ago"
                else:
                    collected['timeline'] = match.group(0)
                break
        
        # ===== OPPONENT TYPE =====
        if collected['dispute_type'] == 'family':
            collected['opponent_type'] = 'individual'
        elif any(w in combined_text for w in ['company', 'organization', 'firm', 'business', 'corporate', 'pvt', 'ltd']):
            collected['opponent_type'] = 'company'
        elif any(w in combined_text for w in ['government', 'municipal', 'authority', 'court', 'official']):
            collected['opponent_type'] = 'government'
        else:
            collected['opponent_type'] = 'individual'
        
        # ===== CASE-SPECIFIC DATA =====
        if collected['dispute_type']:
            case_flow = CASE_QUESTION_FLOWS.get(collected['dispute_type'], {})
            
            for question_config in case_flow.get('questions', []):
                field = question_config['field']
                keywords = question_config['keywords']
                
                if any(kw in combined_text for kw in keywords):
                    if field == 'employment_type':
                        if 'permanent' in combined_text or 'full-time' in combined_text:
                            collected['case_specific_data']['employment_type'] = 'permanent'
                        elif 'contract' in combined_text:
                            collected['case_specific_data']['employment_type'] = 'contract'
                        elif 'consultant' in combined_text:
                            collected['case_specific_data']['employment_type'] = 'consultant'
                    
                    elif field == 'tenant_or_landlord':
                        if 'tenant' in combined_text or 'renting' in combined_text:
                            collected['case_specific_data']['tenant_or_landlord'] = 'tenant'
                        elif 'landlord' in combined_text or 'owner' in combined_text:
                            collected['case_specific_data']['tenant_or_landlord'] = 'landlord'
                    
                    elif field == 'family_issue':
                        issues = []
                        if 'divorce' in combined_text:
                            issues.append('divorce')
                        if 'custody' in combined_text:
                            issues.append('custody')
                        if 'alimony' in combined_text or 'maintenance' in combined_text:
                            issues.append('alimony')
                        if issues:
                            collected['case_specific_data']['family_issue'] = issues
                    
                    elif field == 'children':
                        child_match = re.search(r'(\d+)\s*(?:child|children|kid|son|daughter|girl|boy)', combined_text)
                        if child_match:
                            collected['case_specific_data']['children_count'] = int(child_match.group(1))
                        elif any(w in combined_text for w in ['no children', 'no kids', 'childless']):
                            collected['case_specific_data']['children_count'] = 0
                        age_match = re.search(r'(\d+)\s*years?\s*old', combined_text)
                        if age_match and 'children_count' not in collected['case_specific_data']:
                            collected['case_specific_data']['children_count'] = 1
                            collected['case_specific_data']['child_age'] = age_match.group(1)
        
        collected['question_count'] = len([m for m in messages if m['role'] == 'assistant'])
        
        return collected
    
    def _get_next_question_field(self, collected: Dict) -> tuple:
        """Get next field to ask about"""
        dispute_type = collected.get('dispute_type')
        
        if not dispute_type:
            return ('dispute_type', "What kind of legal issue are you facing?")
        
        case_flow = CASE_QUESTION_FLOWS.get(dispute_type, {})
        questions = case_flow.get('questions', [])
        
        for question_config in questions:
            field = question_config['field']
            
            if field in collected['asked_fields']:
                continue
            
            data_collected = False
            
            if field == 'claim_amount':
                data_collected = collected['claim_amount'] is not None
            elif field == 'timeline':
                data_collected = collected['timeline'] is not None
            elif field == 'evidence':
                data_collected = len(collected['evidence']) > 0
            elif field in collected['case_specific_data']:
                data_collected = True
            
            if data_collected:
                collected['asked_fields'].add(field)
                continue
            
            if question_config.get('optional', False) and collected['question_count'] >= self._get_min_questions(dispute_type):
                collected['asked_fields'].add(field)
                continue
            
            return (field, question_config['question'])
        
        return (None, None)
    
    def _get_min_questions(self, dispute_type: str) -> int:
        """Get minimum questions for dispute type"""
        limits = DISPUTE_QUESTION_LIMITS.get(dispute_type, DISPUTE_QUESTION_LIMITS['default'])
        return limits['min']
    
    def _get_max_questions(self, dispute_type: str) -> int:
        """Get maximum questions for dispute type"""
        limits = DISPUTE_QUESTION_LIMITS.get(dispute_type, DISPUTE_QUESTION_LIMITS['default'])
        return limits['max']
    
    def _get_total_required_questions(self, collected: Dict) -> int:
        """Dynamic question count based on dispute type"""
        dispute_type = collected.get('dispute_type')
        
        if not dispute_type:
            return 7
        
        min_questions = self._get_min_questions(dispute_type)
        max_questions = self._get_max_questions(dispute_type)
        
        case_flow = CASE_QUESTION_FLOWS.get(dispute_type, {})
        questions = case_flow.get('questions', [])
        required_count = sum(1 for q in questions if not q.get('optional', False))
        
        return max(min_questions, min(required_count, max_questions))
    
    def _is_data_sufficient(self, collected: Dict) -> bool:
        """Check if we have sufficient data with dynamic limits"""
        if not collected['dispute_type']:
            return False
        
        min_questions = self._get_min_questions(collected['dispute_type'])
        
        if collected['question_count'] < min_questions:
            print(f"   ⏳ Only {collected['question_count']}/{min_questions} questions - need more")
            return False
        
        case_flow = CASE_QUESTION_FLOWS.get(collected['dispute_type'], {})
        required_fields = case_flow.get('required_fields', [])
        
        for field in required_fields:
            if field == 'claim_amount':
                if collected['claim_amount'] is None:
                    print(f"   ❌ Missing: {field}")
                    return False
            elif field == 'timeline':
                if collected['timeline'] is None:
                    print(f"   ❌ Missing: {field}")
                    return False
            elif field == 'evidence':
                if len(collected['evidence']) == 0:
                    print(f"   ❌ Missing: {field}")
                    return False
            elif field not in collected['case_specific_data']:
                print(f"   ❌ Missing: {field}")
                return False
        
        print(f"   ✅ Data sufficient! {collected['question_count']} questions answered")
        return True
    
    async def chat(self, message: str, session_id: str = None) -> ChatResponse:
        """
        Smart Q&A with NO repetition and conversation memory
        ✅ FIXED: NO Firebase saving - frontend handles all chat history
        """
        if not session_id:
            session_id = str(uuid.uuid4())
        
        if session_id not in self.sessions:
            self.sessions[session_id] = {
                "messages": [],
                "context": {},
                "locked_dispute_type": None,
                "asked_fields": set()
            }
        
        self.sessions[session_id]["messages"].append({
            "role": "user",
            "content": message
        })
        
        try:
            collected = self._extract_collected_data(self.sessions[session_id]["messages"])
            
            if "asked_fields" in self.sessions[session_id]:
                collected['asked_fields'].update(self.sessions[session_id]["asked_fields"])
            
            print(f"\n📋 Data Collection Status:")
            print(f"   Type: {collected.get('dispute_type', '❌')}")
            if collected['claim_amount'] is not None:
                claim_str = f"✅ ₹{collected['claim_amount']:,}"
            else:
                claim_str = '❌'
            print(f"   Amount: {claim_str}")
            print(f"   Evidence: {('✅ ' + ', '.join(collected['evidence'][:5])) if collected['evidence'] else '❌'}")
            print(f"   Timeline: {'✅ ' + collected['timeline'] if collected['timeline'] else '❌'}")
            print(f"   Questions: {collected['question_count']}")
            
            if collected['dispute_type'] and not self.sessions[session_id]["locked_dispute_type"]:
                self.sessions[session_id]["locked_dispute_type"] = collected['dispute_type']
                print(f"🔒 Locked type: {collected['dispute_type']}")
                min_q = self._get_min_questions(collected['dispute_type'])
                max_q = self._get_max_questions(collected['dispute_type'])
                print(f"📊 Question range for {collected['dispute_type']}: {min_q}-{max_q} questions")
            elif self.sessions[session_id]["locked_dispute_type"]:
                collected['dispute_type'] = self.sessions[session_id]["locked_dispute_type"]
            
            required_questions = self._get_total_required_questions(collected)
            data_sufficient = self._is_data_sufficient(collected)
            max_questions_reached = collected['question_count'] >= self._get_max_questions(collected.get('dispute_type', 'default'))
            
            if data_sufficient or max_questions_reached:
                if data_sufficient:
                    response_text = "Perfect! I have all the information I need. Let me analyze your case using legal precedents."
                else:
                    response_text = "I have enough information to provide an initial analysis. Let me review your case."
                
                self.sessions[session_id]["messages"].append({
                    "role": "assistant",
                    "content": response_text
                })
                
                # ✅ NO FIREBASE SAVE - Frontend handles it
                
                return ChatResponse(
                    message=response_text,
                    session_id=session_id,
                    suggestions=[],
                    retrieval_info={
                        "data_complete": True,
                        "collected_data": self._serialize_collected_data(collected),
                        "total_questions_required": required_questions,
                        "dispute_type_limits": DISPUTE_QUESTION_LIMITS.get(collected.get('dispute_type', 'default'))
                    }
                )
            
            next_field, next_question = self._get_next_question_field(collected)
            
            if not next_field:
                response_text = "I have all the details I need. Let me analyze your case now."
                
                self.sessions[session_id]["messages"].append({
                    "role": "assistant",
                    "content": response_text
                })
                
                # ✅ NO FIREBASE SAVE - Frontend handles it
                
                return ChatResponse(
                    message=response_text,
                    session_id=session_id,
                    suggestions=[],
                    retrieval_info={
                        "data_complete": True,
                        "collected_data": self._serialize_collected_data(collected),
                        "total_questions_required": required_questions
                    }
                )
            
            context_prompt = f"""CRITICAL RULES:
1. DO NOT ask about '{next_field}' if the user already mentioned it
2. You've already asked about: {', '.join(list(collected['asked_fields']))}
3. NEVER repeat these questions
4. Keep response to 1-2 sentences maximum
5. Be conversational and natural

User's last message: "{message}"

Next question to ask (ONLY if user hasn't provided this info): {next_question}

If user already provided info about {next_field}, acknowledge it and ask the next question naturally."""
            
            response_text = llm_service.chat(
                message=context_prompt,
                session_id=session_id,
                context_data=collected
            )
            
            if len(response_text) > 250 or next_field in response_text.lower():
                user_text = message.lower()
                skip_question = False
                
                if next_field == 'termination_reason' and any(w in user_text for w in ['fired', 'terminated', 'let go', 'dismissed']):
                    skip_question = True
                
                if skip_question:
                    collected['asked_fields'].add(next_field)
                    self.sessions[session_id]["asked_fields"].add(next_field)
                    next_field, next_question = self._get_next_question_field(collected)
                    if not next_question:
                        response_text = "I have all the details I need. Let me analyze your case now."
                    else:
                        response_text = next_question
                else:
                    response_text = next_question
            
            self.sessions[session_id]["messages"].append({
                "role": "assistant",
                "content": response_text
            })
            
            collected['asked_fields'].add(next_field)
            self.sessions[session_id]["asked_fields"].add(next_field)
            
            # ✅ NO FIREBASE SAVE - Frontend handles all chat history saving
            
            return ChatResponse(
                message=response_text,
                session_id=session_id,
                suggestions=self._generate_smart_suggestions(collected),
                retrieval_info={
                    "collected_data": self._serialize_collected_data(collected),
                    "data_complete": False,
                    "total_questions_required": required_questions,
                    "current_progress": f"{collected['question_count']}/{required_questions}"
                }
            )
            
        except Exception as e:
            print(f"❌ Chat error: {str(e)}")
            import traceback
            traceback.print_exc()
            
            return ChatResponse(
                message="I encountered an error. Could you rephrase that?",
                session_id=session_id,
                suggestions=["Describe your issue", "Tell me more"],
                retrieval_info={"collected_data": self._serialize_collected_data(collected) if 'collected' in locals() else {}}
            )
    
    def _serialize_collected_data(self, collected: Dict) -> Dict:
        """Convert collected data to JSON-serializable format"""
        serialized = collected.copy()
        serialized['asked_fields'] = list(collected['asked_fields'])
        return serialized
    
    async def analyze_full_case(self, request: CaseAnalysisRequest, session_id: str = None) -> CaseAnalysis:
        """
        Full case analysis with legal precedents
        ✅ ONLY marks as analyzed in Firebase (optional - if you want backend to track this)
        """
        if not session_id:
            session_id = str(uuid.uuid4())
        
        try:
            print(f"\n{'='*80}")
            print(f"🔹 STARTING LEGAL ANALYSIS")
            print(f"{'='*80}\n")
            
            print("📚 Retrieving legal precedents...")
            rag_response = await rag_pipeline.get_case_specific_laws(
                dispute_type=request.opponent_type or "general",
                claim_amount=request.claim_amount,
                evidence=request.evidence_list
            )
            
            legal_context = rag_response.get('context', '')
            print(f"✅ Retrieved {len(rag_response.get('sources', []))} precedents\n")
            
            print("⚖️  Analyzing dispute...")
            dispute_details = {
                'dispute_description': request.dispute_description,
                'claim_amount': request.claim_amount,
                'evidence_list': request.evidence_list,
                'opponent_type': request.opponent_type
            }
            
            analysis_result = llm_service.analyze_dispute(dispute_details, legal_context)
            print(f"✅ Analysis complete\n")
            
            print("🎯 Generating strategies...")
            strategy_input = {
                "domain": analysis_result.get("domain", "general"),
                "claim_amount": request.claim_amount,
                "evidence_score": analysis_result.get("evidence_score", {}).get("overall_score", 50)
            }
            
            strategies_result = llm_service.generate_strategies(strategy_input, legal_context)
            print(f"✅ Generated {len(strategies_result.get('strategies', []))} strategies\n")
            
            strategies = [self._parse_strategy(s) for s in strategies_result.get("strategies", [])]
            strategies.sort(key=lambda s: s.evaluation_scores.get('rank', 999))
            
            case_analysis = CaseAnalysis(
                session_id=session_id,
                domain=analysis_result.get("domain", "general"),
                claim_amount=request.claim_amount,
                evidence_score=analysis_result.get("evidence_score", {}),
                legal_readiness=analysis_result.get("legal_readiness", 50),
                strategies=strategies,
                worth_it=strategies_result.get("worth_it", {"is_worth_pursuing": True, "reasoning": ""}),
                recommended_strategy=strategies_result.get("recommended_strategy", "Consult a lawyer"),
                recommendation_reasoning=strategies_result.get("recommendation_reasoning", {}),
                next_steps=strategies_result.get("alternative_options", []),
                retrieval_info={
                    "laws_retrieved": len(rag_response.get('sources', [])),
                    "similar_cases_found": len(rag_response.get('sources', [])),
                    "domain": analysis_result.get("domain", "general"),
                    "legal_citations": rag_response.get('sources', []),
                    "evaluation_summary": strategies_result.get("evaluation_summary", {})
                }
            )
            
            self.active_cases[session_id] = {
                "case_analysis": case_analysis.dict(),
                "original_request": request.dict(),
                "timestamp": datetime.now().isoformat()
            }
            
            # ✅ OPTIONAL: Mark as analyzed in Firebase (if you want to sync with frontend)
            # Frontend already sets status='completed', so this is redundant
            # Uncomment if you want backend to also track this:
            # try:
            #     firebase_chat_history.mark_as_analyzed(session_id)
            #     print("💾 Chat marked as analyzed in Firebase")
            # except Exception as e:
            #     print(f"⚠️  Firebase mark analyzed error (non-critical): {str(e)}")
            
            print(f"{'='*80}")
            print(f"✅ ANALYSIS COMPLETE & STORED\n")
            
            return case_analysis
            
        except Exception as e:
            print(f"\n❌ ANALYSIS ERROR: {str(e)}")
            import traceback
            traceback.print_exc()
            
            return CaseAnalysis(
                session_id=session_id,
                domain="general",
                claim_amount=request.claim_amount,
                evidence_score={"overall_score": 50, "strengths": [], "weaknesses": [], "missing_documents": []},
                legal_readiness=50,
                strategies=[],
                worth_it={"is_worth_pursuing": False, "reasoning": f"Error: {str(e)}"},
                recommended_strategy="Consult a lawyer",
                recommendation_reasoning={"why_this_strategy": "Analysis error"},
                next_steps=["Seek legal consultation"],
                retrieval_info={"error": str(e)}
            )
    
    def get_stored_analysis(self, session_id: str) -> Dict:
        """Get stored analysis for "Check Analysis" button"""
        return self.active_cases.get(session_id)
    
    def _parse_strategy(self, strategy_dict: Dict) -> Strategy:
        """Convert dict to Strategy object"""
        return Strategy(
            name=strategy_dict.get("name", "Unknown"),
            description=strategy_dict.get("description", ""),
            success_probability=strategy_dict.get("success_probability", 0.5),
            estimated_cost=strategy_dict.get("estimated_cost", 0),
            estimated_time_days=strategy_dict.get("estimated_time_days", 30),
            stress_level=strategy_dict.get("stress_level", "medium"),
            risk_level=strategy_dict.get("risk_level", "medium"),
            expected_recovery=strategy_dict.get("expected_recovery", 0),
            net_gain=strategy_dict.get("net_gain", 0),
            steps=strategy_dict.get("steps", []),
            pros=strategy_dict.get("pros", []),
            cons=strategy_dict.get("cons", []),
            is_recommended=strategy_dict.get("is_recommended", False),
            legal_basis=strategy_dict.get("legal_basis", ""),
            evaluation_scores=strategy_dict.get("evaluation_scores", {})
        )
    
    def _generate_smart_suggestions(self, collected: Dict) -> List[str]:
        """Generate contextual suggestions"""
        return ["Continue", "Tell me more", "Go back"]


# Singleton
strategy_engine = StrategyEngine()