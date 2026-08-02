import os
import csv
import io
import pandas as pd
from datetime import datetime
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, HRFlowable

def generate_pdf_report(feedback_obj, filepath):
    """
    Generates a beautiful individual feedback PDF report using ReportLab.
    """
    doc = SimpleDocTemplate(
        filepath,
        pagesize=A4,
        rightMargin=36,
        leftMargin=36,
        topMargin=36,
        bottomMargin=36
    )
    
    story = []
    styles = getSampleStyleSheet()
    
    # Custom styles
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Heading1'],
        fontSize=20,
        leading=24,
        textColor=colors.HexColor('#2563EB'),
        spaceAfter=6,
        fontName='Helvetica-Bold'
    )
    
    subtitle_style = ParagraphStyle(
        'DocSubtitle',
        parent=styles['Normal'],
        fontSize=11,
        textColor=colors.HexColor('#64748B'),
        spaceAfter=15
    )
    
    section_heading = ParagraphStyle(
        'SectionHeading',
        parent=styles['Heading2'],
        fontSize=14,
        leading=18,
        textColor=colors.HexColor('#1E293B'),
        spaceBefore=12,
        spaceAfter=8,
        fontName='Helvetica-Bold'
    )
    
    body_bold = ParagraphStyle(
        'BodyBold',
        parent=styles['Normal'],
        fontSize=10,
        fontName='Helvetica-Bold',
        textColor=colors.HexColor('#334155')
    )
    
    body_normal = ParagraphStyle(
        'BodyNormal',
        parent=styles['Normal'],
        fontSize=10,
        textColor=colors.HexColor('#475569')
    )

    # Header Title
    story.append(Paragraph("Individual Feedback Evaluation Report", title_style))
    story.append(Paragraph(f"Smart QR-Based Live Feedback System • Generated on {datetime.now().strftime('%Y-%m-%d %H:%M')}", subtitle_style))
    story.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor('#2563EB'), spaceAfter=15))

    # Details Table
    session = feedback_obj.session
    participant = feedback_obj.participant

    info_data = [
        [
            Paragraph("<b>Participant Name:</b>", body_bold), Paragraph(participant.full_name, body_normal),
            Paragraph("<b>Overall Score:</b>", body_bold), Paragraph(f"<b><font color='#2563EB'>{feedback_obj.overall_score}%</font></b>", body_normal)
        ],
        [
            Paragraph("<b>Enrollment No:</b>", body_bold), Paragraph(participant.enrollment_no or "N/A", body_normal),
            Paragraph("<b>Performance Label:</b>", body_bold), Paragraph(f"<b>{feedback_obj.performance_label}</b>", body_normal)
        ],
        [
            Paragraph("<b>Session Title:</b>", body_bold), Paragraph(session.title, body_normal),
            Paragraph("<b>Faculty Name:</b>", body_bold), Paragraph(session.faculty_name, body_normal)
        ],
        [
            Paragraph("<b>Department:</b>", body_bold), Paragraph(f"{session.department} ({session.subject})", body_normal),
            Paragraph("<b>Submission Date:</b>", body_bold), Paragraph(feedback_obj.submitted_at.strftime('%Y-%m-%d %H:%M'), body_normal)
        ]
    ]

    info_table = Table(info_data, colWidths=[110, 150, 110, 150])
    info_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#F8FAFC')),
        ('BOX', (0,0), (-1,-1), 1, colors.HexColor('#E2E8F0')),
        ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor('#E2E8F0')),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
    ]))
    story.append(info_table)
    story.append(Spacer(1, 15))

    # Answers Section
    story.append(Paragraph("Question Breakdown & Evaluation", section_heading))

    q_table_data = [
        [Paragraph("<b>#</b>", body_bold), Paragraph("<b>Question</b>", body_bold), Paragraph("<b>Answer / Response</b>", body_bold), Paragraph("<b>Rating Score</b>", body_bold)]
    ]

    for idx, ans in enumerate(feedback_obj.answers, start=1):
        q_text = ans.question.question_text if ans.question else "Question"
        rating_disp = f"{ans.rating_percentage:.0f}% ({ans.rating_value}/5)" if ans.rating_percentage is not None else "N/A"
        ans_disp = ans.answer_text if ans.answer_text else "-"
        
        q_table_data.append([
            Paragraph(str(idx), body_normal),
            Paragraph(q_text, body_normal),
            Paragraph(ans_disp, body_normal),
            Paragraph(rating_disp, body_bold)
        ])

    q_table = Table(q_table_data, colWidths=[25, 240, 160, 95])
    q_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#2563EB')),
        ('TEXTCOLOR', (0,0), (-1,0), colors.white),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#CBD5E1')),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#F8FAFC')]),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
    ]))
    story.append(q_table)

    story.append(Spacer(1, 20))
    story.append(Paragraph("<i>This is an official computer-generated feedback evaluation report.</i>", subtitle_style))
    
    doc.build(story)
    return filepath

def export_feedbacks_to_excel(feedbacks):
    """
    Exports feedback records to an Excel workbook byte stream using pandas / openpyxl.
    """
    data = []
    for f in feedbacks:
        data.append({
            'Feedback ID': f.id,
            'Session Title': f.session.title,
            'Faculty Name': f.session.faculty_name,
            'Department': f.session.department,
            'Participant Name': f.participant.full_name,
            'Enrollment No': f.participant.enrollment_no or 'N/A',
            'Overall Score (%)': f.overall_score,
            'Performance Label': f.performance_label,
            'Submission Date': f.submitted_at.strftime('%Y-%m-%d %H:%M:%S')
        })
    
    df = pd.DataFrame(data)
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Feedback Reports')
    output.seek(0)
    return output

def export_feedbacks_to_csv(feedbacks):
    """
    Exports feedback records to a CSV string buffer.
    """
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        'Feedback ID', 'Session Title', 'Faculty Name', 'Department',
        'Participant Name', 'Enrollment No', 'Overall Score (%)',
        'Performance Label', 'Submission Date'
    ])
    for f in feedbacks:
        writer.writerow([
            f.id,
            f.session.title,
            f.session.faculty_name,
            f.session.department,
            f.participant.full_name,
            f.participant.enrollment_no or 'N/A',
            f.overall_score,
            f.performance_label,
            f.submitted_at.strftime('%Y-%m-%d %H:%M:%S')
        ])
    return output.getvalue()
