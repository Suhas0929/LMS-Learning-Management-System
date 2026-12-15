import io
from reportlab.lib import colors
from reportlab.lib.pagesizes import landscape, A4
from reportlab.pdfgen import canvas


def build_certificate_pdf(
    student_name: str,
    student_code: str,
    course_title: str,
    final_score: float,
    issued_date: str,
    verification_id: str,
) -> bytes:
    """Generate a downloadable LMS Course Completion Certificate PDF."""
    buffer = io.BytesIO()
    width, height = landscape(A4)
    c = canvas.Canvas(buffer, pagesize=landscape(A4))

    # Background & Border
    c.setFillColor(colors.HexColor("#F8FAFC"))
    c.rect(0, 0, width, height, fill=1, stroke=0)

    c.setStrokeColor(colors.HexColor("#2563EB"))
    c.setLineWidth(6)
    c.rect(24, 24, width - 48, height - 48, fill=0, stroke=1)

    c.setStrokeColor(colors.HexColor("#F59E0B"))
    c.setLineWidth(2)
    c.rect(36, 36, width - 72, height - 72, fill=0, stroke=1)

    # Brand Header
    c.setFillColor(colors.HexColor("#0F172A"))
    c.setFont("Helvetica-Bold", 24)
    c.drawCentredString(width / 2, height - 88, "LMS – LEARNING MANAGEMENT SYSTEM")

    c.setFillColor(colors.HexColor("#2563EB"))
    c.setFont("Helvetica-Bold", 12)
    c.drawCentredString(width / 2, height - 110, "LEARN. PRACTICE. ACHIEVE.")

    # Certificate Title
    c.setFillColor(colors.HexColor("#0F172A"))
    c.setFont("Helvetica-Bold", 34)
    c.drawCentredString(width / 2, height - 170, "CERTIFICATE OF COMPLETION")

    c.setFillColor(colors.HexColor("#475569"))
    c.setFont("Helvetica", 14)
    c.drawCentredString(width / 2, height - 210, "This is proudly presented to")

    # Student Name
    c.setFillColor(colors.HexColor("#2563EB"))
    c.setFont("Helvetica-Bold", 30)
    c.drawCentredString(width / 2, height - 255, student_name)

    c.setFillColor(colors.HexColor("#64748B"))
    c.setFont("Helvetica", 12)
    c.drawCentredString(width / 2, height - 278, f"Student ID: {student_code}")

    # Course Details
    c.setFillColor(colors.HexColor("#334155"))
    c.setFont("Helvetica", 14)
    c.drawCentredString(width / 2, height - 320, "for successfully completing the curriculum and assessments of")

    c.setFillColor(colors.HexColor("#0F172A"))
    c.setFont("Helvetica-Bold", 22)
    c.drawCentredString(width / 2, height - 355, course_title)

    c.setFillColor(colors.HexColor("#16A34A"))
    c.setFont("Helvetica-Bold", 13)
    c.drawCentredString(width / 2, height - 385, f"Verified Mastery Score: {final_score:.1f}%")

    # Footer Metadata
    c.setStrokeColor(colors.HexColor("#CBD5E1"))
    c.setLineWidth(1)
    c.line(80, 110, 270, 110)
    c.line(width - 270, 110, width - 80, 110)

    c.setFillColor(colors.HexColor("#0F172A"))
    c.setFont("Helvetica-Bold", 11)
    c.drawCentredString(175, 92, f"Issued: {issued_date[:10]}")
    c.drawCentredString(width - 175, 92, "LMS Academic Board")

    c.setFillColor(colors.HexColor("#64748B"))
    c.setFont("Helvetica", 10)
    c.drawCentredString(width / 2, 65, f"Verification ID: {verification_id}")

    c.showPage()
    c.save()
    return buffer.getvalue()


def build_lesson_notes_pdf(lesson: dict, course_title: str) -> bytes:
    """Generate downloadable structured PDF study notes for any LMS lesson."""
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.utils import simpleSplit

    buffer = io.BytesIO()
    width, height = A4
    c = canvas.Canvas(buffer, pagesize=A4)

    y = height - 55

    def ensure_space(needed: int = 40):
        nonlocal y
        if y < needed:
            c.showPage()
            y = height - 55

    def draw_heading(text: str, size: int = 12, color: str = "#2563EB"):
        nonlocal y
        ensure_space(60)
        c.setFillColor(colors.HexColor(color))
        c.setFont("Helvetica-Bold", size)
        c.drawString(48, y, text)
        y -= size + 6

    def draw_body(text: str, font: str = "Helvetica", size: int = 10, color: str = "#1E293B"):
        nonlocal y
        if not text:
            return
        c.setFillColor(colors.HexColor(color))
        c.setFont(font, size)
        for paragraph in str(text).splitlines():
            lines = simpleSplit(paragraph or " ", font, size, width - 96)
            for line in lines:
                ensure_space(45)
                c.drawString(48, y, line)
                y -= size + 4
        y -= 6

    c.setFillColor(colors.HexColor("#0F172A"))
    c.setFont("Helvetica-Bold", 11)
    c.drawString(48, y, "LMS – LEARNING MANAGEMENT SYSTEM | FREE STUDY NOTES")
    y -= 20

    c.setFillColor(colors.HexColor("#2563EB"))
    c.setFont("Helvetica-Bold", 18)
    c.drawString(48, y, str(lesson.get("title", "Lesson Notes"))[:70])
    y -= 18
    c.setFillColor(colors.HexColor("#64748B"))
    c.setFont("Helvetica", 10)
    c.drawString(48, y, f"Course: {course_title}")
    y -= 24

    sections = [
        ("Definition", lesson.get("definition_txt")),
        ("Detailed Explanation", lesson.get("explanation_txt")),
        ("Key Features", lesson.get("features_txt")),
        ("Advantages", lesson.get("advantages_txt")),
        ("Disadvantages & Limitations", lesson.get("disadv_txt")),
        ("Types / Variants", lesson.get("types_txt")),
        ("Practical Examples", lesson.get("examples_txt")),
        ("Important Points", lesson.get("important_pts")),
        ("Interview Questions", lesson.get("interview_qs")),
        ("Hands-On Practice Exercise", lesson.get("practice_ex")),
    ]
    for title, content in sections:
        if content:
            draw_heading(title)
            draw_body(content)

    if lesson.get("code_snippet"):
        draw_heading("Code Example", color="#0F172A")
        draw_body(lesson.get("code_snippet"), font="Courier", size=9, color="#0F172A")

    if lesson.get("expected_output"):
        draw_heading("Expected Output", color="#16A34A")
        draw_body(lesson.get("expected_output"), font="Courier", size=9, color="#16A34A")

    c.save()
    return buffer.getvalue()
