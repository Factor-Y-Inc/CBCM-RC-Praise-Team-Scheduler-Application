# DOCX Layout Specification

## Document Setup

### Page Configuration
- **Orientation:** Landscape (for 10-column table)
- **Page Size:** Letter (8.5" × 11")
- **Margins:** 0.5" all sides (top, bottom, left, right)
- **Orientation:** Landscape

### Typography & Fonts

#### Header Row (Column Labels)
- **Font Name:** Calibri (fallback: Arial)
- **Font Size:** 12 pt
- **Font Weight:** Bold
- **Font Color:** #000000 (Black)
- **Alignment:** Center, Middle (vertical)
- **Text Transform:** Title Case (日期, 詩歌, etc.)

#### Body Rows (Data Cells)
- **Font Name:** Calibri (fallback: Arial)
- **Font Size:** 11 pt
- **Font Weight:** Regular (400)
- **Font Color:** #000000 (Black)
- **Alignment:** Left for text, Center for single items
- **Vertical Alignment:** Top or Center based on row height

#### Song Highlights (詩歌 column)
- **Base Font:** Calibri 11pt Regular
- **Highlighted Segments:** 
  - **Cyan/Turquoise:** RGB(0, 176, 240) or Hex #00B0F0
  - **Green:** RGB(0, 176, 80) or Hex #00B050
  - **Yellow:** RGB(255, 192, 0) or Hex #FFC000
  - All highlights: Bold weight

#### Small Text (Secondary names in role cells)
- **Font Name:** Calibri
- **Font Size:** 10 pt
- **Font Weight:** Regular
- **Font Color:** #404040 (Dark Gray)

---

## Color Scheme

### Cell Background Colors

| Element | Color Name | RGB | Hex | Usage |
|---------|-----------|-----|-----|-------|
| Header Row Fill | Bright Yellow | RGB(255, 204, 0) | #FFCC00 | All header cells |
| Body Row Fill | Light Gray | RGB(242, 242, 242) | #F2F2F2 | Regular data rows |
| Month Divider Row | Medium Gray | RGB(217, 217, 217) | #D9D9D9 | Separator between month blocks |
| Unavailable Alert (optional) | Light Red | RGB(255, 199, 206) | #FFC7CE | Person marked unavailable but assigned |
| Data Entry Area | White | RGB(255, 255, 255) | #FFFFFF | Input cells (if editable in template) |

### Border Colors & Styles

| Border Type | Color | Hex | Line Style | Line Weight |
|------------|-------|-----|-----------|-------------|
| Outer Border | Black | #000000 | Solid | 1.5 pt (thick) |
| Column Dividers | Black | #000000 | Solid | 0.5 pt (thin) |
| Row Dividers | Black | #000000 | Solid | 0.5 pt (thin) |
| Month Divider | Black | #000000 | Solid | 1.0 pt (medium) |

---

## Table Structure

### Column Layout

| Column # | Header (English) | Header (Chinese) | Width (inches) | Width (cm) | Notes |
|----------|------------------|------------------|----------------|-----------|-------|
| 1 | Date | 日期 | 0.9" | 2.3 cm | ISO date (2026-05-03) |
| 2 | Song | 詩歌 | 2.5" | 6.4 cm | Wide column for song titles with wrapping |
| 3 | Worship Lead | 領詩 | 1.1" | 2.8 cm | Single name typically |
| 4 | Piano | 司琴 | 1.1" | 2.8 cm | Single name typically |
| 5 | Praise Team | 讚美隊 | 1.2" | 3.1 cm | Multiple names possible (wrap) |
| 6 | Instruments | 電子琴/結他/低音結他/鼓 | 1.8" | 4.6 cm | Multiple roles/names (wrap) |
| 7 | Audio | 音響 | 1.1" | 2.8 cm | Single name typically |
| 8 | Livestream Op. | Livestreaming Operator | 1.2" | 3.1 cm | Single name typically |
| 9 | PPT Creator | PPT Creator | 1.1" | 2.8 cm | Single name typically |
| 10 | PPT Operator | PPT Operator | 1.1" | 2.8 cm | Single name typically |

**Total Width:** 13.1" (fits on landscape Letter with 0.5" margins)

### Row Height Configuration

| Row Type | Height (inches) | Height (points) | Notes |
|----------|----------------|-----------------|-------|
| Header Row | 0.35" | 25 pt | Single-line, centered |
| Data Row (Standard) | 0.4" | 28 pt | Allows single line for most roles |
| Data Row (Multi-line) | 0.6" | 43 pt | For rows with wrapped text (Praise Team, Instruments) |
| Month Divider Row | 0.2" | 14 pt | Thin separator line |

---

## Cell Formatting Details

### Header Cells
- **Background Fill:** #FFCC00 (Bright Yellow)
- **Text Alignment:** Horizontal Center, Vertical Center
- **Padding:** Top 3pt, Bottom 3pt, Left 5pt, Right 5pt
- **Word Wrap:** Enabled (for long column names)
- **Border:** All sides 1.5pt Black

### Body Cells (Data)
- **Background Fill:** #F2F2F2 (Light Gray)
- **Text Alignment:** Horizontal Left, Vertical Top
- **Padding:** Top 3pt, Bottom 3pt, Left 4pt, Right 4pt
- **Word Wrap:** Enabled (for multi-line names)
- **Border:** All sides 0.5pt Black
- **Line Spacing:** Single (1.0)

### Special Columns

#### Date Column (Column 1)
- **Alignment:** Center, Top
- **Format:** YYYY-MM-DD (e.g., 2026-05-03)
- **Width:** Narrow (0.9")

#### Song Column (Column 2)
- **Alignment:** Left, Top
- **Text Wrapping:** Aggressive (allow 2-3 lines)
- **Width:** Widest (2.5")
- **Line Height:** 1.15 (slightly expanded for readability with highlights)
- **Highlight Rules:**
  - Segments in parentheses: Apply color (cyan/green/yellow)
  - Maintain bold within highlight

#### Multi-Name Columns (5, 6, 8, 9, 10)
- **Alignment:** Left, Top
- **Text Wrapping:** Enabled
- **Name Separator:** Line break (not comma)
- **Height Adjustment:** Expand to 0.6" if 2+ names present

#### Role Columns (3, 4, 7, 9, 10)
- **Alignment:** Center, Top
- **Typical Height:** 0.4"

---

## Month Section Styling

### Month Header Block (Above Services)
- **Font:** Calibri 13pt Bold
- **Color:** #000000
- **Text:** "May 2026" (or relevant month/year)
- **Spacing:** 6pt before, 3pt after
- **Alignment:** Left

### Month Divider Row (Between Months)
- **Height:** 0.2"
- **Background:** #D9D9D9 (Medium Gray)
- **Border Top:** 1.0pt Black
- **Border Bottom:** 1.0pt Black
- **Content:** Empty or light rule line

---

## Page Break Rules

- **Repeating Header:** Enable for multi-page output (header row repeats on each page)
- **Orphan/Widow Control:** No more than 2 rows before page break
- **Keep Together:** Month blocks should stay together if possible (soft rule, breakable)
- **Page Break Before:** Insert before first month if document starts with month header

---

## Additional Layout Elements

### Title Section (Top of Document)
```
Cantonese Worship Songs and Praise Team Schedule
Spring 2026 (Q2: March - May)
Last Updated: April 17, 2026
```
- **Font:** Calibri 16pt Bold
- **Alignment:** Center
- **Spacing:** 12pt below

### Subtitle (Quarter Info)
- **Font:** Calibri 12pt Italic
- **Alignment:** Center
- **Spacing:** 6pt below title, 12pt above table

### Notes/Legend (Bottom of Document)
```
Legend:
- Names listed on multiple lines indicate multiple people
- Blank cells indicate no assignment for that role/date
- Highlighted text in songs indicates special theme or emphasis
```
- **Font:** Calibri 9pt Regular
- **Alignment:** Left
- **Spacing:** 12pt above (after table)

---

## python-docx Implementation Hints

### Color Usage
```python
from docx.shared import RGBColor, Pt, Inches

header_fill = RGBColor(255, 204, 0)      # #FFCC00
body_fill = RGBColor(242, 242, 242)      # #F2F2F2
month_divider_fill = RGBColor(217, 217, 217)  # #D9D9D9

# For highlights in song column
cyan_highlight = RGBColor(0, 176, 240)   # #00B0F0
green_highlight = RGBColor(0, 176, 80)   # #00B050
yellow_highlight = RGBColor(255, 192, 0) # #FFC000
```

### Column Width Assignment
```python
from docx.shared import Inches

widths = [
    Inches(0.9),  # Date
    Inches(2.5),  # Song
    Inches(1.1),  # Worship Lead
    Inches(1.1),  # Piano
    Inches(1.2),  # Praise Team
    Inches(1.8),  # Instruments
    Inches(1.1),  # Audio
    Inches(1.2),  # Livestream
    Inches(1.1),  # PPT Creator
    Inches(1.1),  # PPT Operator
]

for cell, width in zip(table.rows[0].cells, widths):
    cell.width = width
```

### Border Style
```python
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls

def set_cell_border(cell, **kwargs):
    """Set cell borders with color and width."""
    # Outer: 1.5pt (24 eighths of pt), Inner: 0.5pt (8 eighths)
    tc = cell._element
    tcPr = tc.get_or_add_tcPr()
    tcBorders = parse_xml(
        f'<w:tcBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="24" w:space="0" w:color="000000"/>'
        f'<w:left w:val="single" w:sz="24" w:space="0" w:color="000000"/>'
        f'<w:bottom w:val="single" w:sz="24" w:space="0" w:color="000000"/>'
        f'<w:right w:val="single" w:sz="24" w:space="0" w:color="000000"/>'
        f'</w:tcBorders>'
    )
    tcPr.append(tcBorders)
```

---

## Export Pipeline Checklist

- [ ] Document created with landscape orientation
- [ ] Title and subtitle sections formatted
- [ ] Table created with 10 columns
- [ ] Column widths applied (total ≤ 13.1")
- [ ] Header row: Yellow background (#FFCC00), Bold, Centered
- [ ] Data rows: Light gray background (#F2F2F2), wrapped text
- [ ] Month divider rows: Medium gray (#D9D9D9)
- [ ] Borders: Outer 1.5pt, inner 0.5pt, all Black
- [ ] Song column highlights applied (cyan/green/yellow)
- [ ] Repeating header for multi-page output
- [ ] Margins set to 0.5" all sides
- [ ] Font defaults: Calibri 11pt for body
- [ ] Legend/notes section at bottom
- [ ] Validated in Microsoft Word (pagination, print preview)

---

## Reference: Sample Data for Testing

### May 2026 Sample (First 3 Sundays)

| Date | Song | Worship Lead | Piano | Praise Team | Instruments | Audio | Livestream | PPT Creator | PPT Operator |
|------|------|--------------|-------|-------------|-------------|-------|------------|-------------|--------------|
| 2026-05-03 | 奇妙恩典 **Amazing Grace** | John Smith | Mary Lee | Alice Chen, Bob Wong | David Park, Carol Davis | Eric Zhang | Frank Lin | Grace Kim | Henry Ng |
| 2026-05-10 | 全能真神 (Highlights: **真神**, *恩典*) | Jane Doe | Tom Brown | Susan Park, Victor Huang | Lisa Chen, Mike Johnson | Patricia Young | Quinn Martinez | Rachel Green | Samuel White |
| 2026-05-17 | 聖哉聖哉 (Highlights: **聖哉**) | James Wilson | Karen Miller | Oliver Taylor, Patricia Lee | Nathan Scott, Olivia Adams | Quinn Lee | Rebecca Stone | Samuel Brown | Tiffany Yang |

---

## Notes for Implementation

1. **Test in Word:** Always validate generated DOCX in Microsoft Word before delivery
2. **Print Preview:** Check pagination and margins in print preview
3. **Multi-page:** If roster spans multiple pages, verify repeating header appears
4. **Font Fallbacks:** If Calibri unavailable on user system, specify Arial or Liberation Sans
5. **Page Breaks:** Manually control with `<w:br w:type="page"/>` between month blocks if needed
6. **Image/Logo:** If adding church logo, embed in title section (max 100×100px)
7. **Update Metadata:** Set document properties (title, author, subject) for tracking
