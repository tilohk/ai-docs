from io import BytesIO

from reportlab.pdfgen import canvas


def make_pdf(pages: list[str]) -> bytes:
    buffer = BytesIO()
    pdf = canvas.Canvas(buffer)
    for text in pages:
        y = 800
        for line in text.splitlines():
            pdf.drawString(50, y, line)
            y -= 15
        pdf.showPage()
    pdf.save()
    return buffer.getvalue()
