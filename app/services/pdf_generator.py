"""
Professional PDF Generation for Legal Analysis Reports
Uses reportlab for high-quality PDF output
"""

from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    PageBreak, Image as RLImage, KeepTogether
)
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT, TA_JUSTIFY
from datetime import datetime
import io

class LegalPDFGenerator:
    """Generate professional legal analysis PDFs"""
    
    def __init__(self):
        self.styles = getSampleStyleSheet()
        self._setup_custom_styles()
    
    def _setup_custom_styles(self):
        """Create custom paragraph styles for legal documents"""
        
        # Title style
        self.styles.add(ParagraphStyle(
            name='CustomTitle',
            parent=self.styles['Title'],
            fontSize=24,
            textColor=colors.HexColor('#001F3F'),
            spaceAfter=30,
            alignment=TA_CENTER,
            fontName='Helvetica-Bold'
        ))
        
        # Section header
        self.styles.add(ParagraphStyle(
            name='SectionHeader',
            parent=self.styles['Heading1'],
            fontSize=16,
            textColor=colors.HexColor('#001F3F'),
            spaceAfter=12,
            spaceBefore=20,
            fontName='Helvetica-Bold',
            borderWidth=0,
            borderColor=colors.HexColor('#001F3F'),
            borderPadding=5,
            backColor=colors.HexColor('#E8F4F8')
        ))
        
        # Subsection header
        self.styles.add(ParagraphStyle(
            name='SubsectionHeader',
            parent=self.styles['Heading2'],
            fontSize=14,
            textColor=colors.HexColor('#2C3E50'),
            spaceAfter=10,
            spaceBefore=15,
            fontName='Helvetica-Bold'
        ))
        
        # Body text
        self.styles.add(ParagraphStyle(
            name='BodyText',
            parent=self.styles['Normal'],
            fontSize=11,
            leading=16,
            alignment=TA_JUSTIFY,
            spaceAfter=10
        ))
        
        # Legal citation
        self.styles.add(ParagraphStyle(
            name='LegalCitation',
            parent=self.styles['Normal'],
            fontSize=10,
            textColor=colors.HexColor('#1E3A5F'),
            leftIndent=20,
            rightIndent=20,
            spaceAfter=10,
            spaceBefore=10,
            borderWidth=1,
            borderColor=colors.HexColor('#1E3A5F'),
            borderPadding=10,
            backColor=colors.HexColor('#F0F8FF')
        ))
        
        # Bullet point
        self.styles.add(ParagraphStyle(
            name='BulletPoint',
            parent=self.styles['Normal'],
            fontSize=11,
            leftIndent=30,
            bulletIndent=15,
            spaceAfter=6
        ))
    
    def generate_analysis_pdf(self, analysis_data: dict, output_path: str):
        """
        Generate comprehensive legal analysis PDF
        
        Args:
            analysis_data: Dictionary containing analysis results
            output_path: Path where PDF will be saved
        """
        
        doc = SimpleDocTemplate(
            output_path,
            pagesize=letter,
            rightMargin=0.75*inch,
            leftMargin=0.75*inch,
            topMargin=0.75*inch,
            bottomMargin=0.75*inch
        )
        
        story = []
        
        # Title Page
        story.extend(self._create_title_page(analysis_data))
        story.append(PageBreak())
        
        # Executive Summary
        story.extend(self._create_executive_summary(analysis_data))
        story.append(PageBreak())
        
        # Evidence Analysis
        story.extend(self._create_evidence_section(analysis_data))
        story.append(PageBreak())
        
        # Applicable Laws
        story.extend(self._create_laws_section(analysis_data))
        story.append(PageBreak())
        
        # Strategy Analysis
        story.extend(self._create_strategies_section(analysis_data))
        story.append(PageBreak())
        
        # GPS Navigation (if available)
        if analysis_data.get('gps_data'):
            story.extend(self._create_gps_section(analysis_data))
            story.append(PageBreak())
        
        # Communication Drafts (if available)
        if analysis_data.get('communication_drafts'):
            story.extend(self._create_communication_section(analysis_data))
            story.append(PageBreak())
        
        # Next Steps & Recommendations
        story.extend(self._create_next_steps_section(analysis_data))
        
        # Footer
        story.extend(self._create_footer())
        
        # Build PDF
        doc.build(story)
        
        return output_path
    
    def _create_title_page(self, data: dict) -> list:
        """Create title page"""
        elements = []
        
        # Logo/Icon (text-based)
        elements.append(Spacer(1, 1*inch))
        elements.append(Paragraph(
            "⚖️",
            ParagraphStyle(
                'Icon',
                parent=self.styles['Normal'],
                fontSize=72,
                alignment=TA_CENTER
            )
        ))
        elements.append(Spacer(1, 0.5*inch))
        
        # Title
        elements.append(Paragraph(
            "Legal Strategy Analysis Report",
            self.styles['CustomTitle']
        ))
        elements.append(Spacer(1, 0.3*inch))
        
        # Case details
        case_info = [
            ['Case Type:', data.get('domain', 'General').upper()],
            ['Claim Amount:', f"₹{data.get('claim_amount', 0):,}"],
            ['Analysis Date:', datetime.now().strftime('%B %d, %Y')],
            ['Legal Readiness:', f"{data.get('legal_readiness', 0)}%"],
        ]
        
        case_table = Table(case_info, colWidths=[2*inch, 3*inch])
        case_table.setStyle(TableStyle([
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTNAME', (1, 0), (1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 12),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
            ('TEXTCOLOR', (0, 0), (0, -1), colors.HexColor('#001F3F')),
        ]))
        
        elements.append(case_table)
        elements.append(Spacer(1, 1*inch))
        
        # Disclaimer
        disclaimer = Paragraph(
            "<i>This report is generated by AI-powered legal analysis and should be reviewed by a qualified legal professional before taking action. "
            "It is provided for informational purposes only and does not constitute legal advice.</i>",
            ParagraphStyle(
                'Disclaimer',
                parent=self.styles['Normal'],
                fontSize=9,
                alignment=TA_CENTER,
                textColor=colors.grey
            )
        )
        elements.append(disclaimer)
        
        return elements
    
    def _create_executive_summary(self, data: dict) -> list:
        """Create executive summary section"""
        elements = []
        
        elements.append(Paragraph("Executive Summary", self.styles['SectionHeader']))
        elements.append(Spacer(1, 0.2*inch))
        
        # Case Strength Gauge
        readiness = data.get('legal_readiness', 50)
        assessment = "Strong Case" if readiness >= 70 else "Moderate Case" if readiness >= 40 else "Weak Case"
        color = "#10B981" if readiness >= 70 else "#F59E0B" if readiness >= 40 else "#EF4444"
        
        summary_text = f"""
        <b>Case Assessment:</b> {assessment} ({readiness}% legal readiness)<br/>
        <br/>
        <b>Dispute Domain:</b> {data.get('domain', 'General').capitalize()}<br/>
        <b>Financial Stake:</b> ₹{data.get('claim_amount', 0):,}<br/>
        <b>Recommended Strategy:</b> {data.get('recommended_strategy', 'Not specified')}<br/>
        <br/>
        <b>Quick Analysis:</b><br/>
        {data.get('worth_it', {}).get('reasoning', 'Analysis pending')}
        """
        
        elements.append(Paragraph(summary_text, self.styles['BodyText']))
        elements.append(Spacer(1, 0.3*inch))
        
        # Recommendation box
        if data.get('recommendation_reasoning'):
            rec_reasoning = data['recommendation_reasoning']
            rec_text = f"""
            <b>Why This Strategy:</b><br/>
            {rec_reasoning.get('why_this_strategy', 'Not specified')}
            """
            elements.append(Paragraph(rec_text, self.styles['LegalCitation']))
        
        return elements
    
    def _create_evidence_section(self, data: dict) -> list:
        """Create evidence analysis section"""
        elements = []
        
        elements.append(Paragraph("Evidence Analysis", self.styles['SectionHeader']))
        elements.append(Spacer(1, 0.2*inch))
        
        evidence_score = data.get('evidence_score', {})
        overall = evidence_score.get('overall_score', 0)
        
        elements.append(Paragraph(
            f"<b>Overall Evidence Score:</b> {overall}/100",
            self.styles['SubsectionHeader']
        ))
        
        # Strengths
        strengths = evidence_score.get('strengths', [])
        if strengths:
            elements.append(Paragraph("✓ Strengths:", self.styles['SubsectionHeader']))
            for strength in strengths:
                elements.append(Paragraph(
                    f"• {strength}",
                    self.styles['BulletPoint']
                ))
            elements.append(Spacer(1, 0.2*inch))
        
        # Weaknesses
        weaknesses = evidence_score.get('weaknesses', [])
        if weaknesses:
            elements.append(Paragraph("⚠ Weaknesses:", self.styles['SubsectionHeader']))
            for weakness in weaknesses:
                elements.append(Paragraph(
                    f"• {weakness}",
                    self.styles['BulletPoint']
                ))
            elements.append(Spacer(1, 0.2*inch))
        
        # Missing Documents
        missing = evidence_score.get('missing_documents', [])
        if missing:
            elements.append(Paragraph("✗ Missing Documents:", self.styles['SubsectionHeader']))
            for doc in missing:
                elements.append(Paragraph(
                    f"• {doc}",
                    self.styles['BulletPoint']
                ))
        
        return elements
    
    def _create_laws_section(self, data: dict) -> list:
        """Create applicable laws section"""
        elements = []
        
        elements.append(Paragraph("Applicable Laws & Legal Precedents", self.styles['SectionHeader']))
        elements.append(Spacer(1, 0.2*inch))
        
        # Get legal citations from retrieval info
        legal_citations = data.get('retrieval_info', {}).get('legal_citations', [])
        
        if legal_citations:
            for idx, citation in enumerate(legal_citations[:5], 1):  # Top 5
                citation_text = f"""
                <b>Precedent #{idx}</b> (Relevance: {citation.get('relevance_score', 0)*100:.0f}%)<br/>
                <br/>
                <b>Source:</b> {citation.get('source', 'Unknown')}<br/>
                <br/>
                <b>Legal Content:</b><br/>
                {citation.get('content', 'No content available')[:500]}{'...' if len(citation.get('content', '')) > 500 else ''}
                """
                elements.append(Paragraph(citation_text, self.styles['LegalCitation']))
                elements.append(Spacer(1, 0.2*inch))
        else:
            elements.append(Paragraph(
                "No specific legal precedents were retrieved from the database. Analysis is based on general legal principles.",
                self.styles['BodyText']
            ))
        
        return elements
    
    def _create_strategies_section(self, data: dict) -> list:
        """Create strategy comparison section"""
        elements = []
        
        elements.append(Paragraph("Strategic Options Analysis", self.styles['SectionHeader']))
        elements.append(Spacer(1, 0.2*inch))
        
        strategies = data.get('strategies', [])
        
        if not strategies:
            elements.append(Paragraph("No strategies generated.", self.styles['BodyText']))
            return elements
        
        # Strategy comparison table
        table_data = [['Strategy', 'Cost', 'Time', 'Success Rate', 'Net Gain']]
        
        for strategy in strategies[:5]:  # Top 5 strategies
            table_data.append([
                strategy.get('name', 'Unknown')[:30],
                f"₹{strategy.get('estimated_cost', 0):,}",
                f"{strategy.get('estimated_time_days', 0)} days",
                f"{int(strategy.get('success_probability', 0)*100)}%",
                f"₹{strategy.get('net_gain', 0):,}"
            ])
        
        strategy_table = Table(table_data, colWidths=[2.2*inch, 1*inch, 1*inch, 1*inch, 1.3*inch])
        strategy_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#001F3F')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 11),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('FONTSIZE', (0, 1), (-1, -1), 9),
        ]))
        
        elements.append(strategy_table)
        elements.append(Spacer(1, 0.3*inch))
        
        # Detailed strategy breakdown
        for idx, strategy in enumerate(strategies[:3], 1):  # Top 3 detailed
            elements.append(Paragraph(
                f"Strategy {idx}: {strategy.get('name', 'Unknown')}",
                self.styles['SubsectionHeader']
            ))
            
            # Description
            elements.append(Paragraph(
                strategy.get('description', 'No description available'),
                self.styles['BodyText']
            ))
            
            # Pros & Cons table
            pros_cons_data = [['Pros', 'Cons']]
            max_len = max(len(strategy.get('pros', [])), len(strategy.get('cons', [])))
            
            for i in range(max_len):
                pro = strategy.get('pros', [])[i] if i < len(strategy.get('pros', [])) else ''
                con = strategy.get('cons', [])[i] if i < len(strategy.get('cons', [])) else ''
                pros_cons_data.append([pro, con])
            
            if len(pros_cons_data) > 1:
                pc_table = Table(pros_cons_data, colWidths=[3.25*inch, 3.25*inch])
                pc_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#E8F4F8')),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
                    ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                    ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                    ('FONTSIZE', (0, 0), (-1, -1), 10),
                    ('LEFTPADDING', (0, 0), (-1, -1), 8),
                    ('RIGHTPADDING', (0, 0), (-1, -1), 8),
                    ('TOPPADDING', (0, 0), (-1, -1), 8),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
                ]))
                elements.append(pc_table)
            
            # Legal Basis
            if strategy.get('legal_basis'):
                elements.append(Spacer(1, 0.1*inch))
                elements.append(Paragraph(
                    f"<b>Legal Basis:</b> {strategy['legal_basis']}",
                    self.styles['LegalCitation']
                ))
            
            elements.append(Spacer(1, 0.2*inch))
        
        return elements
    
    def _create_gps_section(self, data: dict) -> list:
        """Create GPS navigation section"""
        elements = []
        
        gps_data = data.get('gps_data', {})
        if not gps_data:
            return elements
        
        elements.append(Paragraph("GPS Navigation Route", self.styles['SectionHeader']))
        elements.append(Spacer(1, 0.2*inch))
        
        # Mission overview
        mission = gps_data.get('mission', {})
        mission_text = f"""
        <b>Mission Goal:</b> {mission.get('goal', 'Not specified')}<br/>
        <b>Estimated Timeline:</b> {mission.get('eta_days', 0)} days<br/>
        <b>Success Confidence:</b> {mission.get('confidence', 0)}%<br/>
        <b>Investment Required:</b> ₹{mission.get('investment', 0):,}<br/>
        <b>Expected Recovery:</b> ₹{mission.get('expected_recovery', 0):,}<br/>
        <b>Net Gain:</b> ₹{mission.get('net_gain', 0):,}<br/>
        <b>Stress Level:</b> {mission.get('stress_level', 'Medium')}
        """
        elements.append(Paragraph(mission_text, self.styles['BodyText']))
        elements.append(Spacer(1, 0.3*inch))
        
        # Route checkpoints
        elements.append(Paragraph("Checkpoint Route:", self.styles['SubsectionHeader']))
        
        route = gps_data.get('route', [])
        for checkpoint in route:
            checkpoint_text = f"""
            <b>Day {checkpoint.get('day', 0)}: {checkpoint.get('title', 'Checkpoint')}</b><br/>
            Type: {checkpoint.get('type', 'monitoring').replace('_', ' ').title()}<br/>
            Action: {checkpoint.get('action', 'No action specified')}<br/>
            Impact: {checkpoint.get('success_impact', '+0%')}
            """
            elements.append(Paragraph(checkpoint_text, self.styles['BulletPoint']))
            elements.append(Spacer(1, 0.1*inch))
        
        return elements
    
    def _create_communication_section(self, data: dict) -> list:
        """Create communication drafts section"""
        elements = []
        
        comm_drafts = data.get('communication_drafts', {})
        if not comm_drafts:
            return elements
        
        elements.append(Paragraph("Communication Drafts", self.styles['SectionHeader']))
        elements.append(Spacer(1, 0.2*inch))
        
        # WhatsApp
        if comm_drafts.get('whatsapp'):
            elements.append(Paragraph("WhatsApp Message Draft:", self.styles['SubsectionHeader']))
            elements.append(Paragraph(
                comm_drafts['whatsapp'].get('draft', '').replace('\n', '<br/>'),
                self.styles['LegalCitation']
            ))
            elements.append(Spacer(1, 0.2*inch))
        
        # Email
        if comm_drafts.get('email'):
            elements.append(Paragraph("Email Draft:", self.styles['SubsectionHeader']))
            email = comm_drafts['email']
            email_text = f"""
            <b>Subject:</b> {email.get('subject', 'No subject')}<br/>
            <br/>
            {email.get('body', '').replace('\n', '<br/>')}
            """
            elements.append(Paragraph(email_text, self.styles['LegalCitation']))
            elements.append(Spacer(1, 0.2*inch))
        
        # Legal Notice
        if comm_drafts.get('notice'):
            elements.append(Paragraph("Legal Notice Draft:", self.styles['SubsectionHeader']))
            notice_text = comm_drafts['notice'].get('notice_text', '').replace('\n', '<br/>')[:2000]
            elements.append(Paragraph(notice_text, self.styles['LegalCitation']))
        
        return elements
    
    def _create_next_steps_section(self, data: dict) -> list:
        """Create next steps section"""
        elements = []
        
        elements.append(Paragraph("Recommended Next Steps", self.styles['SectionHeader']))
        elements.append(Spacer(1, 0.2*inch))
        
        next_steps = data.get('next_steps', [])
        
        if next_steps:
            for idx, step in enumerate(next_steps, 1):
                elements.append(Paragraph(
                    f"<b>Step {idx}:</b> {step}",
                    self.styles['BulletPoint']
                ))
                elements.append(Spacer(1, 0.1*inch))
        else:
            elements.append(Paragraph(
                "Consult with a qualified legal professional to discuss your options.",
                self.styles['BodyText']
            ))
        
        return elements
    
    def _create_footer(self) -> list:
        """Create footer"""
        elements = []
        
        elements.append(Spacer(1, 0.5*inch))
        elements.append(Paragraph(
            "═" * 100,
            ParagraphStyle('Line', parent=self.styles['Normal'], alignment=TA_CENTER)
        ))
        
        footer_text = f"""
        <i>Generated by Legal Strategy AI on {datetime.now().strftime('%B %d, %Y at %I:%M %p')}</i><br/>
        <br/>
        <b>Important Disclaimer:</b> This analysis is provided for informational purposes only and does not constitute legal advice. 
        Consult with a qualified attorney before taking any legal action. The strategies and recommendations are based on AI analysis 
        of available data and legal precedents, but individual case outcomes may vary significantly.
        """
        
        elements.append(Paragraph(
            footer_text,
            ParagraphStyle(
                'Footer',
                parent=self.styles['Normal'],
                fontSize=8,
                alignment=TA_CENTER,
                textColor=colors.grey
            )
        ))
        
        return elements


# Example usage
if __name__ == "__main__":
    # Test data
    test_data = {
        'domain': 'employment',
        'claim_amount': 150000,
        'legal_readiness': 75,
        'recommended_strategy': 'Labour Court Complaint',
        'worth_it': {
            'reasoning': 'Your case has strong merit with documented evidence and clear violation of employment rights.'
        },
        'evidence_score': {
            'overall_score': 75,
            'strengths': [
                'Appointment letter establishing employment relationship',
                'Salary slips for past 6 months',
                'Email chain showing termination without notice'
            ],
            'weaknesses': [
                'No written termination letter',
                'Insufficient witness statements'
            ],
            'missing_documents': [
                'Formal termination notice',
                'PF/ESI statements'
            ]
        },
        'strategies': [
            {
                'name': 'Labour Court Complaint',
                'description': 'File complaint under Industrial Disputes Act for wrongful termination',
                'estimated_cost': 25000,
                'estimated_time_days': 180,
                'success_probability': 0.80,
                'net_gain': 125000,
                'pros': ['Legally binding decision', 'Higher success rate with evidence'],
                'cons': ['Time-consuming', 'Requires legal representation'],
                'legal_basis': 'Section 25F of Industrial Disputes Act, 1947 requires notice and compensation for termination'
            }
        ],
        'next_steps': [
            'Gather all employment documents',
            'File labour court complaint within limitation period',
            'Engage legal counsel for representation'
        ]
    }
    
    generator = LegalPDFGenerator()
    generator.generate_analysis_pdf(test_data, '/tmp/test_legal_report.pdf')
    print("Test PDF generated successfully!")