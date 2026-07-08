"""
Script to generate demo PDFs for ClauseFinder using reportlab.
"""
import os
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors

def generate_msa(filepath):
    doc = SimpleDocTemplate(filepath, pagesize=letter)
    styles = getSampleStyleSheet()
    
    # Custom styles
    title_style = styles['Title']
    h1_style = styles['Heading1']
    normal_style = styles['Normal']
    
    story = []
    
    story.append(Paragraph("Master Services Agreement", title_style))
    story.append(Spacer(1, 12))
    
    story.append(Paragraph("1. Definitions", h1_style))
    story.append(Paragraph("1.1 'Agreement' means this Master Services Agreement.", normal_style))
    story.append(Spacer(1, 12))
    
    story.append(Paragraph("2. Services", h1_style))
    story.append(Paragraph("2.1 Scope of Services. The Provider shall provide the services as described in the applicable Statement of Work (SOW).", normal_style))
    story.append(Paragraph("2.2 Performance. Provider will perform in a professional manner.", normal_style))
    story.append(Paragraph("2.3 Change Orders. Any changes to the Scope of Services must be made in writing via a Change Order signed by both parties.", normal_style))
    story.append(Spacer(1, 12))
    
    story.append(Paragraph("3. Service Level Agreement (SLA)", h1_style))
    story.append(Paragraph("3.1 Standard of care.", normal_style))
    story.append(Paragraph("3.5 Incident Response Times. Provider shall respond to incidents according to the following SLA table:", normal_style))
    story.append(Spacer(1, 12))
    
    data = [
        ['Severity', 'Response Time', 'Resolution Time'],
        ['Severity 1 (Critical)', '1h', '8h'],
        ['Severity 2 (High)', '4h', '24h'],
        ['Severity 3 (Low)', '8h', '72h']
    ]
    t = Table(data, colWidths=[150, 100, 100])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.grey),
        ('TEXTCOLOR', (0,0), (-1,0), colors.whitesmoke),
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('BOTTOMPADDING', (0,0), (-1,0), 12),
        ('BACKGROUND', (0,1), (-1,-1), colors.beige),
        ('GRID', (0,0), (-1,-1), 1, colors.black),
    ]))
    story.append(t)
    story.append(Spacer(1, 12))
    
    story.append(Paragraph("5. Payment Terms", h1_style))
    story.append(Paragraph("5.1 Invoicing.", normal_style))
    story.append(Paragraph("5.2 Invoices are payable within thirty (30) days of receipt.", normal_style))
    story.append(Spacer(1, 12))
    
    story.append(Paragraph("7. Liability", h1_style))
    story.append(Paragraph("7.1 Indirect Damages.", normal_style))
    story.append(Paragraph("7.2 Limitation of Liability. In no event shall either party's aggregate liability exceed the fees paid in the twelve (12) months preceding the claim.", normal_style))
    story.append(Spacer(1, 12))
    
    story.append(Paragraph("9. Termination", h1_style))
    story.append(Paragraph("9.1 Termination for Convenience. Either party may terminate upon ninety (90) days written notice.", normal_style))
    story.append(Spacer(1, 12))
    
    story.append(Paragraph("11. General Provisions", h1_style))
    story.append(Paragraph("11.4 Governing Law. This Agreement shall be governed by the laws of the State of Delaware.", normal_style))
    
    doc.build(story)

def generate_nda(filepath):
    doc = SimpleDocTemplate(filepath, pagesize=letter)
    styles = getSampleStyleSheet()
    
    title_style = styles['Title']
    h1_style = styles['Heading1']
    normal_style = styles['Normal']
    
    story = []
    
    story.append(Paragraph("Mutual Non-Disclosure Agreement", title_style))
    story.append(Spacer(1, 12))
    
    story.append(Paragraph("1. Confidential Information", h1_style))
    story.append(Paragraph("1.1 Definition. 'Confidential Information' means any non-public information disclosed by one party to the other. It does not include information that:", normal_style))
    story.append(Paragraph("1.1(a) is or becomes publicly available without breach;", normal_style))
    story.append(Paragraph("1.1(b) was known to the receiving party prior to disclosure;", normal_style))
    story.append(Paragraph("1.1(c) is independently developed;", normal_style))
    story.append(Paragraph("1.1(d) is rightfully received from a third party.", normal_style))
    story.append(Spacer(1, 12))
    
    story.append(Paragraph("3. Term and Duration", h1_style))
    story.append(Paragraph("3.1 Agreement Term.", normal_style))
    story.append(Paragraph("3.2 The obligations of confidentiality shall survive for five (5) years from the date of disclosure.", normal_style))
    story.append(Spacer(1, 12))
    
    story.append(Paragraph("6. Return of Materials", h1_style))
    story.append(Paragraph("6.1 Upon termination or written request, receiving party must ensure the return or destruction of materials containing Confidential Information.", normal_style))
    
    doc.build(story)

if __name__ == "__main__":
    out_dir = os.path.join(os.path.dirname(__file__), "..", "data", "demo")
    os.makedirs(out_dir, exist_ok=True)
    
    generate_msa(os.path.join(out_dir, "MSA_AcmeCorp_v3.pdf"))
    generate_nda(os.path.join(out_dir, "NDA_Mutual_2026.pdf"))
    print(f"Generated demo PDFs in {out_dir}")
