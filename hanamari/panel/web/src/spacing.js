import { newButton } from "./controls.js"

const LINES = [[1, "Single"], [1.15, "1.15"], [1.5, "1.5"], [2, "Double"]]
const NORMAL = 1.15
const SPACE = 10                     // Points added before or after a paragraph
const PX_TO_PT = 0.75

// Name in the paragraph, text, smallest and biggest value
const BOXES = [["spacing", "Lines", 0.5, 5], ["before", "Before (pt)", 0, 100], ["after", "After (pt)", 0, 100]]

// The first paragraph of the selection
function firstParagraph({ doc, selection }) {
  let found = null
  doc.nodesBetween(selection.from, selection.to, (node, position) => {
    if (!found && node.isTextblock) found = { node, position }
    return !found
  })
  return found
}

const linesOf = (editor) => firstParagraph(editor.state)?.node.attrs.spacing ?? NORMAL

// What is really seen: titles and lists have their own spaces in editor.css
function readValues(editor) {
  const style = getComputedStyle(editor.view.nodeDOM(firstParagraph(editor.state).position))
  const points = (...sizes) => Math.round(sizes.reduce((sum, size) => sum + parseFloat(size), 0) * PX_TO_PT)
  return {
    spacing: linesOf(editor),
    before: points(style.marginTop, style.paddingTop),
    after: points(style.marginBottom),
  }
}


// The button with the line spacing, and its menu
export function spacing(item, editor) {
  const element = document.createElement("span")
  const list = document.createElement("div")
  list.className = "spacing"
  list.hidden = true
  const opener = newButton("", () => { list.hidden = !list.hidden; refresh() })
  const updates = []                 // What each row does when the cursor moves

  const change = (values) => editor.commands.setSpacing(values)
  const addLine = () => list.append(document.createElement("hr"))

  function addOption(run) {
    const option = newButton("", () => { run(); list.hidden = true })
    list.append(option)
    return option
  }

  function addLines(lines, text) {
    const option = addOption(() => change({ spacing: lines }))
    option.textContent = text
    updates.push((values) => option.classList.toggle("checked", values.spacing === lines))
  }

  // name: "before" or "after"
  function addSpace(name) {
    const option = addOption(() => change({ [name]: readValues(editor)[name] ? 0 : SPACE }))
    updates.push((values) => { option.textContent = `${values[name] ? "Remove" : "Add"} space ${name}` })
  }

  function addBox(name, text, min, max) {
    const label = document.createElement("label")
    const box = document.createElement("input")
    box.onchange = () => {
      const number = parseFloat(box.value.replace(",", "."))
      if (Number.isNaN(number)) refresh()                      // not a number: leave it as it was
      else change({ [name]: Math.min(Math.max(number, min), max) })
    }
    label.append(text, box)
    list.append(label)
    updates.push((values) => { box.value = values[name] })
  }

  function refresh() {
    opener.textContent = `${linesOf(editor)} ▾`
    if (list.hidden) return
    const values = readValues(editor)
    updates.forEach((update) => update(values))
  }

  for (const [lines, text] of LINES) addLines(lines, text)
  addLine()
  addSpace("before")
  addSpace("after")
  addLine()
  for (const box of BOXES) addBox(...box)

  list.onkeydown = (event) => {
    if (event.key !== "Escape") return
    list.hidden = true
    editor.view.focus()
  }
  document.addEventListener("mousedown", (event) => {
    if (!element.contains(event.target)) list.hidden = true
  })

  element.append(opener, list)
  return [element, refresh]
}