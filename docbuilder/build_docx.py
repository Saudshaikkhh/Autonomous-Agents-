import os
import re
import logging
from typing import Dict, List, Tuple
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls

logger = logging.getLogger(__name__)

# Design Tokens (Professional Navy Palette)
COLOR_PRIMARY = RGBColor(27, 54, 93)      # Dark Navy (#1B365D)
HEX_PRIMARY = "1B365D"
COLOR_SECONDARY = RGBColor(92, 118, 141)  # Slate Gray (#5C768D)
HEX_SECONDARY = "5C768D"
COLOR_TEXT = RGBColor(51, 51, 51)         # Charcoal/Dark Gray (#333333)
COLOR_MUTED = RGBColor(120, 120, 120)     # Light Gray (#787878)
HEX_LIGHT_BG = "F4F6F8"                  # Very Light Blue-Gray for table headers

def set_cell_background(cell, hex_color: str):
    """Sets the background color of a table cell using XML manipulation."""
    shading_elm = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    cell._tc.get_or_add_tcPr().append(shading_elm)

def parse_markdown_table(block_text: str) -> Tuple[List[str], List[List[str]]]:
    """
    Parses a markdown table into headers and rows.
    Returns (headers, rows).
    """
    lines = [line.strip() for line in block_text.strip().split("\n") if line.strip()]
    headers = []
    rows = []
    
    for idx, line in enumerate(lines):
        # Must start and end with |
        if not (line.startswith("|") and line.endswith("|")):
            continue
            
        # Split and remove empty outer elements
        cells = [c.strip() for c in line.split("|")[1:-1]]
        
        # Skip separator row (e.g., |---|---|)
        if idx == 1 and all(re.match(r"^:?-+:?$", c) for c in cells):
            continue
            
        if not headers:
            headers = cells
        else:
            rows.append(cells)
            
    return headers, rows

def is_markdown_table(block_text: str) -> bool:
    """Checks if the given text block is a markdown table."""
    lines = [l.strip() for l in block_text.strip().split("\n") if l.strip()]
    if len(lines) < 2:
        return False
    # Check if first line and second line match table characteristics
    first_line_ok = lines[0].startswith("|") and lines[0].endswith("|")
    second_line_ok = lines[1].startswith("|") and lines[1].endswith("|") and "-" in lines[1]
    return first_line_ok and second_line_ok

def add_styled_paragraph(doc, text: str, style_name: str = 'Normal') -> None:
    """Adds a standard paragraph with uniform formatting rules."""
    p = doc.add_paragraph(style=style_name)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.15
    
    # Process basic markdown inline styles: bold (**text**) and italic (*text*)
    parts = re.split(r"(\*\*.*?\*\*|\*.*?\*)", text)
    for part in parts:
        if part.startswith("**") and part.endswith("**"):
            run = p.add_run(part[2:-2])
            run.bold = True
            run.font.color.rgb = COLOR_TEXT
        elif part.startswith("*") and part.endswith("*"):
            run = p.add_run(part[1:-1])
            run.italic = True
            run.font.color.rgb = COLOR_TEXT
        else:
            run = p.add_run(part)
            run.font.color.rgb = COLOR_TEXT
            
        run.font.name = 'Arial'
        run.font.size = Pt(11)

def build_document(
    title: str,
    document_type: str,
    sections: Dict[str, str],
    output_dir: str = "output"
) -> str:
    """
    Creates and saves a Microsoft Word (.docx) document based on the plan and section contents.
    Returns the absolute path to the generated document.
    """
    # Ensure output directory exists
    os.makedirs(output_dir, exist_ok=True)
    
    doc = Document()
    
    # 1. Page Margins (1 inch on all sides)
    for sec in doc.sections:
        sec.top_margin = Inches(1.0)
        sec.bottom_margin = Inches(1.0)
        sec.left_margin = Inches(1.0)
        sec.right_margin = Inches(1.0)
        
    # 2. Cover / Header Page Layout
    # Large Document Title
    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p_title.paragraph_format.space_before = Pt(24)
    p_title.paragraph_format.space_after = Pt(4)
    run_title = p_title.add_run(title)
    run_title.font.name = 'Arial'
    run_title.font.size = Pt(26)
    run_title.font.bold = True
    run_title.font.color.rgb = COLOR_PRIMARY
    
    # Subtitle / Document Type
    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p_sub.paragraph_format.space_after = Pt(24)
    run_sub = p_sub.add_run(f"{document_type} | AutoDocAgent Autonomous Deliverable")
    run_sub.font.name = 'Arial'
    run_sub.font.size = Pt(12)
    run_sub.font.italic = True
    run_sub.font.color.rgb = COLOR_SECONDARY
    
    # Add a horizontal separator line (using border XML or simple text line)
    p_sep = doc.add_paragraph()
    p_sep.paragraph_format.space_after = Pt(24)
    run_sep = p_sep.add_run("―" * 50)
    run_sep.font.color.rgb = COLOR_SECONDARY
    
    # 3. Add Sections
    for section_title, content in sections.items():
        # Clean up double title tags if LLM repeated them
        cleaned_title = re.sub(r"^(#+\s*|\d+\.\s*)", "", section_title).strip()
        
        # Add Section Heading
        h = doc.add_heading(level=1)
        h.paragraph_format.space_before = Pt(18)
        h.paragraph_format.space_after = Pt(8)
        h.paragraph_format.keep_with_next = True
        
        run_h = h.add_run(cleaned_title)
        run_h.font.name = 'Arial'
        run_h.font.size = Pt(16)
        run_h.font.bold = True
        run_h.font.color.rgb = COLOR_PRIMARY
        
        # Split content into blocks (paragraphs/lists/tables)
        # Replacing carriage returns and splitting by double newlines
        blocks = content.replace("\r", "").split("\n\n")
        
        for block in blocks:
            block = block.strip()
            if not block:
                continue
                
            # Case 1: Markdown Table
            if is_markdown_table(block):
                try:
                    headers, rows = parse_markdown_table(block)
                    if headers:
                        num_cols = len(headers)
                        # Create table. doc.add_table uses 1-indexed rows
                        table = doc.add_table(rows=len(rows) + 1, cols=num_cols)
                        table.style = 'Table Grid'
                        
                        # Style headers
                        hdr_cells = table.rows[0].cells
                        for col_idx, header_text in enumerate(headers):
                            hdr_cells[col_idx].text = "" # Clear default
                            p_hdr = hdr_cells[col_idx].paragraphs[0]
                            p_hdr.paragraph_format.space_after = Pt(2)
                            p_hdr.paragraph_format.space_before = Pt(2)
                            run_hdr = p_hdr.add_run(header_text)
                            run_hdr.font.name = 'Arial'
                            run_hdr.font.bold = True
                            run_hdr.font.size = Pt(10.5)
                            run_hdr.font.color.rgb = RGBColor(255, 255, 255) # White text
                            
                            # Set primary color background for header cells
                            set_cell_background(hdr_cells[col_idx], HEX_PRIMARY)
                            
                        # Add data rows
                        for row_idx, row_data in enumerate(rows):
                            row_cells = table.rows[row_idx + 1].cells
                            # Padding row data if LLM missed columns
                            while len(row_data) < num_cols:
                                row_data.append("")
                            for col_idx, cell_value in enumerate(row_data[:num_cols]):
                                row_cells[col_idx].text = "" # Clear default
                                p_cell = row_cells[col_idx].paragraphs[0]
                                p_cell.paragraph_format.space_after = Pt(2)
                                p_cell.paragraph_format.space_before = Pt(2)
                                run_cell = p_cell.add_run(cell_value)
                                run_cell.font.name = 'Arial'
                                run_cell.font.size = Pt(10)
                                run_cell.font.color.rgb = COLOR_TEXT
                                
                                # Alternating row colors for professional look
                                if row_idx % 2 == 1:
                                    set_cell_background(row_cells[col_idx], HEX_LIGHT_BG)
                                    
                        # Add space after table
                        p_space = doc.add_paragraph()
                        p_space.paragraph_format.space_after = Pt(12)
                except Exception as ex:
                    logger.error(f"Failed to build table for block: {ex}")
                    # Fallback: write raw table text as paragraphs
                    add_styled_paragraph(doc, block)
                    
            # Case 2: List Items (Bullets or Numbered)
            elif block.startswith("- ") or block.startswith("* ") or re.match(r"^\d+\.\s", block):
                lines = block.split("\n")
                for line in lines:
                    line = line.strip()
                    if not line:
                        continue
                    if line.startswith("- ") or line.startswith("* "):
                        text_val = line[2:].strip()
                        add_styled_paragraph(doc, text_val, style_name='List Bullet')
                    elif re.match(r"^\d+\.\s", line):
                        match_num = re.match(r"^(\d+)\.\s(.*)", line)
                        text_val = match_num.group(2).strip()
                        # Word handles List Number styles
                        add_styled_paragraph(doc, text_val, style_name='List Number')
                    else:
                        add_styled_paragraph(doc, line)
                        
            # Case 3: Heading 3 (starts with ###)
            elif block.startswith("### "):
                text_val = block[4:].strip()
                add_styled_paragraph(doc, f"**{text_val}**")
                
            # Case 4: General Text Paragraph
            else:
                add_styled_paragraph(doc, block)
                
    # 4. Save file with a slugified name and timestamp
    slug = re.sub(r'[^a-zA-Z0-9]', '_', title.lower())
    # Strip double underscores
    slug = re.sub(r'_{2,}', '_', slug).strip('_')
    filename = f"{slug}.docx"
    filepath = os.path.join(output_dir, filename)
    
    doc.save(filepath)
    logger.info(f"Successfully generated document at: {filepath}")
    return os.path.abspath(filepath)
