import os
from datetime import datetime

# Reportlab kutubxonasini import qilish
try:
    from reportlab.lib.pagesizes import letter
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False

def generate_weekly_kpi_pdf(residents_list, stats, output_path="kpi_report_weekly.pdf"):
    """
    Kompaniyadagi barcha rezidentlarning faoliyati, KPI va reyting ko'rsatkichlarini
    jamlab, chiroyli korporativ PDF hisobot faylini yaratadi.
    """
    if not REPORTLAB_AVAILABLE:
        # Agar Reportlab o'rnatilmagan bo'lsa, xatolik qaytaramiz
        print("XATO: reportlab kutubxonasi o'rnatilmagan. PDF yaratib bo'lmadi.")
        return False, "reportlab_not_found"

    try:
        # Hujjatni tayyorlash
        doc = SimpleDocTemplate(
            output_path,
            pagesize=letter,
            rightMargin=40,
            leftMargin=40,
            topMargin=40,
            bottomMargin=40
        )
        
        story = []
        styles = getSampleStyleSheet()
        
        # Maxsus stillarni yaratish
        title_style = ParagraphStyle(
            'CorpTitle',
            parent=styles['Heading1'],
            fontName='Helvetica-Bold',
            fontSize=22,
            leading=26,
            textColor=colors.HexColor('#0F172A'), # Deep Slate Blue
            alignment=TA_CENTER,
            spaceAfter=15
        )
        
        subtitle_style = ParagraphStyle(
            'CorpSubtitle',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=10,
            leading=12,
            textColor=colors.HexColor('#64748B'), # Muted Gray
            alignment=TA_CENTER,
            spaceAfter=30
        )
        
        section_heading = ParagraphStyle(
            'CorpSection',
            parent=styles['Heading2'],
            fontName='Helvetica-Bold',
            fontSize=14,
            leading=18,
            textColor=colors.HexColor('#1E3A8A'), # Navy Blue
            spaceBefore=15,
            spaceAfter=10
        )

        body_style = ParagraphStyle(
            'CorpBody',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=10,
            leading=14,
            textColor=colors.HexColor('#334155')
        )

        bold_body_style = ParagraphStyle(
            'CorpBoldBody',
            parent=body_style,
            fontName='Helvetica-Bold'
        )

        table_header_style = ParagraphStyle(
            'TableHeader',
            parent=styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=9,
            leading=11,
            textColor=colors.white,
            alignment=TA_LEFT
        )

        table_cell_style = ParagraphStyle(
            'TableCell',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=9,
            leading=11,
            textColor=colors.HexColor('#1E293B')
        )

        # 1. Kompaniya Logosi va Sarlavha
        story.append(Paragraph("WENTRIC CORPORATION", title_style))
        story.append(Paragraph(
            f"Employee Management System (WCEMS) v1.0 | Haftalik KPI va Obro' Hisoboti<br/>"
            f"Yaratilgan sana: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | Maxfiy va Ichki Foydalanish Uchun", 
            subtitle_style
        ))
        
        story.append(Spacer(1, 10))

        # 2. Umumiy Biznes Statistikasi (Bento Grid o'rniga chiroyli jadval ko'rinishida)
        story.append(Paragraph("1. TIZIM VA BIZNES STATISTIKASI", section_heading))
        
        stats_data = [
            [
                Paragraph("Faol Tasdiqlangan Xodimlar:", bold_body_style),
                Paragraph(str(stats.get('verified_residents', 0)), body_style),
                Paragraph("O'rtacha Ish Sifati (Reyting):", bold_body_style),
                Paragraph(f"{stats.get('average_rating', 0.0)} ball", body_style)
            ],
            [
                Paragraph("Mavjud Bo'sh Taklif Kodlari:", bold_body_style),
                Paragraph(str(stats.get('available_codes', 0)), body_style),
                Paragraph("Ishlatilgan Taklif Kodlari:", bold_body_style),
                Paragraph(str(stats.get('used_codes', 0)), body_style)
            ],
            [
                Paragraph("Simulyativ Jami Daromad (Revenue):", bold_body_style),
                Paragraph(f"${stats.get('total_revenue_simulated', 0)} USD", body_style),
                Paragraph("Tizim Statusi:", bold_body_style),
                Paragraph("ONLINE & MONITORING ON", body_style)
            ]
        ]
        
        stats_table = Table(stats_data, colWidths=[150, 110, 160, 110])
        stats_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#F8FAFC')),
            ('ALIGN', (0,0), (-1,-1), 'LEFT'),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ('PADDING', (0,0), (-1,-1), 8),
            ('LINEBELOW', (0,0), (-1,-1), 0.5, colors.HexColor('#E2E8F0')),
            ('BOX', (0,0), (-1,-1), 1, colors.HexColor('#E2E8F0')),
        ]))
        story.append(stats_table)
        story.append(Spacer(1, 20))

        # 3. Rezidentlar Ro'yxati Jadvali
        story.append(Paragraph("2. XODIMLAR KPI VA UNVON REYTINGI JADVALI", section_heading))
        
        # Jadval ustunlari: Telegram ID, F.I.Sh, Roli, Reyting, Unvoni (Milestones), Status
        headers = [
            Paragraph("Telegram ID", table_header_style),
            Paragraph("F.I.Sh (Ism-Familiya)", table_header_style),
            Paragraph("Tizim Roli", table_header_style),
            Paragraph("Karma Ball", table_header_style),
            Paragraph("Milestone (Unvon)", table_header_style),
            Paragraph("Status", table_header_style)
        ]
        
        table_rows = [headers]
        
        for res in residents_list:
            # Unvonlarni hisoblash
            rating = res.get('rating', 0)
            if rating >= 80:
                milestone = "Zumrad"
            elif rating >= 50:
                milestone = "Oltin"
            elif rating >= 25:
                milestone = "Kumush"
            elif rating >= 10:
                milestone = "Temir"
            else:
                milestone = "Boshlang'ich"

            # Anonim xodim bo'lsa ma'lumotni yashirish
            is_anon = res.get('is_anonymous', 0)
            display_name = "ANONIM REZIDENT" if is_anon == 1 else res.get('full_name', 'Ismsiz')
            display_role = res.get('role', 'Resident')
            display_id = str(res.get('telegram_id', 'ID yo'q'))
            
            # Agar anonim bo'lsa, faqat unvon va ID ko'rinishi lozim
            if is_anon == 1:
                display_role = "Yashirin"
            
            row = [
                Paragraph(display_id, table_cell_style),
                Paragraph(display_name, table_cell_style),
                Paragraph(display_role, table_cell_style),
                Paragraph(f"{rating} ball", table_cell_style),
                Paragraph(milestone, table_cell_style),
                Paragraph(res.get('status', 'Pending'), table_cell_style)
            ]
            table_rows.append(row)
        
        # Jadval kengliklarini belgilash (Jami 530px bo'lishi kerak letter sahifasi uchun margins bilan)
        col_widths = [90, 160, 80, 60, 80, 60]
        residents_table = Table(table_rows, colWidths=col_widths)
        residents_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1E293B')), # Dark Header
            ('ALIGN', (0,0), (-1,-1), 'LEFT'),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ('PADDING', (0,0), (-1,-1), 6),
            ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#CBD5E1')),
            ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#F1F5F9')]),
        ]))
        story.append(residents_table)
        
        story.append(Spacer(1, 25))
        
        # 4. Izoh va Tasdiqlash
        story.append(Paragraph("3. MUHIM QAYDLAR VA TUSHUNTIRIShLAR", section_heading))
        notice_text = (
            "<b>Milestone tizimi qoidalari:</b> 10+ ball olgan xodimga 'Temir', "
            "25+ ball olgan xodimga 'Kumush', 50+ ball olgan xodimga 'Oltin' va "
            "80+ ball olgan xodimga 'Zumrad' unvon nishoni avtomatik tarzda beriladi. "
            "Reyting pasayganda unvon ham pasayadi.<br/>"
            "Ushbu PDF hisoboti haftalik SQLite3 bazasi backup fayli bilan birgalikda "
            "boshqaruv panelida va Telegram administrativ guruhida saqlab boriladi."
        )
        story.append(Paragraph(notice_text, body_style))
        
        # Hujjatni qurish
        doc.build(story)
        return True, output_path
        
    except Exception as e:
        print(f"PDF hisobot qurishda xatolik yuz berdi: {str(e)}")
        return False, str(e)
