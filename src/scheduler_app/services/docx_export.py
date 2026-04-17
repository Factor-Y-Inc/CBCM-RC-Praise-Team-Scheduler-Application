"""DOCX export service for generating schedule documents."""

from pathlib import Path
from datetime import date
from typing import List, Dict, Optional, Tuple
from docx import Document
from docx.shared import Pt, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

from scheduler_app.services.docx_config import (
    Colors, FontSpecs, ColumnSpecs, RowHeights, BorderSpecs, PageSetup,
    CellPadding, Spacing, ExportConfig, get_page_orientation
)


class DocxExporter:
    """Generate DOCX schedule documents matching the layout specification."""
    
    def __init__(self, output_path: Path):
        """Initialize exporter with output path."""
        self.output_path = output_path
        self.document = None
        self.output_path.parent.mkdir(parents=True, exist_ok=True)
    
    def create_document(self) -> Document:
        """Create a new Document with proper page setup."""
        doc = Document()
        
        # Set page orientation
        section = doc.sections[0]
        section.page_width = PageSetup.PAGE_WIDTH
        section.page_height = PageSetup.PAGE_HEIGHT
        section.top_margin = PageSetup.MARGIN_TOP
        section.bottom_margin = PageSetup.MARGIN_BOTTOM
        section.left_margin = PageSetup.MARGIN_LEFT
        section.right_margin = PageSetup.MARGIN_RIGHT
        
        self.document = doc
        return doc
    
    def add_title(self, title: str, subtitle: Optional[str] = None) -> None:
        """Add title and optional subtitle to document."""
        if not self.document:
            raise ValueError("Document not initialized. Call create_document() first.")
        
        # Title
        title_para = self.document.add_paragraph(title)
        title_para.style = 'Heading 1'
        title_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        title_run = title_para.runs[0]
        title_run.font.size = Spacing.TITLE_SIZE
        title_run.font.bold = True
        title_run.font.name = FontSpecs.PRIMARY_FONT
        title_run.font.color.rgb = Colors.TEXT_PRIMARY
        
        # Subtitle
        if subtitle and ExportConfig.INCLUDE_SUBTITLE:
            subtitle_para = self.document.add_paragraph(subtitle)
            subtitle_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            subtitle_run = subtitle_para.runs[0]
            subtitle_run.font.size = Spacing.SUBTITLE_SIZE
            subtitle_run.font.italic = True
            subtitle_run.font.name = FontSpecs.PRIMARY_FONT
            subtitle_run.font.color.rgb = Colors.TEXT_PRIMARY
    
    def create_schedule_table(self, quarters: List[Dict]) -> None:
        """Create schedule table with all services, availability, and assignments.
        
        Args:
            quarters: List of quarter data dicts with 'month', 'services' keys
        """
        if not self.document:
            raise ValueError("Document not initialized.")
        
        # Create table with header row
        table = self.document.add_table(rows=1, cols=len(ColumnSpecs.COLUMN_HEADERS))
        table.style = 'Table Grid'
        
        # Format header row
        self._format_header_row(table.rows[0])
        
        # Add data rows from quarters
        for quarter in quarters:
            for service in quarter.get('services', []):
                row = table.add_row()
                self._format_data_row(row, service)
        
        # Set column widths
        for col_idx, width in enumerate(ColumnSpecs.WIDTHS):
            for row in table.rows:
                row.cells[col_idx].width = width
    
    def _format_header_row(self, header_row) -> None:
        """Format header row with yellow background and bold text."""
        for col_idx, cell in enumerate(header_row.cells):
            # Background color
            self._set_cell_background(cell, Colors.HEADER_FILL)
            
            # Text content
            cell.text = ColumnSpecs.COLUMN_HEADERS[col_idx]
            
            # Paragraph formatting
            para = cell.paragraphs[0]
            para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            
            # Font formatting
            for run in para.runs:
                run.font.size = FontSpecs.HEADER_SIZE
                run.font.bold = FontSpecs.HEADER_BOLD
                run.font.name = FontSpecs.PRIMARY_FONT
                run.font.color.rgb = FontSpecs.HEADER_COLOR
            
            # Cell height
            header_row.height = RowHeights.HEADER_HEIGHT
            
            # Cell padding
            self._set_cell_padding(cell, CellPadding.TOP, CellPadding.BOTTOM,
                                 CellPadding.LEFT, CellPadding.RIGHT)
            
            # Vertical alignment
            self._set_vertical_alignment(cell, 'center')
    
    def _format_data_row(self, row, service: Dict) -> None:
        """Format a data row with service information."""
        cells = row.cells
        
        # Set background color
        self._set_cell_background(row, Colors.BODY_FILL)
        
        # Column 0: Date
        cells[0].text = str(service.get('service_date', ''))
        self._format_text_cell(cells[0], ColumnSpecs.ALIGNMENTS[0])
        
        # Column 1: Song (with potential highlights)
        song_text = service.get('song_title', '')
        self._format_song_cell(cells[1], song_text)
        
        # Columns 2-9: Role assignments
        roles = service.get('assignments', {})
        for col_idx in range(2, len(cells)):
            role_key = list(roles.keys())[col_idx - 2] if col_idx - 2 < len(roles) else None
            if role_key:
                people = roles[role_key]
                cell_text = '\n'.join(people) if isinstance(people, list) else str(people)
                cells[col_idx].text = cell_text
                self._format_text_cell(cells[col_idx], ColumnSpecs.ALIGNMENTS[col_idx])
        
        # Row height (adjust if multi-line)
        max_lines = max(len(roles.get(key, [])) for key in roles) if roles else 1
        if max_lines > 1:
            row.height = RowHeights.DATA_MULTILINE_HEIGHT
        else:
            row.height = RowHeights.DATA_HEIGHT
    
    def _format_text_cell(self, cell, alignment: Tuple[str, str]) -> None:
        """Format a text cell with alignment and font."""
        para = cell.paragraphs[0]
        
        # Horizontal alignment
        h_align = alignment[0]
        if h_align == 'center':
            para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        elif h_align == 'right':
            para.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        else:
            para.alignment = WD_ALIGN_PARAGRAPH.LEFT
        
        # Font
        for run in para.runs:
            run.font.size = FontSpecs.BODY_SIZE
            run.font.bold = FontSpecs.BODY_BOLD
            run.font.name = FontSpecs.PRIMARY_FONT
            run.font.color.rgb = FontSpecs.BODY_COLOR
        
        # Vertical alignment
        self._set_vertical_alignment(cell, alignment[1])
        
        # Cell padding
        self._set_cell_padding(cell, CellPadding.TOP, CellPadding.BOTTOM,
                             CellPadding.LEFT, CellPadding.RIGHT)
    
    def _format_song_cell(self, cell, song_text: str) -> None:
        """Format song column with potential color highlights."""
        cell.text = song_text
        para = cell.paragraphs[0]
        para.alignment = WD_ALIGN_PARAGRAPH.LEFT
        
        # TODO: Parse and apply color highlights based on parentheses/brackets
        # Example: "Song Title (highlight_cyan other text)" -> apply color
        
        for run in para.runs:
            run.font.size = FontSpecs.BODY_SIZE
            run.font.name = FontSpecs.PRIMARY_FONT
            run.font.color.rgb = FontSpecs.BODY_COLOR
        
        self._set_vertical_alignment(cell, 'top')
        self._set_cell_padding(cell, CellPadding.TOP, CellPadding.BOTTOM,
                             CellPadding.LEFT, CellPadding.RIGHT)
    
    def add_legend(self) -> None:
        """Add legend/notes section to document."""
        if not ExportConfig.INCLUDE_LEGEND:
            return
        
        legend_para = self.document.add_paragraph()
        legend_para.paragraph_format.space_before = Spacing.NOTES_SPACING_BEFORE
        
        legend_run = legend_para.add_run(
            "Legend:\n"
            "• Names listed on multiple lines indicate multiple people\n"
            "• Blank cells indicate no assignment for that role/date\n"
            "• Highlighted text in songs indicates special theme or emphasis"
        )
        legend_run.font.size = Spacing.NOTES_SIZE
        legend_run.font.name = FontSpecs.PRIMARY_FONT
    
    def save(self, filename: str) -> Path:
        """Save document to file."""
        if not self.document:
            raise ValueError("Document not initialized.")
        
        output_file = self.output_path / filename
        self.document.save(output_file)
        return output_file
    
    # ===== Helper Methods =====
    
    @staticmethod
    def _set_cell_background(cell_or_row, color: RGBColor) -> None:
        """Set cell(s) background color."""
        cells = cell_or_row.cells if hasattr(cell_or_row, 'cells') else [cell_or_row]
        
        for cell in cells:
            shading_elm = OxmlElement('w:shd')
            shading_elm.set(qn('w:fill'), f'{color[0]:02x}{color[1]:02x}{color[2]:02x}')
            cell._element.get_or_add_tcPr().append(shading_elm)
    
    @staticmethod
    def _set_cell_padding(cell, top: int, bottom: int, left: int, right: int) -> None:
        """Set cell padding (spacing between text and borders)."""
        tc = cell._element
        tcPr = tc.get_or_add_tcPr()
        tcMar = OxmlElement('w:tcMar')
        
        for margin_name, margin_value in [('top', top), ('bottom', bottom),
                                           ('left', left), ('right', right)]:
            node = OxmlElement(f'w:{margin_name}')
            node.set(qn('w:w'), str(margin_value * 20))  # Convert to twips
            node.set(qn('w:type'), 'dxa')
            tcMar.append(node)
        
        tcPr.append(tcMar)
    
    @staticmethod
    def _set_vertical_alignment(cell, alignment: str) -> None:
        """Set cell vertical alignment (top, center, bottom)."""
        tc = cell._element
        tcPr = tc.get_or_add_tcPr()
        vAlign = OxmlElement('w:vAlign')
        vAlign.set(qn('w:val'), alignment)
        tcPr.append(vAlign)
