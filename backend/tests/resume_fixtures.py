"""Helpers that build real (parseable) PDF and DOCX resumes for tests."""
import io


def make_pdf(lines):
    """Build a minimal single-page text PDF with a correct xref table."""
    def esc(s):
        return s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

    content = "BT /F1 11 Tf 50 800 Td 14 TL\n" + "\n".join(f"({esc(l)}) Tj T*" for l in lines) + "\nET"
    objs = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R "
        "/Resources << /Font << /F1 5 0 R >> >> >>",
        f"<< /Length {len(content)} >>\nstream\n{content}\nendstream",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for i, body in enumerate(objs, 1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n{body}\nendobj\n".encode("latin-1")
    xref = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode()
    for off in offsets:
        out += f"{off:010d} 00000 n \n".encode()
    out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF".encode()
    return bytes(out)


def make_docx(lines):
    from docx import Document
    doc = Document()
    for line in lines:
        doc.add_paragraph(line)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def blank_pdf():
    """A valid PDF with no text layer (stand-in for a scanned resume)."""
    from pypdf import PdfWriter
    w = PdfWriter()
    w.add_blank_page(width=595, height=842)
    buf = io.BytesIO()
    w.write(buf)
    return buf.getvalue()


GOOD_LINES = [
    "Asha Rao", "asha.rao@example.com | +91 98765 43210", "",
    "Summary", "Computer Science student focused on backend development.", "",
    "Education", "B.Tech Computer Science, Pondicherry University, 2027", "",
    "Technical Skills", "Python, Java, C++, SQL, Git, GitHub, FastAPI, React, Docker, REST API, CI/CD, Linux", "",
    "Projects", "Library Manager - built a REST API with FastAPI and PostgreSQL, reduced query time by 40%.", "",
    "Experience", "Software intern at Acme Labs - improved CI/CD pipeline using Docker and Git.",
]
