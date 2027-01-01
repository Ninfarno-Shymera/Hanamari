import { EditorState, Selection } from "@tiptap/pm/state"

import { newButton } from "./controls.js"

const ICON = `<svg viewBox="0 0 16 16"><path d="M1 3h14M1 8h14M1 13h14"/></svg>`

// The list of tabs of a document. file is { tabs: [{ name, content }] }
export function startTabs(panel, toolbar, editor, file, save) {
  const { schema, plugins } = editor.state
  const states = new Map()           // tab -> its text, its cursor and its own Ctrl+Z
  let current = null

  // ---- The text of each tab ----

  function newState(content) {
    const doc = content ? schema.nodeFromJSON(content) : schema.topNodeType.createAndFill()
    doc.check()                      // it fails if the document has something unknown
    return EditorState.create({ doc, plugins, selection: Selection.atEnd(doc) })
  }

  function show(tab) {
    if (tab === current) return
    if (current) states.set(current, editor.state)
    current = tab
    editor.view.updateState(states.get(tab))
    editor.view.dispatch(editor.state.tr.scrollIntoView())      // tells the toolbar and the counter
    editor.view.focus()
    highlight()
  }

  editor.on("update", () => {
    current.content = editor.getJSON()
    save()
  })

  // ---- What can be done with them ----

  function add() {
    const tab = { name: `Tab ${file.tabs.length + 1}`, content: "" }
    states.set(tab, newState(""))
    file.tabs.push(tab)
    show(tab)
    draw()
    save()
  }

  function move(tab, step) {
    const from = file.tabs.indexOf(tab)
    file.tabs.splice(from, 1)
    file.tabs.splice(from + step, 0, tab)
    draw()
    save()
  }

  function remove(tab) {
    const index = file.tabs.indexOf(tab)
    file.tabs.splice(index, 1)
    if (tab === current) show(file.tabs[Math.max(index - 1, 0)])
    states.delete(tab)
    draw()
    save()
  }

  function rename(tab, label) {
    const box = document.createElement("input")
    box.value = tab.name
    const finish = (name) => {
      box.onblur = null                        // removing the box also takes its focus
      if (name && name !== tab.name) {
        tab.name = name
        save()
      }
      draw()
      editor.view.focus()
    }
    box.onblur = () => finish(box.value.trim())
    box.onkeydown = (event) => {
      if (event.key !== "Enter" && event.key !== "Escape") return
      event.preventDefault()                   // otherwise Enter also reaches the text
      finish(event.key === "Enter" ? box.value.trim() : "")
    }
    label.replaceWith(box)
    box.focus()
    box.select()
  }

  // ---- What is seen ----

  function closeMenu() {
    panel.querySelector(".menu")?.remove()
  }

  function openMenu(tab, row, label) {
    closeMenu()
    const index = file.tabs.indexOf(tab)
    const menu = document.createElement("div")
    menu.className = "menu"
    const option = (text, run) => menu.append(newButton(text, () => { closeMenu(); run() }))

    option("Rename", () => rename(tab, label))
    if (index > 0) option("Move up", () => move(tab, -1))
    if (index < file.tabs.length - 1) option("Move down", () => move(tab, 1))
    if (file.tabs.length > 1) {
      const button = newButton("Delete", () => {
        button.textContent = "Delete forever?"           // the second click deletes it
        button.onclick = () => { closeMenu(); remove(tab) }
      })
      menu.append(button)
    }
    row.append(menu)
  }

  function draw() {
    const head = document.createElement("div")
    head.append("Tabs", newButton("+", add))
    head.className = "head"
    panel.replaceChildren(head)

    for (const tab of file.tabs) {
      const row = document.createElement("div")
      row.className = "tab"
      const label = newButton("", () => show(tab))
      label.textContent = tab.name             // as text: a name is never HTML
      label.title = tab.name
      label.className = "name"
      label.ondblclick = () => rename(tab, label)
      row.append(label, newButton("⋮", () => openMenu(tab, row, label)))
      panel.append(row)
    }
    highlight()
  }

  function highlight() {
    const rows = panel.querySelectorAll(".tab")
    rows.forEach((row, index) => row.classList.toggle("active", file.tabs[index] === current))
  }

  document.addEventListener("mousedown", (event) => {
    if (!event.target.closest(".menu")) closeMenu()
  })

  for (const tab of file.tabs) states.set(tab, newState(tab.content))
  show(file.tabs[0])
  draw()

  // The button that opens and closes the panel
  const group = document.createElement("div")
  const toggle = newButton(ICON, () => {
    panel.hidden = !panel.hidden
    toggle.classList.toggle("active", !panel.hidden)
  })
  toggle.title = "Tabs"
  group.append(toggle)
  toolbar.prepend(group)
  panel.hidden = file.tabs.length === 1
  toggle.classList.toggle("active", !panel.hidden)
}