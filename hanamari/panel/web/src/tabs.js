import { EditorState, Selection } from "@tiptap/pm/state"

import { newButton } from "./controls.js"
import { enableDrag } from "./drag.js"

const ICON = `<svg viewBox="0 0 16 16"><path d="M1 3h14M1 8h14M1 13h14"/></svg>`

const MAX_DEPTH = 3                  // tab, subtab and one more, like Docs

// The tabs of a document. file is { tabs: [{ name, content, tabs }] }: a tab can have its own
export function startTabs(panel, toolbar, editor, file, save) {
  const { schema, plugins } = editor.state
  const states = new Map()           // tab -> its text, its cursor and its own Ctrl+Z
  const closed = new Set()           // tabs that hide their subtabs
  const rows = new Map()             // tab -> what is seen of it
  let current = null

  // ---- The tree ----

  // Every tab in order, with the list where it lives
  function* walk(list = file.tabs, depth = 0, parent = null) {
    for (const tab of list) {
      yield { tab, list, depth, parent }
      yield* walk(tab.tabs ?? [], depth + 1, tab)
    }
  }

  const place = (tab) => [...walk()].find((one) => one.tab === tab)
  const family = (tab) => [tab, ...[...walk(tab.tabs ?? [])].map((one) => one.tab)]      // with its subtabs
  const levels = (tab) => 1 + Math.max(0, ...(tab.tabs ?? []).map(levels))
  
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

  function add(parent = null) {
    const tab = { name: `Tab ${[...walk()].length + 1}`, content: "" }
    states.set(tab, newState(""))
    putInside(tab, parent)
    show(tab)
    draw()
    save()
  }

  // At the end of another tab, or of the document
  function putInside(tab, parent) {
    if (!parent) return file.tabs.push(tab)
    parent.tabs ??= []
    parent.tabs.push(tab)
    closed.delete(parent)
  }

  function move(tab, step) {
    const { list } = place(tab)
    const from = list.indexOf(tab)
    list.splice(from, 1)
    list.splice(from + step, 0, tab)
    draw()
    save()
  }

  // Into the tab above
  function moveInside(tab) {
    const { list } = place(tab)
    const from = list.indexOf(tab)
    list.splice(from, 1)
    putInside(tab, list[from - 1])
    draw()
    save()
  }

  // Right after the tab that had it
  function moveOutside(tab) {
    const { list, parent } = place(tab)
    const outside = place(parent).list
    list.splice(list.indexOf(tab), 1)
    outside.splice(outside.indexOf(parent) + 1, 0, tab)
    draw()
    save()
  }

  // While dragging: the edges of a row are before and after it, and the middle is inside
  function landing(tab, target, part) {
    if (!editor.isEditable || family(tab).includes(target)) return ""          // never inside itself
    const open = target.tabs?.length && !closed.has(target)
    const where = part < 0.3 ? "before" : part > 0.7 && !open ? "after" : "inside"
    const depth = place(target).depth + (where === "inside" ? 1 : 0)
    return depth + levels(tab) <= MAX_DEPTH ? where : ""
  }

  function drop(tab, target, where) {
    const { list } = place(tab)
    list.splice(list.indexOf(tab), 1)
    if (where === "inside") putInside(tab, target)
    else {
      const goal = place(target).list
      goal.splice(goal.indexOf(target) + (where === "after" ? 1 : 0), 0, tab)
    }
    draw()
    save()
  }

  function remove(tab) {
    const { list } = place(tab)
    const before = [...walk()].map((one) => one.tab)
    const gone = family(tab)
    list.splice(list.indexOf(tab), 1)
    if (gone.includes(current)) {
      const above = before[before.indexOf(tab) - 1]
      show(above ?? file.tabs[0])
    }
    gone.forEach((one) => states.delete(one))
    draw()
    save()
  }

  function rename(tab, label) {
    if (!editor.isEditable) return             // reading mode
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

  function openMenu(tab) {
    closeMenu()
    const { list, depth, parent } = place(tab)
    const index = list.indexOf(tab)
    const menu = document.createElement("div")
    menu.className = "menu"
    const option = (text, run) => menu.append(newButton(text, () => { closeMenu(); run() }))

    option("Rename", () => rename(tab, rows.get(tab).querySelector(".name")))
    if (depth + 1 < MAX_DEPTH) option("Add subtab", () => add(tab))
    if (index > 0) option("Move up", () => move(tab, -1))
    if (index < list.length - 1) option("Move down", () => move(tab, 1))
    if (index > 0 && depth + levels(tab) < MAX_DEPTH) option("Move inside", () => moveInside(tab))
    if (parent) option("Move outside", () => moveOutside(tab))

    const subtabs = family(tab).length - 1
    if (subtabs + 1 < [...walk()].length) {
      const button = newButton("Delete", () => {         // the second click deletes it
        button.textContent = subtabs ? `Delete with ${subtabs} inside?` : "Delete forever?"
        button.onclick = () => { closeMenu(); remove(tab) }
      })
      menu.append(button)
    }
    rows.get(tab).append(menu)
  }

  function draw() {
    const head = document.createElement("div")
    head.append("Tabs", newButton("+", () => add()))
    head.className = "head"
    panel.replaceChildren(head)
    rows.clear()
    drawList(file.tabs, 0)
    highlight()
  }

  function drawList(list, depth) {
    for (const tab of list) {
      const row = document.createElement("div")
      row.className = "tab"
      row.style.paddingLeft = `${depth * 14}px`
      const label = newButton("", () => show(tab))
      label.textContent = tab.name             // as text: a name is never HTML
      label.title = tab.name
      label.className = "name"
      label.ondblclick = () => rename(tab, label)
      row.append(buildArrow(tab), label, newButton("⋮", () => openMenu(tab)))
      panel.append(row)
      rows.set(tab, row)
      if (tab.tabs && !closed.has(tab)) drawList(tab.tabs, depth + 1)
    }
  }

  // Shows or hides the subtabs. It takes up space even when there are none
  function buildArrow(tab) {
    const arrow = newButton(closed.has(tab) ? "▸" : "▾", () => {
      closed.has(tab) ? closed.delete(tab) : closed.add(tab)
      draw()
    })
    arrow.className = "arrow"
    arrow.style.visibility = tab.tabs?.length ? "visible" : "hidden"
    return arrow
  }

  function highlight() {
    for (const [tab, row] of rows) row.classList.toggle("active", tab === current)
  }

  document.addEventListener("mousedown", (event) => {
    if (!event.target.closest(".menu")) closeMenu()
  })

  enableDrag(panel, rows, landing, drop)
  for (const { tab } of walk()) states.set(tab, newState(tab.content))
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
  panel.hidden = [...walk()].length === 1
  toggle.classList.toggle("active", !panel.hidden)

  // The text of every tab, or only of the open one
  return (all) => all ? [...walk()].map((one) => one.tab.content) : [current.content]
}