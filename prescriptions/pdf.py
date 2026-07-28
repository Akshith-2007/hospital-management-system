import io

from django.core.files.base import ContentFile
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.platypus import (
    Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle,
)
from reportlab.lib.styles import getSampleStyleSheet


def build_prescription_pdf(prescription):
    """Renders the prescription to a PDF and saves it onto prescription.pdf_file."""
    visit = prescription.visit
    patient = visit.patient
    styles = getSampleStyleSheet()
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=20 * mm, bottomMargin=20 * mm)
    elements = []

    elements.append(Paragraph("Hospital App — Prescription", styles['Title']))
    elements.append(Spacer(1, 8))
    elements.append(Paragraph(f"Token: <b>{visit.token_number}</b>", styles['Normal']))
    elements.append(Paragraph(f"Date: {visit.visit_date}", styles['Normal']))
    elements.append(Paragraph(f"Patient: {patient.full_name} ({patient.get_gender_display() or '—'})", styles['Normal']))
    elements.append(Paragraph(f"Doctor: {prescription.doctor}", styles['Normal']))
    elements.append(Paragraph(f"Department: {visit.department}", styles['Normal']))
    elements.append(Spacer(1, 12))

    if visit.diagnosis_notes:
        elements.append(Paragraph("<b>Diagnosis</b>", styles['Heading3']))
        elements.append(Paragraph(visit.diagnosis_notes.replace('\n', '<br/>'), styles['Normal']))
        elements.append(Spacer(1, 10))

    elements.append(Paragraph("<b>Medicines</b>", styles['Heading3']))
    data = [["Medicine", "Dosage", "Frequency", "Duration", "Instructions"]]
    for med in prescription.medicines.all():
        data.append([med.name, med.dosage, med.frequency, med.duration, med.instructions])
    if len(data) == 1:
        data.append(["—", "", "", "", ""])
    table = Table(data, colWidths=[95, 65, 75, 65, 130])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1565c0')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
    ]))
    elements.append(table)

    if prescription.notes:
        elements.append(Spacer(1, 12))
        elements.append(Paragraph("<b>Notes</b>", styles['Heading3']))
        elements.append(Paragraph(prescription.notes.replace('\n', '<br/>'), styles['Normal']))

    doc.build(elements)
    buffer.seek(0)
    filename = f"prescription_{visit.token_number.replace('/', '-')}.pdf"
    prescription.pdf_file.save(filename, ContentFile(buffer.read()), save=True)
    return prescription.pdf_file
