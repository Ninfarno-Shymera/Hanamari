import { Extension } from "@tiptap/core"

const TYPES = ["paragraph", "heading"]
const FIRST_LINE = "36pt"            // The same as a Tab in Google Docs
const SINGLE = 1.2                   // Height of a single line. Docs counts from here

// Two things that a paragraph can have: line spacing and an indented first line
export const ParagraphFormat = Extension.create({
  name: "paragraphFormat",

  addGlobalAttributes() {
    return [{
      types: TYPES,
      attributes: {
        spacing: {
          default: null,
          parseHTML: (element) => readSpacing(element.style.lineHeight),
          renderHTML: ({ spacing }) => spacing ? { style: `line-height: ${spacing * SINGLE}` } : {},
        },
        before: {
          default: null,
          parseHTML: ({ style }) => readPoints(style.paddingTop) || readPoints(style.marginTop),
          // Padding, because the browser joins the margins of two paragraphs
          renderHTML: ({ before }) => before === null ? {} : { style: `margin-top: 0pt; padding-top: ${before}pt` },
        },
        after: {
          default: null,
          parseHTML: ({ style }) => readPoints(style.marginBottom),
          renderHTML: ({ after }) => after === null ? {} : { style: `margin-bottom: ${after}pt` },
        },
        indent: {
          default: false,
          keepOnSplit: false,        // Enter starts a paragraph without it
          parseHTML: (element) => parseFloat(element.style.textIndent) > 0,
          renderHTML: ({ indent }) => indent ? { style: `text-indent: ${FIRST_LINE}` } : {},
        },
      },
    }]
  },

  // A paragraph pasted on an empty line keeps its own format
  extendNodeSchema(node) {
    return node.name === "paragraph" ? { definingForContent: true } : {}
  },

  addCommands() {
    const change = (attributes) => ({ commands }) =>
      TYPES.map((type) => commands.updateAttributes(type, attributes)).some(Boolean)
    return {
      setSpacing: (values) => change(values), 
      setIndent: (indent) => change({ indent }),
      toggleIndent: () => ({ editor, commands }) => commands.setIndent(!editor.isActive({ indent: true })),
    }
  },

  addKeyboardShortcuts() {
    const inList = () => this.editor.isActive("listItem")
    // They always return true: otherwise Tab would jump out of the text
    return {
      Tab: ({ editor }) => {
        inList() ? editor.commands.sinkListItem("listItem") : editor.commands.setIndent(true)
        return true
      },
      "Shift-Tab": ({ editor }) => {
        inList() ? editor.commands.liftListItem("listItem") : editor.commands.setIndent(false)
        return true
      },
      Backspace: ({ editor }) => {
        const { empty, $from } = editor.state.selection
        const atStart = empty && $from.parentOffset === 0 && $from.parent.attrs.indent
        return atStart ? editor.commands.setIndent(false) : false
      },
    }
  },
})

// Only points, as Docs and Word write them
function readPoints(size) {
  return size.endsWith("pt") ? parseFloat(size) : null
}

// Only plain numbers: "1.38" is 1.15 in Docs
function readSpacing(height) {
  return /^[\d.]+$/.test(height) ? Math.round(height / SINGLE * 100) / 100 : null
}