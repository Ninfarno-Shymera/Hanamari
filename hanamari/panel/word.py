import re
from io import BytesIO

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.opc.constants import RELATIONSHIP_TYPE
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

FONT = "Times New Roman"
CODE_FONT = "Courier New"
SIZE = 12
TITLES = {1: 20, 2: 16, 3: 14}           # level: size. The same as in editor.css
LINES = 1.15
INDENT = Pt(36)
DARKEN = 0.45                            # The colors are for a black sheet: darker on paper
MAX_LIST = 3                             # Word has three levels of lists ready
CONTROL = re.compile(r"[\x00-\x08\x0b-\x1f]")        # Word does not accept them
ALIGN = {"left": WD_ALIGN_PARAGRAPH.LEFT, "center": WD_ALIGN_PARAGRAPH.CENTER,
         "right": WD_ALIGN_PARAGRAPH.RIGHT, "justify": WD_ALIGN_PARAGRAPH.JUSTIFY}


def toWord(tabs: list) -> bytes:
    """Make a Word file in memory. Each tab is the content that TipTap gives."""
    return WordFile(tabs).save()


class WordFile:
    """Goes through the text of TipTap and writes it as a Word document."""

    def __init__(self, tabs: list):
        self.document = Document()
        self.document.core_properties.author = ""
        self.document.core_properties.comments = ""
        self._setStyles()
        for index, tab in enumerate(tabs):
            first = len(self.document.paragraphs)
            self._addBlocks((tab or {}).get("content") or [{"type": "paragraph"}])
            if index:
                self.document.paragraphs[first].paragraph_format.page_break_before = True

    def save(self) -> bytes:
        file = BytesIO()                 # a file that only exists in memory
        self.document.save(file)
        return file.getvalue()

    def _setStyles(self) -> None:
        """The same paper and letters as the PDF."""
        section = self.document.sections[0]
        section.page_width, section.page_height = Inches(8.5), Inches(11)
        section.left_margin = section.right_margin = Inches(1)
        section.top_margin = section.bottom_margin = Inches(1)
        self._setStyle("Normal", SIZE, before=0, after=10)
        for level, size in TITLES.items():
            self._setStyle(f"Heading {level}", size, before=16, after=8)

    def _setStyle(self, name: str, size: int, before: int, after: int) -> None:
        style = self.document.styles[name]
        style.font.name = FONT
        style.font.size = Pt(size)
        style.font.color.rgb = RGBColor(0, 0, 0)
        fonts = style.element.rPr.rFonts
        for key in [key for key in fonts.attrib if key.endswith("Theme")]:
            del fonts.attrib[key]        # the fonts of the theme would win
        style.paragraph_format.space_before = Pt(before)
        style.paragraph_format.space_after = Pt(after)
        style.paragraph_format.line_spacing = LINES

    # ---- Paragraphs ----

    def _addBlocks(self, blocks: list, style: str = "Normal", left=None) -> None:
        for block in blocks:
            kind = block["type"]
            if kind in ("bulletList", "orderedList"):
                self._addList(block)
            elif kind == "blockquote":
                self._addBlocks(block.get("content", []), left=INDENT)
            elif kind == "horizontalRule":
                self._addLine()
            else:
                self._addParagraph(block, style, left)

    def _addParagraph(self, block: dict, style: str, left):
        attrs = block.get("attrs") or {}
        if block["type"] == "heading":
            style = f"Heading {attrs['level']}"
        paragraph = self.document.add_paragraph(style=style)
        form = paragraph.paragraph_format
        if left is not None:
            form.left_indent = left
        if attrs.get("textAlign") in ALIGN:
            form.alignment = ALIGN[attrs["textAlign"]]
        if attrs.get("spacing"):
            form.line_spacing = float(attrs["spacing"])
        if attrs.get("before") is not None:
            form.space_before = Pt(attrs["before"])
        if attrs.get("after") is not None:
            form.space_after = Pt(attrs["after"])
        if attrs.get("indent"):
            form.first_line_indent = INDENT
        for part in block.get("content", []):
            self._addText(paragraph, part, block["type"] == "codeBlock")
        return paragraph

    def _addList(self, block: dict, depth: int = 1) -> None:
        ordered = block["type"] == "orderedList"
        level = min(depth, MAX_LIST)
        name = ("List Number" if ordered else "List Bullet") + (f" {level}" if level > 1 else "")
        number = self._newNumber(name, (block.get("attrs") or {}).get("start") or 1) if ordered else None
        for item in block.get("content", []):
            for index, child in enumerate(item.get("content", [])):
                if child["type"] in ("bulletList", "orderedList"):
                    self._addList(child, depth + 1)
                elif index:              # a second paragraph, without a bullet
                    self._addBlocks([child], left=INDENT * level)
                else:
                    paragraph = self._addParagraph(child, name, None)
                    if number:
                        paragraph._p.get_or_add_pPr().get_or_add_numPr().get_or_add_numId().val = number

    def _newNumber(self, style: str, start: int) -> int:
        """Each numbered list counts on its own. Otherwise Word continues the last one."""
        numbering = self.document.part.numbering_part.element
        used = self.document.styles[style].element.pPr.numPr.numId.val
        number = numbering.add_num(numbering.num_having_numId(used).abstractNumId.val)
        number.add_lvlOverride(ilvl=0).add_startOverride(start)
        return number.numId

    def _addLine(self) -> None:
        """A paragraph without text and with a border below."""
        borders = OxmlElement("w:pBdr")
        border = OxmlElement("w:bottom")
        for key, value in (("val", "single"), ("sz", "6"), ("space", "1"), ("color", "auto")):
            border.set(qn(f"w:{key}"), value)
        borders.append(border)
        properties = self.document.add_paragraph()._p.get_or_add_pPr()
        properties.insert_element_before(borders, "w:spacing", "w:ind", "w:jc")

    # ---- Letters ----

    def _addText(self, paragraph, part: dict, code: bool) -> None:
        if part["type"] == "hardBreak":
            paragraph.add_run().add_break()
            return
        marks = {mark["type"]: mark.get("attrs") or {} for mark in part.get("marks", [])}
        run = paragraph.add_run(CONTROL.sub("", part.get("text", "")))
        run.bold = "bold" in marks or None           # None: whatever the style says
        run.italic = "italic" in marks or None
        run.underline = "underline" in marks or "link" in marks or None
        run.font.strike = "strike" in marks or None
        style = marks.get("textStyle", {})
        if style.get("fontFamily"):
            run.font.name = style["fontFamily"].split(",")[0].strip(" \"'")
        if code or "code" in marks:
            run.font.name = CODE_FONT
        size = readSize(style.get("fontSize"))
        if size:
            run.font.size = Pt(size)
        color = readColor(style.get("color"))
        if color:
            run.font.color.rgb = color
        if "link" in marks:
            self._addLink(paragraph, run, marks["link"].get("href") or "")

    def _addLink(self, paragraph, run, address: str) -> None:
        link = OxmlElement("w:hyperlink")
        link.set(qn("r:id"), paragraph.part.relate_to(address, RELATIONSHIP_TYPE.HYPERLINK, is_external=True))
        paragraph._p.append(link)
        link.append(run._r)              # the text moves inside the link


def readSize(text: str | None) -> float | None:
    """Points of "14pt" or "16px"."""
    found = re.fullmatch(r"([\d.]+)(pt|px)", text or "")
    return float(found[1]) * (0.75 if found[2] == "px" else 1) if found else None


def readColor(text: str | None) -> RGBColor | None:
    """A darker version of "#70a3cd" or "rgb(112, 163, 205)"."""
    text = text or ""
    if re.fullmatch(r"#[0-9a-fA-F]{6}", text):
        parts = bytes.fromhex(text[1:])
    elif text.startswith("rgb"):
        parts = [int(number) for number in re.findall(r"\d+", text)[:3]]
    else:
        return None
    return RGBColor(*(round(part * DARKEN) for part in parts))