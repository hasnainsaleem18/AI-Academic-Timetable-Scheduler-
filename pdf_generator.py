import os
from datetime import datetime
from typing import Dict, List, Tuple, Any, Optional
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from config import get_config_value

def generate_schedule_pdf(schedule_data: List[Dict], filename: str = "schedule.pdf", 
                         view_type: str = "general", entity_name: Optional[str] = None) -> Tuple[bool, Optional[str]]:
    """Generate PDF report of a schedule"""
    try:
        # Create PDF document
        pdf_path = os.path.join(os.getcwd(), filename)
        doc = SimpleDocTemplate(
            pdf_path,
            pagesize=A4,
            rightMargin=0.5*inch,
            leftMargin=0.5*inch,
            topMargin=0.5*inch,
            bottomMargin=0.5*inch
        )
        
        # Get styles
        styles = getSampleStyleSheet()
        title_style = styles['Heading1']
        subtitle_style = styles['Heading2']
        normal_style = styles['Normal']
        
        # Get PDF configuration
        header_bg_color = get_config_value("pdf_output", "color_scheme", {}).get("header_bg", "#D9E1F2")
        alternate_row_color = get_config_value("pdf_output", "color_scheme", {}).get("alternate_row", "#F0F0F0")
        include_institution_header = get_config_value("pdf_output", "include_institution_header", True)
        include_timestamp = get_config_value("pdf_output", "include_timestamp", True)
        
        # Convert hex colors to ReportLab colors
        try:
            header_bg_color = colors.HexColor(header_bg_color)
        except:
            header_bg_color = colors.lavender
            
        try:
            alternate_row_color = colors.HexColor(alternate_row_color)
        except:
            alternate_row_color = colors.whitesmoke
        
        # Create elements for PDF
        elements = []
        
        # Add institution information if configured
        if include_institution_header:
            institution_name = get_config_value("institution", "name", "Academic Institution")
            institution_address = get_config_value("institution", "address", "")
            academic_year = get_config_value("institution", "academic_year", "")
            
            elements.append(Paragraph(institution_name, title_style))
            
            if institution_address:
                elements.append(Paragraph(institution_address, normal_style))
                
            if academic_year:
                elements.append(Paragraph(f"Academic Year: {academic_year}", normal_style))
            
            elements.append(Spacer(1, 0.2*inch))
        
        # Add title based on view type
        if view_type == "teacher" and entity_name:
            title = f"Teacher Schedule: {entity_name}"
        elif view_type == "student" and entity_name:
            title = f"Student Schedule: {entity_name}"
        else:
            title = "Academic Schedule"
            
        elements.append(Paragraph(title, subtitle_style))
        
        # Add timestamp if configured
        if include_timestamp:
            current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            elements.append(Paragraph(f"Generated: {current_time}", normal_style))
            
        elements.append(Spacer(1, 0.2*inch))
        
        # Prepare data for table
        if view_type == "teacher":
            columns = ["Time", "Course", "Room"]
        elif view_type == "student":
            columns = ["Time", "Course", "Room", "Teacher"]
        else:
            columns = ["Time", "Course", "Room", "Teacher"]
            
        table_data = [columns]  # Header row
        
        # Sort schedule data by time
        sorted_schedule = sorted(schedule_data, key=lambda x: x["Time"])
        
        # Add data rows
        for entry in sorted_schedule:
            row = []
            for col in columns:
                row.append(entry.get(col, ""))
            table_data.append(row)
            
        # Create table
        schedule_table = Table(table_data, repeatRows=1)
        
        # Apply style
        table_style = [
            ('BACKGROUND', (0, 0), (-1, 0), header_bg_color),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ]
        
        # Add alternate row colors
        for i in range(1, len(table_data), 2):
            table_style.append(('BACKGROUND', (0, i), (-1, i), alternate_row_color))
            
        schedule_table.setStyle(TableStyle(table_style))
        elements.append(schedule_table)
        
        # Build PDF
        doc.build(elements)
        
        return True, pdf_path
        
    except Exception as e:
        print(f"Error generating PDF: {str(e)}")
        return False, None
