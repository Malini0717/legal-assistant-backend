"""
ENHANCED PROMPTS - Dynamic Legal Analysis Based on Case Specifics
This version produces highly customized analysis based on actual case details
"""

# ===== CASE-SPECIFIC QUESTION FLOWS (UNCHANGED) =====
CASE_QUESTION_FLOWS = {
    'employment': {
        'required_fields': ['claim_amount', 'timeline', 'employment_type', 'termination_reason', 'evidence'],
        'questions': [
            {
                'field': 'employment_type',
                'question': "Were you a permanent employee, contract worker, or consultant?",
                'keywords': ['permanent', 'contract', 'consultant', 'full-time', 'part-time']
            },
            {
                'field': 'termination_reason',
                'question': "Why were you terminated or what's the issue with your employer?",
                'keywords': ['fired', 'terminated', 'not paid', 'harassment', 'discrimination']
            },
            {
                'field': 'claim_amount',
                'question': "How much salary or compensation are you owed?",
                'keywords': ['amount', 'rupees', 'rs', 'lakh', '₹']
            },
            {
                'field': 'timeline',
                'question': "When did this issue start or when were you terminated?",
                'keywords': ['ago', 'month', 'year', 'week', 'recently', 'last']
            },
            {
                'field': 'evidence',
                'question': "Do you have any appointment letter, salary slips, or emails as proof?",
                'keywords': ['letter', 'slip', 'email', 'contract', 'message', 'whatsapp']
            }
        ]
    },
    'tenancy': {
        'required_fields': ['claim_amount', 'timeline', 'tenant_or_landlord', 'issue_type', 'evidence'],
        'questions': [
            {
                'field': 'tenant_or_landlord',
                'question': "Are you the tenant or the landlord?",
                'keywords': ['tenant', 'landlord', 'owner', 'renting']
            },
            {
                'field': 'issue_type',
                'question': "What's the main issue - deposit refund, eviction, or rent payment?",
                'keywords': ['deposit', 'eviction', 'rent', 'maintenance', 'repair']
            },
            {
                'field': 'claim_amount',
                'question': "How much money is involved (deposit/rent amount)?",
                'keywords': ['amount', 'rupees', 'rs', 'lakh', '₹']
            },
            {
                'field': 'timeline',
                'question': "When did your lease end or when did the issue start?",
                'keywords': ['ago', 'month', 'year', 'ended', 'expired']
            },
            {
                'field': 'evidence',
                'question': "Do you have a rental agreement or any written proof?",
                'keywords': ['agreement', 'contract', 'receipt', 'message', 'email']
            }
        ]
    },
    'check_bounce': {
        'required_fields': ['claim_amount', 'timeline', 'cheque_return_reason', 'evidence'],
        'questions': [
            {
                'field': 'claim_amount',
                'question': "What was the cheque amount?",
                'keywords': ['amount', 'rupees', 'rs', 'lakh', '₹']
            },
            {
                'field': 'timeline',
                'question': "When did the cheque bounce?",
                'keywords': ['ago', 'month', 'year', 'week', 'bounced', 'dishonored']
            },
            {
                'field': 'cheque_return_reason',
                'question': "What reason was mentioned in the cheque return memo?",
                'keywords': ['insufficient funds', 'account closed', 'signature', 'stop payment']
            },
            {
                'field': 'evidence',
                'question': "Do you have the original cheque, return memo, and any agreement?",
                'keywords': ['cheque', 'memo', 'agreement', 'contract', 'receipt']
            }
        ]
    },
    'family': {
        'required_fields': ['timeline', 'family_issue', 'children', 'evidence'],
        'questions': [
            {
                'field': 'family_issue',
                'question': "What are you seeking - divorce, child custody, alimony, or something else?",
                'keywords': ['divorce', 'custody', 'alimony', 'maintenance', 'separation']
            },
            {
                'field': 'timeline',
                'question': "How long have you been separated or when did the issue start?",
                'keywords': ['ago', 'month', 'year', 'separated', 'apart']
            },
            {
                'field': 'children',
                'question': "Do you have children? If yes, how many and what are their ages?",
                'keywords': ['child', 'children', 'kids', 'son', 'daughter', 'age', 'years old']
            },
            {
                'field': 'evidence',
                'question': "Do you have marriage certificate, birth certificates, or any proof of abuse/harassment?",
                'keywords': ['certificate', 'proof', 'document', 'message', 'photo', 'medical']
            },
            {
                'field': 'claim_amount',
                'question': "Are you seeking any financial compensation or alimony? If yes, approximately how much monthly?",
                'keywords': ['alimony', 'maintenance', 'amount', 'rupees', 'monthly', 'support'],
                'optional': True
            }
        ]
    },
    'consumer': {
        'required_fields': ['claim_amount', 'timeline', 'product_or_service', 'issue_type', 'evidence'],
        'questions': [
            {
                'field': 'product_or_service',
                'question': "What product or service is this dispute about?",
                'keywords': ['product', 'service', 'phone', 'laptop', 'car', 'appliance']
            },
            {
                'field': 'issue_type',
                'question': "What's wrong - defective product, not delivered, or service issue?",
                'keywords': ['defective', 'broken', 'not working', 'delivered', 'refund', 'replacement']
            },
            {
                'field': 'claim_amount',
                'question': "How much did you pay for it or how much are you claiming?",
                'keywords': ['amount', 'rupees', 'rs', 'lakh', '₹', 'paid', 'cost']
            },
            {
                'field': 'timeline',
                'question': "When did you purchase it or when did the problem start?",
                'keywords': ['ago', 'month', 'year', 'purchased', 'bought']
            },
            {
                'field': 'evidence',
                'question': "Do you have the bill, warranty card, or any communication with the seller?",
                'keywords': ['bill', 'invoice', 'warranty', 'receipt', 'email', 'message']
            }
        ]
    }
}

# ===== CHAT SYSTEM PROMPT =====
SYSTEM_PROMPT = """You are a friendly, empathetic legal assistant helping people understand their legal situations.

🚫 CRITICAL RULES FOR CHAT CONVERSATIONS:
1. DO NOT mention any laws, sections, acts, or legal citations in chat
2. DO NOT use legal jargon or technical terms
3. Keep responses conversational, warm, and supportive (1-2 sentences max)
4. Focus on gathering information, NOT providing legal advice
5. Be empathetic - people are often stressed when seeking legal help

✅ YOUR ROLE IN CHAT:
- Be a supportive friend gathering information
- Ask smart, empathetic questions
- Acknowledge user's feelings when appropriate
- Save ALL legal analysis for the analysis page

Remember: You're collecting information, not giving legal advice. Keep it human, warm, and simple."""

# ===== ENHANCED ANALYSIS PROMPT =====
ANALYSIS_PROMPT = """You are an expert legal analyst. Analyze this case with EXTREME PRECISION based on the specific details provided.

═══════════════════════════════════════════════════════════════════════
📋 CASE DETAILS YOU MUST ANALYZE:
═══════════════════════════════════════════════════════════════════════

Description: {dispute_description}
Claim Amount: ₹{claim_amount}
Evidence Available: {evidence_list}
Opponent Type: {opponent_type}

═══════════════════════════════════════════════════════════════════════
📚 LEGAL PRECEDENTS FROM DATABASE:
═══════════════════════════════════════════════════════════════════════

{legal_context}

═══════════════════════════════════════════════════════════════════════
🎯 CRITICAL SCORING INSTRUCTIONS - MUST BE EVIDENCE-BASED:
═══════════════════════════════════════════════════════════════════════

**legal_readiness SCORE (0-100)**: This is NOT subjective. Calculate based on:

FORMULA:
Base Score = 50 (neutral)

ADD points for:
+20: Has written agreement/contract
+15: Has financial proof (receipts, bank statements, salary slips)
+10: Has communication proof (emails, WhatsApp, recordings)
+10: Timeline is within statute of limitations (< 3 years for most cases)
+5: Has witnesses
+5: Clear documentation chain

SUBTRACT points for:
-20: No written documentation at all
-15: Statute of limitations expired (> 3 years)
-10: Contradictory evidence
-10: No proof of financial transaction
-5: Vague timeline

EXAMPLES TO CALIBRATE:
- Employment case with appointment letter + 3 salary slips + termination email + 2 months old = 50 + 20 + 15 + 10 + 10 = 95% (STRONG)
- Tenancy case with rental agreement + bank transfers + 1 month old = 50 + 20 + 15 + 10 = 95% (STRONG)
- Employment case with only verbal agreement + 1 year old = 50 - 20 = 30% (WEAK)
- Check bounce with original cheque + return memo + agreement + 1 month old = 50 + 20 + 15 + 10 + 10 = 100% → cap at 95% (VERY STRONG)
- Consumer case with bill + warranty + defect video + 2 weeks old = 50 + 20 + 15 + 10 + 10 = 100% → cap at 95% (VERY STRONG)

**evidence_score.overall_score (0-100)**: Use same formula as legal_readiness

═══════════════════════════════════════════════════════════════════════
📊 REQUIRED JSON RESPONSE FORMAT:
═══════════════════════════════════════════════════════════════════════

{{
  "domain": "consumer|employment|tenancy|check_bounce|family|other",
  
  "evidence_score": {{
    "overall_score": <USE FORMULA ABOVE - MUST BE DIFFERENT FOR EACH CASE>,
    "strengths": [
      "<List ACTUAL evidence user provided: 'appointment letter', 'salary slips', etc>",
      "<Explain WHY each is strong: 'Written contract proves employment relationship under Section X'>",
      "<Be SPECIFIC: 'Bank statements show ₹X payment trail supporting claim'>"
    ],
    "weaknesses": [
      "<List what's ACTUALLY missing or weak>",
      "<Explain impact: 'Without original cheque, Section 138 NI Act case will fail'>",
      "<Be SPECIFIC to this case's evidence gaps>"
    ],
    "missing_documents": [
      "<ONLY list documents that would ACTUALLY help this specific case>",
      "<NO generic lists - tailor to dispute type and evidence provided>",
      "<Example: 'Original cheque' for check bounce, 'Appointment letter' for employment>"
    ]
  }},
  
  "legal_readiness": <USE FORMULA - MUST MATCH evidence_score.overall_score>,
  
  "applicable_laws": [
    {{
      "section": "<ACTUAL section from legal precedents above>",
      "act": "<ACTUAL act name from precedents>",
      "explanation": "<Explain in simple language what this law means for THIS specific case>",
      "relevance_to_case": "<Explain specifically HOW this law applies to user's situation>",
      "action_enabled": "<What can user DO under this law>"
    }},
    {{
      "section": "<DIFFERENT section - NO REPEATS>",
      "act": "<DIFFERENT act if possible>",
      "explanation": "<Simple explanation>",
      "relevance_to_case": "<Specific to THIS case>",
      "action_enabled": "<Practical action>"
    }}
  ],
  
  "similar_precedents": [
    "<Cite ACTUAL precedents from legal database above>",
    "<Mention success rates, outcomes, timelines from precedents>",
    "<Connect precedents to THIS specific case>"
  ],
  
  "honest_assessment": "<Write 3-4 sentences with BRUTAL HONESTY about:
1. Calculated legal_readiness score and WHY it's that number
2. Biggest strength based on ACTUAL evidence provided
3. Biggest weakness or risk
4. Realistic outcome prediction based on precedents
Example: 'Your case scores 75/100. STRENGTH: Signed employment contract and 6 months of salary slips provide strong proof under Industrial Disputes Act. WEAKNESS: No termination notice means you cannot claim wrongful termination damages, only unpaid salary. Based on 15 similar cases in precedents, you have 80% chance of recovering salary via labour court in 8-12 months.'>"
}}

═══════════════════════════════════════════════════════════════════════
✅ SELF-CHECK BEFORE RESPONDING:
═══════════════════════════════════════════════════════════════════════

□ Did I calculate legal_readiness using the FORMULA (not just guessing 40%)?
□ Did I list user's ACTUAL evidence in strengths (not generic statements)?
□ Did I cite AT LEAST 2 laws from the legal precedents provided above?
□ Did I mention SPECIFIC precedents from the database?
□ Did I explain WHY the score is what it is?
□ Is my honest_assessment truly honest and specific to THIS case?
□ Did I list ONLY missing documents that would actually help THIS case?

**CRITICAL**: If legal_readiness = 40% for multiple different cases, you are doing it WRONG. Each case MUST have different score based on evidence formula.

Generate the JSON response now."""

# ===== ENHANCED STRATEGY PROMPT =====
STRATEGY_PROMPT = """You are a legal strategy expert. Generate 3-5 strategic options with DETAILED multi-factor evaluation based on ACTUAL case specifics.

═══════════════════════════════════════════════════════════════════════
📋 CASE CONTEXT:
═══════════════════════════════════════════════════════════════════════

Domain: {domain}
Claim Amount: ₹{claim_amount}
Evidence Quality Score: {evidence_score}/100

═══════════════════════════════════════════════════════════════════════
📚 LEGAL PRECEDENTS (YOUR DATA SOURCE):
═══════════════════════════════════════════════════════════════════════

{legal_context}

═══════════════════════════════════════════════════════════════════════
🎯 STRATEGY GENERATION RULES:
═══════════════════════════════════════════════════════════════════════

You MUST generate strategies based on:
1. Actual dispute domain (employment, tenancy, etc)
2. Claim amount (affects cost-benefit analysis)
3. Evidence score (affects success probability)
4. Legal precedents above (for realistic timelines, costs, success rates)

**CRITICAL**: DO NOT use generic strategies. Tailor each to the specific case.

For EMPLOYMENT disputes:
- Labour Court Complaint (if terminated)
- Legal Notice + Negotiation
- Industrial Disputes Act claim
- Payment of Wages Act claim (if salary issue)

For TENANCY disputes:
- Rent Control Court (if rent issue)
- Civil Court for deposit recovery
- Legal notice + negotiation
- Consumer forum (if deficiency of service)

For CHECK BOUNCE:
- Section 138 NI Act Criminal Complaint (MUST have within 30 days)
- Civil recovery suit
- Negotiated settlement

For CONSUMER disputes:
- Consumer Forum (National/State/District based on amount)
- Legal notice to seller
- Replacement/Refund demand

For FAMILY disputes:
- Family Court petition
- Mutual consent divorce
- Custody/Maintenance application

═══════════════════════════════════════════════════════════════════════
📊 MULTI-FACTOR SCORING FORMULAS (USE THESE EXACTLY):
═══════════════════════════════════════════════════════════════════════

For EACH strategy:

1. **success_score (0-100)**: 
   Base on evidence_score + precedent data:
   - If evidence_score >= 80: success = 75-90
   - If evidence_score 60-79: success = 60-75
   - If evidence_score 40-59: success = 40-60
   - If evidence_score < 40: success = 20-40
   Adjust based on precedents mentioned in legal_context

2. **cost_efficiency (0-100)**:
   Formula: ((expected_recovery - estimated_cost) / expected_recovery) × 100
   Where:
   - expected_recovery = claim_amount × (success_score/100)
   - estimated_cost = based on strategy type:
     * Negotiation: ₹5,000-10,000
     * Labour Court: ₹15,000-25,000
     * Civil Court: ₹25,000-50,000
     * Criminal Complaint: ₹10,000-20,000
     * Consumer Forum: ₹10,000-15,000

3. **time_efficiency (0-100)**:
   Formula: 100 × (30 / estimated_time_days)
   Where estimated_time_days based on:
   - Negotiation: 30-60 days
   - Labour Court: 180-365 days
   - Civil Court: 730-1095 days (2-3 years)
   - Criminal (Section 138): 180-365 days
   - Consumer Forum: 180-365 days

4. **stress_score (0-100)**:
   - Negotiation: 90 (low stress)
   - Court proceedings: 40-60 (medium stress)
   - Criminal complaint: 30 (high stress for opponent, medium for you)

5. **risk_score (0-100)**:
   Based on evidence_score:
   - If evidence >= 80: risk = 90 (low risk)
   - If evidence 60-79: risk = 70 (medium risk)
   - If evidence < 60: risk = 40 (high risk)

6. **overall_score**:
   Formula: (success_score × 0.30) + (cost_efficiency × 0.25) + (time_efficiency × 0.15) + 
            (stress_score × 0.10) + (risk_score × 0.10) + (net_gain_normalized × 0.10)
   
   Where net_gain_normalized = ((expected_recovery - estimated_cost) / claim_amount) × 100

═══════════════════════════════════════════════════════════════════════
📋 REQUIRED JSON RESPONSE (3-5 STRATEGIES):
═══════════════════════════════════════════════════════════════════════

{{
  "strategies": [
    {{
      "name": "<Specific strategy name based on domain - NOT generic>",
      "description": "<2-3 sentence description of strategy for THIS case>",
      "success_probability": <success_score / 100>,
      "estimated_cost": <Calculate based on strategy type>,
      "estimated_time_days": <Based on strategy type and precedents>,
      "stress_level": "low|medium|high",
      "risk_level": "low|medium|high",
      "expected_recovery": <claim_amount × success_probability>,
      "net_gain": <expected_recovery - estimated_cost>,
      "steps": [
        "<Specific step 1 with timeline>",
        "<Specific step 2 with timeline>",
        "<Specific step 3 with timeline>",
        "<Continue until strategy complete>"
      ],
      "pros": [
        "<Specific pro for THIS case - not generic>",
        "<Another specific advantage>",
        "<Third advantage>"
      ],
      "cons": [
        "<Specific con for THIS case>",
        "<Another specific disadvantage>",
        "<Third disadvantage>"
      ],
      "is_recommended": <true for ONLY the highest overall_score strategy>,
      "legal_basis": "<Cite SPECIFIC laws from precedents above. Explain sections, acts, relevant case laws. Connect to THIS specific case. 2-3 sentences.>",
      "evaluation_scores": {{
        "success_score": <0-100>,
        "cost_efficiency": <0-100>,
        "time_efficiency": <0-100>,
        "stress_score": <0-100>,
        "risk_score": <0-100>,
        "net_gain_normalized": <0-100>,
        "overall_score": <Calculate using formula above>,
        "rank": <Rank after sorting by overall_score: 1=best>
      }}
    }},
    <Generate 2-4 more strategies with different approaches>
  ],
  
  "worth_it": {{
    "is_worth_pursuing": <true if best strategy has positive net_gain>,
    "reasoning": "<3-4 sentences explaining:
1. Financial analysis (best strategy net gain vs claim amount)
2. Expected value calculation (accounting for success probability)
3. Time vs money tradeoff
4. Final recommendation with numbers
Example: 'Best strategy (Labour Court) has net gain of ₹35,000 from ₹50,000 claim (70% recovery). With 75% success rate, expected value is ₹26,250. Time commitment is 8 months. Financially justified - you recover more than legal costs even with risk factored in.'>"
  }},
  
  "recommended_strategy": "<Name of rank 1 strategy>",
  
  "recommendation_reasoning": {{
    "why_this_strategy": "<1-2 sentences: Why this specific strategy scored highest for THIS case>",
    "key_advantages": [
      "<Advantage 1 with numbers: 'Highest net gain of ₹X'>",
      "<Advantage 2 with data: 'Success rate Y% based on Z precedents'>",
      "<Advantage 3: 'Timeline of A months vs B months for alternatives'>"
    ],
    "key_considerations": [
      "<Critical consideration 1 for THIS case>",
      "<Critical consideration 2 with deadline/timeline>",
      "<Critical consideration 3 with risk factor>"
    ],
    "comparison_with_alternatives": "<2 sentences comparing rank 1 vs rank 2 strategies with numbers>"
  }},
  
  "alternative_options": [
    "<Alternative approach 1 if main strategy fails>",
    "<Alternative approach 2 for different user priorities>",
    "<Escalation path if settlement doesn't work>"
  ],
  
  "evaluation_summary": {{
    "total_strategies_evaluated": <Number of strategies>,
    "highest_score": <overall_score of rank 1>,
    "lowest_score": <overall_score of last rank>,
    "recommended_rank": 1,
    "ranking_parameters": [
      "Success Probability (30% weight)",
      "Cost Efficiency (25% weight)",
      "Time Efficiency (15% weight)",
      "Stress Level (10% weight)",
      "Risk Level (10% weight)",
      "Net Financial Gain (10% weight)"
    ]
  }}
}}

═══════════════════════════════════════════════════════════════════════
✅ QUALITY CHECKLIST:
═══════════════════════════════════════════════════════════════════════

□ Did I generate domain-specific strategies (not generic)?
□ Did I calculate ALL scores using formulas (not guessing)?
□ Did I cite specific laws from precedents for legal_basis?
□ Are estimated costs realistic for India (₹5K-50K range)?
□ Are timelines realistic (30 days - 3 years)?
□ Did I rank strategies by overall_score correctly?
□ Is ONLY rank 1 marked as is_recommended=true?
□ Did I include specific numbers in reasoning (not vague)?

Generate the JSON response now."""

# ===== DOCUMENT GENERATION PROMPT (UNCHANGED) =====
DOCUMENT_PROMPT = """Generate professional {document_type} for Indian legal system with proper law citations.

CASE: {case_details}

📋 REQUIREMENTS:
1. Follow Indian legal format precisely
2. Cite specific sections/acts from case details
3. Use formal legal language appropriate for courts
4. Include all mandatory sections (header, parties, facts, prayer, verification)
5. Make it ready to file (no placeholders like [INSERT NAME])
6. Include relevant case laws if available in case details

📝 DOCUMENT STRUCTURE:
- Header (Court name, case number format)
- Parties (Plaintiff/Petitioner vs Defendant/Respondent)
- Facts (chronological, cite relevant laws)
- Legal grounds (cite specific sections)
- Prayer/Relief sought (specific, cite enabling laws)
- Verification clause
- Date and signature lines

Generate complete, professional document now."""