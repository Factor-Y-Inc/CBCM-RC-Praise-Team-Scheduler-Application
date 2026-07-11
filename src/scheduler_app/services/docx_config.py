"""DOCX export utilities and styling configuration."""

from docx.shared import RGBColor, Pt, Inches
from typing import Tuple

# ===== Color Definitions =====

class Colors:
    """Color constants matching DOCX layout specification."""
    
    # Background fills
    HEADER_FILL = RGBColor(255, 204, 0)          # #FFCC00 - Bright Yellow
    BODY_FILL = RGBColor(242, 242, 242)          # #F2F2F2 - Light Gray
    MONTH_DIVIDER_FILL = RGBColor(217, 217, 217)  # #D9D9D9 - Medium Gray
    UNAVAILABLE_ALERT = RGBColor(255, 199, 206)  # #FFC7CE - Light Red
    DATA_ENTRY_FILL = RGBColor(255, 255, 255)    # #FFFFFF - White
    
    # Text colors
    TEXT_PRIMARY = RGBColor(0, 0, 0)              # #000000 - Black
    TEXT_SECONDARY = RGBColor(64, 64, 64)        # #404040 - Dark Gray
    
    # Highlight colors (for song column)
    HIGHLIGHT_CYAN = RGBColor(0, 176, 240)       # #00B0F0
    HIGHLIGHT_GREEN = RGBColor(0, 176, 80)       # #00B050
    HIGHLIGHT_YELLOW = RGBColor(255, 192, 0)     # #FFC000
    
    # Border colors
    BORDER_PRIMARY = RGBColor(0, 0, 0)            # #000000 - Black


# ===== Font Specifications =====

class FontSpecs:
    """Font configuration constants."""
    
    # Font names
    PRIMARY_FONT = "Calibri"
    FALLBACK_FONT = "Arial"
    
    # Header row
    HEADER_SIZE = Pt(12)
    HEADER_BOLD = True
    HEADER_COLOR = Colors.TEXT_PRIMARY
    
    # Body rows
    BODY_SIZE = Pt(11)
    BODY_BOLD = False
    BODY_COLOR = Colors.TEXT_PRIMARY
    
    # Small text (secondary names)
    SMALL_SIZE = Pt(10)
    SMALL_BOLD = False
    SMALL_COLOR = Colors.TEXT_SECONDARY
    
    # Highlights
    HIGHLIGHT_SIZE = Pt(11)
    HIGHLIGHT_BOLD = True


# ===== Column Layout =====

class ColumnSpecs:
    """Column width and alignment specifications."""
    
    COLUMN_HEADERS = [
        "Date",
        "Song",
        "Worship Lead",
        "Piano",
        "Praise Team",
        "Instruments",
        "Audio",
        "Livestream Op.",
        "PPT Creator",
        "PPT Operator",
    ]
    
    COLUMN_HEADERS_ZH = [
        "日期",
        "詩歌",
        "領詩",
        "司琴",
        "讚美隊",
        "電子琴/結他/低音結他/鼓",
        "音響",
        "Livestreaming Operator",
        "PPT Creator",
        "PPT Operator",
    ]
    
    # Width in inches
    WIDTHS = [
        Inches(0.9),   # Date
        Inches(2.5),   # Song
        Inches(1.1),   # Worship Lead
        Inches(1.1),   # Piano
        Inches(1.2),   # Praise Team
        Inches(1.8),   # Instruments
        Inches(1.1),   # Audio
        Inches(1.2),   # Livestream Op.
        Inches(1.1),   # PPT Creator
        Inches(1.1),   # PPT Operator
    ]
    
    # Alignment: (horizontal, vertical)
    # horizontal: 'left', 'center', 'right'
    # vertical: 'top', 'center', 'bottom'
    ALIGNMENTS = [
        ('center', 'top'),      # Date
        ('left', 'top'),        # Song
        ('center', 'top'),      # Worship Lead
        ('center', 'top'),      # Piano
        ('left', 'top'),        # Praise Team
        ('left', 'top'),        # Instruments
        ('center', 'top'),      # Audio
        ('center', 'top'),      # Livestream Op.
        ('center', 'top'),      # PPT Creator
        ('center', 'top'),      # PPT Operator
    ]
    
    @staticmethod
    def total_width() -> float:
        """Return total table width in inches."""
        return sum(w.inches for w in ColumnSpecs.WIDTHS)


# ===== Row Heights =====

class RowHeights:
    """Row height specifications."""
    
    HEADER_HEIGHT = Inches(0.35)       # 25 pt equivalent
    DATA_HEIGHT = Inches(0.4)          # 28 pt equivalent
    DATA_MULTILINE_HEIGHT = Inches(0.6)  # 43 pt equivalent
    MONTH_DIVIDER_HEIGHT = Inches(0.2)   # 14 pt equivalent


# ===== Border Styles =====

class BorderSpecs:
    """Border configuration."""
    
    # Line weights in eighths of a point (1/8 pt)
    OUTER_WEIGHT = 24              # 1.5 pt
    INNER_WEIGHT = 8               # 0.5 pt
    MONTH_DIVIDER_WEIGHT = 16      # 1.0 pt
    
    BORDER_COLOR = "000000"         # Black
    
    # Border style: 'single', 'double', 'dashed', etc.
    BORDER_STYLE = 'single'


# ===== Page Setup =====

class PageSetup:
    """Page configuration."""
    
    ORIENTATION = "landscape"      # 'landscape' or 'portrait'
    
    # Standard Letter: 8.5" x 11"
    PAGE_WIDTH = Inches(11)         # For landscape
    PAGE_HEIGHT = Inches(8.5)
    
    # Margins (inches)
    MARGIN_TOP = Inches(0.5)
    MARGIN_BOTTOM = Inches(0.5)
    MARGIN_LEFT = Inches(0.5)
    MARGIN_RIGHT = Inches(0.5)


# ===== Cell Padding =====

class CellPadding:
    """Cell padding specifications (in points)."""
    
    TOP = 3
    BOTTOM = 3
    LEFT = 4
    RIGHT = 4


# ===== Spacing =====

class Spacing:
    """Document spacing."""
    
    TITLE_SIZE = Pt(16)
    TITLE_SPACING_BEFORE = Pt(0)
    TITLE_SPACING_AFTER = Pt(12)
    
    SUBTITLE_SIZE = Pt(12)
    SUBTITLE_SPACING_BEFORE = Pt(0)
    SUBTITLE_SPACING_AFTER = Pt(12)
    
    TABLE_SPACING_BEFORE = Pt(6)
    TABLE_SPACING_AFTER = Pt(12)
    
    NOTES_SIZE = Pt(9)
    NOTES_SPACING_BEFORE = Pt(12)
    
    LINE_SPACING = 1.0              # Single line spacing


# ===== Export Configuration =====

class ExportConfig:
    """Configuration for DOCX export."""
    
    # Title and metadata
    TITLE = "Cantonese Worship Songs and Praise Team Schedule"
    INCLUDE_SUBTITLE = True
    INCLUDE_LEGEND = True
    INCLUDE_METADATA = True
    
    # Features
    REPEAT_HEADER_ON_NEW_PAGE = True
    HIGHLIGHT_SONG_SEGMENTS = True
    COLOR_CODE_ROWS = True
    
    # Validation
    VALIDATE_BEFORE_SAVE = True


def get_page_orientation() -> str:
    """Return page orientation for python-docx."""
    from docx.enum.section import WD_ORIENT
    return WD_ORIENT.LANDSCAPE if PageSetup.ORIENTATION == "landscape" else WD_ORIENT.PORTRAIT


if __name__ == "__main__":
    # Print configuration summary for verification
    print("DOCX Layout Configuration Summary")
    print("=" * 60)
    print(f"\nPage Setup:")
    print(f"  Orientation: {PageSetup.ORIENTATION.title()}")
    print(f"  Margins: {PageSetup.MARGIN_TOP.inches}\" all sides")
    print(f"\nColors:")
    print(f"  Header: RGB{Colors.HEADER_FILL}")
    print(f"  Body: RGB{Colors.BODY_FILL}")
    print(f"  Month Divider: RGB{Colors.MONTH_DIVIDER_FILL}")
    print(f"\nTable:")
    print(f"  Columns: {len(ColumnSpecs.COLUMN_HEADERS)}")
    print(f"  Total Width: {ColumnSpecs.total_width():.1f}\"")
    print(f"  Column Widths:")
    for header, width in zip(ColumnSpecs.COLUMN_HEADERS, ColumnSpecs.WIDTHS):
        print(f"    {header}: {width.inches}\"")
    print(f"\nRow Heights:")
    print(f"  Header: {RowHeights.HEADER_HEIGHT.inches}\"")
    print(f"  Data: {RowHeights.DATA_HEIGHT.inches}\"")
    print(f"  Data (Multi-line): {RowHeights.DATA_MULTILINE_HEIGHT.inches}\"")
    print(f"  Month Divider: {RowHeights.MONTH_DIVIDER_HEIGHT.inches}\"")
