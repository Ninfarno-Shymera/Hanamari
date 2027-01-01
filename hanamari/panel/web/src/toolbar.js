import { CONTROLS } from "./controls.js"

const FONT = "Times New Roman"
const SPACINGS = [["1", "1.0"], ["1.15", "1.15"], ["1.5", "1.5"], ["2", "2.0"]]
const SIZES = [12, 20, 16, 14]                     // text, title 1, 2 and 3 (same as editor.css)

const STYLES = [["0", "Text"], ["1", "Title 1"], ["2", "Title 2"], ["3", "Title 3"]]
const FONTS = [FONT, "Georgia", "Cambria", "Calibri", "Arial", "Courier New"].map((name) => [name, name])
const COLORS = [
  ["", "Normal"], ["#8b9bab", "Gray"], ["#baeefb", "Ice"], ["#70a3cd", "Blue"], ["#7f8cff", "Indigo"],
  ["#b79cf0", "Violet"], ["#f09ac4", "Pink"], ["#f07f7f", "Red"], ["#6fd08c", "Green"], ["#5fd3c4", "Turquoise"],
]

const icon = (lines) => `<svg viewBox="0 0 16 16"><path d="${lines}"/></svg>`
const level = (editor) => editor.getAttributes("heading").level ?? 0
const letter = (editor) => editor.getAttributes("textStyle")
const spacing = (editor) => editor.state.selection.$from.parent.attrs.spacing ?? 1.15

// Each list is a group. Without a type, it is a button.
const GROUPS = [
  [
    { label: "↶", title: "Undo (Ctrl+Z)", run: (chain) => chain.undo() },
    { label: "↷", title: "Redo (Ctrl+Y)", run: (chain) => chain.redo() },
  ],
  [
    { type: "menu", title: "Text style", options: STYLES,
      run: (chain, value) => value === "0" ? chain.setParagraph() : chain.setHeading({ level: Number(value) }),
      value: (editor) => String(level(editor)) },
    { type: "menu", title: "Font", options: FONTS,
      run: (chain, name) => name === FONT ? chain.unsetFontFamily() : chain.setFontFamily(name),
      value: (editor) => (letter(editor).fontFamily || FONT).split(",")[0].replace(/["']/g, "") },
  ],
  [
    { type: "number", title: "Font size", min: 6, max: 96,
      run: (chain, size) => chain.setFontSize(`${size}pt`),
      value: (editor) => parseFloat(letter(editor).fontSize) || SIZES[level(editor)] },
  ],
  [
    mark("bold", "<b>B</b>", "Bold (Ctrl+B)", (chain) => chain.toggleBold()),
    mark("italic", "<i>I</i>", "Italic (Ctrl+I)", (chain) => chain.toggleItalic()),
    mark("underline", "<u>U</u>", "Underline (Ctrl+U)", (chain) => chain.toggleUnderline()),
    { type: "palette", label: "A", title: "Text color", colors: COLORS,
      run: (chain, color) => color ? chain.setColor(color) : chain.unsetColor(),
      value: (editor) => letter(editor).color ?? "" },
  ],
  [
    align("left", "M1 3h14M1 8h8M1 13h11"),
    align("center", "M1 3h14M4 8h8M2.5 13h11"),
    align("right", "M1 3h14M7 8h8M4 13h11"),
    align("justify", "M1 3h14M1 8h14M1 13h14"),
  ],
  [
    { type: "menu", title: "Line spacing", options: SPACINGS,
      run: (chain, value) => chain.setSpacing(Number(value)),
      value: (editor) => String(spacing(editor)) },
    { label: icon("M7 3h8M1 8h14M1 13h14M1 1l3 2l-3 2"), title: "Indent first line (Tab)",
      run: (chain) => chain.toggleIndent(), active: (editor) => editor.isActive({ indent: true }) },
  ],
  [
    mark("bulletList", icon("M6 3h9M6 8h9M6 13h9M1 3h2M1 8h2M1 13h2"), "Bulleted list", (chain) => chain.toggleBulletList()),
    mark("orderedList", icon("M7 3h8M7 8h8M7 13h8M2.5 1v5M1 10h2.5v2h-2v2h2.5"), "Numbered list", (chain) => chain.toggleOrderedList()),
    { label: icon("M2 3h9M6.5 3v10M10 10l4 4M14 10l-4 4"), title: "Clear format",
      run: (chain) => chain.clearNodes().unsetTextAlign().setSpacing(null).setIndent(false).unsetAllMarks() },
  ],
]

// A button that lights up when the cursor is inside that format
function mark(name, label, title, run) {
  return { label, title, run, active: (editor) => editor.isActive(name) }
}

function align(side, lines) {
  return {
    label: icon(lines), title: `Align: ${side}`,
    run: (chain) => chain.setTextAlign(side),
    active: (editor) => editor.isActive({ textAlign: side }),
  }
}

export function buildToolbar(bar, editor) {
  const updates = []

  for (const items of GROUPS) {
    const group = document.createElement("div")
    for (const item of items) {
      const [element, refresh] = CONTROLS[item.type ?? "button"](item, editor)
      element.title = item.title
      group.append(element)
      updates.push(refresh)
    }
    bar.append(group)
  }

  const refreshAll = () => updates.forEach((refresh) => refresh())
  editor.on("transaction", refreshAll)
  refreshAll()
}