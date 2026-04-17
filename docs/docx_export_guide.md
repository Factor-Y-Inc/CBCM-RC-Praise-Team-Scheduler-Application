# DOCX Export Quick Reference

## Files and Modules

### Documentation
- **[docx_layout_specification.md](docx_layout_specification.md)** — Complete visual spec with colors, fonts, measurements

### Python Modules
- **[docx_config.py](../services/docx_config.py)** — Configuration constants (colors, fonts, widths, etc.)
- **[docx_export.py](../services/docx_export.py)** — DocxExporter class for generating documents

## Usage Example

```python
from pathlib import Path
from scheduler_app.services.docx_export import DocxExporter

# Initialize exporter
output_dir = Path("exports")
exporter = DocxExporter(output_dir)

# Create document
exporter.create_document()

# Add title
exporter.add_title(
    title="Cantonese Worship Songs and Praise Team Schedule",
    subtitle="Spring 2026 (Q2: March - May)\nLast Updated: April 17, 2026"
)

# Prepare quarter data
quarters = [
    {
        "month": "May 2026",
        "services": [
            {
                "service_date": "2026-05-03",
                "song_title": "奇妙恩典 Amazing Grace",
                "assignments": {
                    "worship_lead": ["John Smith"],
                    "piano": ["Mary Lee"],
                    "praise_team": ["Alice Chen", "Bob Wong"],
                    "instruments": ["David Park", "Carol Davis"],
                    "audio": ["Eric Zhang"],
                    "livestream": ["Frank Lin"],
                    "ppt_creator": ["Grace Kim"],
                    "ppt_operator": ["Henry Ng"],
                }
            },
            # More services...
        ]
    }
]

# Create table
exporter.create_schedule_table(quarters)

# Add legend
exporter.add_legend()

# Save
output_file = exporter.save("Praise_Team_Schedule_May_2026.docx")
print(f"Exported to: {output_file}")
```

## Configuration Overview

### Colors

| Element | Hex | RGB | Python |
|---------|-----|-----|--------|
| Header Background | #FFCC00 | (255, 204, 0) | `Colors.HEADER_FILL` |
| Body Background | #F2F2F2 | (242, 242, 242) | `Colors.BODY_FILL` |
| Month Divider | #D9D9D9 | (217, 217, 217) | `Colors.MONTH_DIVIDER_FILL` |
| Cyan Highlight | #00B0F0 | (0, 176, 240) | `Colors.HIGHLIGHT_CYAN` |
| Green Highlight | #00B050 | (0, 176, 80) | `Colors.HIGHLIGHT_GREEN` |
| Yellow Highlight | #FFC000 | (255, 192, 0) | `Colors.HIGHLIGHT_YELLOW` |

### Column Widths

```python
from scheduler_app.services.docx_config import ColumnSpecs

# Access individual column widths
print(ColumnSpecs.WIDTHS[1].inches)  # Song column: 2.5"
print(ColumnSpecs.total_width())     # Total: 13.1"

# Use in table creation
for col_idx, width in enumerate(ColumnSpecs.WIDTHS):
    table.autofit = False
    table.allow_autofit = False
    table.rows[0].cells[col_idx].width = width
```

### Fonts

```python
from scheduler_app.services.docx_config import FontSpecs

# Header
font_size = FontSpecs.HEADER_SIZE  # Pt(12)
font_bold = FontSpecs.HEADER_BOLD  # True
font_name = FontSpecs.PRIMARY_FONT  # "Calibri"

# Body
font_size = FontSpecs.BODY_SIZE     # Pt(11)
```

### Row Heights

```python
from scheduler_app.services.docx_config import RowHeights

header_height = RowHeights.HEADER_HEIGHT              # 0.35"
data_height = RowHeights.DATA_HEIGHT                  # 0.4"
multiline_height = RowHeights.DATA_MULTILINE_HEIGHT   # 0.6"
month_divider = RowHeights.MONTH_DIVIDER_HEIGHT       # 0.2"
```

## Key Implementation Details

### Page Setup
- **Orientation:** Landscape (Letter 8.5" × 11")
- **Margins:** 0.5" all sides
- **Table Width:** 13.1" (fits within landscape with margins)

### Header Row
- **Background:** Bright Yellow (#FFCC00)
- **Font:** Calibri 12pt Bold, centered
- **Height:** 0.35" (25 pt)

### Data Rows
- **Background:** Light Gray (#F2F2F2)
- **Font:** Calibri 11pt Regular, left-aligned (or centered for single items)
- **Height:** 0.4" (standard), 0.6" (multi-line)
- **Vertical Alignment:** Top

### Borders
- **Outer borders:** 1.5 pt Black (thick)
- **Inner borders:** 0.5 pt Black (thin)
- **Month dividers:** 1.0 pt Black (medium)

### Cell Padding
- **All sides:** 3-4 pt
- **Vertical alignment:** Top for data, center for header

## Song Column Formatting

The song column (Column 2) supports inline color highlights:

```python
# Example: Mark specific words with colors
song_text = "奇妙恩典 (Amazing Grace)"

# Parse and apply highlights
# TODO: Implement highlight parsing in docx_export.py
# Pattern: (cyan_text), [green_text], {yellow_text}
```

## Validation Checklist

Before saving, verify:
- [ ] Document orientation is landscape
- [ ] All 10 columns present
- [ ] Column widths sum to ≤ 13.1"
- [ ] Header row has yellow background
- [ ] Header text is bold and centered
- [ ] Body rows have light gray background
- [ ] Borders are black and properly weighted
- [ ] Font is Calibri with proper sizes
- [ ] Row heights allow multi-line text
- [ ] Repeating header enabled for multi-page
- [ ] Margins are 0.5" all sides
- [ ] Title and subtitle formatted correctly
- [ ] Legend section included at bottom

## Troubleshooting

### Table appears compressed
- Check that column widths are set correctly
- Verify page orientation is landscape
- Ensure margins are 0.5" (not too large)

### Text overlapping in cells
- Increase row height to `RowHeights.DATA_MULTILINE_HEIGHT`
- Reduce font size slightly (10 pt for small text)
- Enable word wrap on cell

### Colors not appearing
- Verify RGB values are exactly as specified
- Check that `_set_cell_background()` is called
- Ensure Microsoft Word is updated

### Font substitution
- Use Calibri as primary (installed by default in Office)
- Falls back to Arial if Calibri unavailable
- Ensure font name is spelled correctly

## Advanced: Custom Templates

For even more control, use `docxtpl` instead:

```python
from docxtpl import DocxTemplate

# Load pre-designed template
template = DocxTemplate("config/schedule_template.docx")

# Prepare context
context = {
    "title": "May 2026 Schedule",
    "services": quarters[0]["services"],
}

# Render and save
template.render(context)
template.save("output.docx")
```

This requires designing the template in Word first, but provides maximum visual control.

## Performance Notes

- For rosters > 50 services: Consider pagination or filtering by month
- Rendering is fast (< 1 second for 100 rows) with `python-docx`
- File size: ~50-100 KB for typical quarter (20-25 services)

## Testing

```bash
# Generate test DOCX
pytest tests/unit/test_docx_export.py -v

# Validate output
python -c "from docx import Document; doc = Document('output.docx'); print(f'Tables: {len(doc.tables)}')"
```
