"""Journal presets: figure widths, fonts, sizes, resolution and panel-label style.

Values come from research/report/style_guide.md. Entries marked ``verified=False``
were not confirmed against the publisher's official page and should be checked
against the journal's Guide for Authors before submission.
"""
from dataclasses import dataclass, field, replace

MM = 1 / 25.4  # inch per mm


@dataclass(frozen=True)
class JournalPreset:
    name: str
    journals: tuple
    widths_mm: dict                     # {"single": .., "onehalf": .., "double": ..}
    max_height_mm: float = 240.0
    font_family: tuple = ("Arial", "Helvetica", "Liberation Sans", "DejaVu Sans")
    font_size: float = 7.5              # pt, final print size
    small_size: float = 6.5             # ticks/legend
    label_size: float = 8.5             # panel labels
    panel_label: str = "({})"           # "({})" -> (a);  "{}" -> a
    panel_label_bold: bool = True
    axes_linewidth: float = 0.6
    line_width: float = 1.0
    dpi_photo: int = 300
    dpi_combo: int = 500
    dpi_line: int = 1000
    verified: bool = True
    notes: str = ""

    def width_in(self, width):
        if isinstance(width, (int, float)):
            return width * MM
        if width not in self.widths_mm:
            raise ValueError(f"width must be a number (mm) or one of {list(self.widths_mm)}")
        return self.widths_mm[width] * MM


PRESETS = {
    "elsevier": JournalPreset(
        "elsevier",
        ("Coastal Engineering", "Ocean Engineering", "Estuarine, Coastal and Shelf Science",
         "Marine Geology", "Applied Ocean Research", "Ocean Modelling", "Continental Shelf Research",
         "Geomorphology"),
        {"single": 90, "onehalf": 140, "double": 190},
        notes="Elsevier artwork sizing: 90/140/190 mm; ~7 pt text, subscripts >= 6 pt; 300/500/1000 dpi."),
    "asce": JournalPreset(
        "asce", ("J. Waterway, Port, Coastal, and Ocean Engineering",),
        {"single": 89, "onehalf": 135, "double": 178}, dpi_combo=600, dpi_line=600,
        verified=False, notes="Check ASCE Authors' Guide; good greyscale contrast recommended."),
    "agu": JournalPreset(
        "agu", ("JGR: Oceans",), {"single": 84, "onehalf": 128, "double": 173},
        verified=False, notes="Widths from AGU LaTeX template (20/41 pc); confirm with AGU graphic requirements."),
    "copernicus": JournalPreset(
        "copernicus", ("Natural Hazards and Earth System Sciences", "Ocean Science", "Earth Surface Dynamics"),
        {"single": 83, "onehalf": 120, "double": 174}, font_size=8, small_size=7, label_size=9,
        verified=False, notes="68% of surveyed Copernicus figures are full width."),
    "tandf": JournalPreset(
        "tandf", ("Coastal Engineering Journal",), {"single": 84, "onehalf": 130, "double": 174},
        verified=False, notes="T&F: >= 300 dpi, sized to fit the journal page."),
    "mdpi": JournalPreset(
        "mdpi", ("J. Marine Science and Engineering", "Water"), {"single": 85, "onehalf": 130, "double": 170},
        font_size=8, small_size=7, label_size=9, verified=False, notes="No size limit; colour free."),
    "nature": JournalPreset(
        "nature", ("Scientific Reports", "Nature Communications"), {"single": 89, "onehalf": 120, "double": 183},
        panel_label="{}", panel_label_bold=True, font_size=7, small_size=6, label_size=8,
        notes="Nature style: bold lower-case panel labels without parentheses."),
}


def get_preset(name="elsevier", **overrides):
    """Return a preset by name; keyword overrides replace individual fields."""
    try:
        p = PRESETS[name.lower()]
    except KeyError:
        raise ValueError(f"unknown journal preset {name!r}; choose from {sorted(PRESETS)}") from None
    return replace(p, **overrides) if overrides else p
