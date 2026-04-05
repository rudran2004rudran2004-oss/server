"""Payroll PDF report builder (reportlab version)."""
import io, os, random
from datetime import datetime
import pandas as pd
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak

DARK_BLUE  = colors.HexColor('#1a3c6e')
WHITE      = colors.white
GREY_BG    = colors.HexColor('#f5f7fa')


def build_payroll_pdf(upload_dir='uploads'):
    """Build an in-memory PDF from the latest CSV in upload_dir."""
    try:
        files = [f for f in os.listdir(upload_dir) if f.endswith('.csv')]
    except FileNotFoundError:
        return None, f"Upload dir '{upload_dir}' not found."
    if not files:
        return None, 'No CSV files found.'

    latest = max(files, key=lambda f: os.path.getmtime(os.path.join(upload_dir, f)))
    df = pd.read_csv(os.path.join(upload_dir, latest), low_memory=False)

    if 'gross_salary' not in df.columns:
        return None, "CSV missing 'gross_salary' column."

    df['gross_salary'] = (
        df['gross_salary'].astype(str).str.replace(r'[^\d]', '', regex=True).astype(int)
    )

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4,
                             leftMargin=1.5*cm, rightMargin=1.5*cm,
                             topMargin=1.5*cm, bottomMargin=1.5*cm)
    styles = getSampleStyleSheet()
    story  = []

    # Title
    story.append(Paragraph('<b>Quantum Payroll Report</b>',
                            ParagraphStyle('T', parent=styles['Title'],
                                           fontSize=20, textColor=DARK_BLUE)))
    story.append(Spacer(1, 0.4*cm))
    story.append(Paragraph(f'Generated: {datetime.now().strftime("%Y-%m-%d %H:%M")} | Source: {latest}',
                            styles['Normal']))
    story.append(Spacer(1, 0.8*cm))

    # Summary
    sample = df.sample(min(200, len(df)), random_state=42)[['gross_salary']].copy()
    summary = [
        ['Total Employees', f'{len(df):,}'],
        ['Total Payroll',   f'₹{df["gross_salary"].sum():,}'],
        ['Avg Salary',      f'₹{int(df["gross_salary"].mean()):,}'],
        ['Report Date',     datetime.now().strftime('%Y-%m-%d')],
    ]
    t = Table(summary, colWidths=[8*cm, 8*cm])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (0,-1), DARK_BLUE),
        ('TEXTCOLOR',  (0,0), (0,-1), WHITE),
        ('FONTNAME',   (0,0), (-1,-1), 'Helvetica'),
        ('FONTSIZE',   (0,0), (-1,-1), 11),
        ('PADDING',    (0,0), (-1,-1), 8),
        ('GRID',       (0,0), (-1,-1), 0.5, colors.HexColor('#c0cfe0')),
        ('ROWBACKGROUNDS', (1,0), (1,-1), [GREY_BG, WHITE]),
    ]))
    story.append(t)
    story.append(PageBreak())

    doc.build(story)
    buf.seek(0)
    fname = f'Quantum_report_{datetime.now().strftime("%Y%m%d_%H%M%S")}.pdf'
    return buf, fname
