import { Extension } from "@tiptap/core"
import { TextSelection } from "@tiptap/pm/state"
import {
  findNext, findPrev, getMatchHighlights, getSearchState, replaceAll, replaceNext, search, SearchQuery, setSearchState,
} from "prosemirror-search"

import { newButton } from "./controls.js"

// It finds the words and highlights them
export const Search = Extension.create({
  name: "search",
  addProseMirrorPlugins: () => [search()],
})

function newBox(placeholder) {
  const box = document.createElement("input")
  box.placeholder = placeholder
  return box
}

// The small panel of Ctrl+F
export function startFind(place, editor) {
  const word = newBox("Find")
  const other = newBox("Replace with")
  const amount = document.createElement("span")
  const whole = document.createElement("input")
  whole.type = "checkbox"
  let query = new SearchQuery({ search: "" })

  const dispatch = (change) => editor.view.dispatch(change)

  // ---- Searching ----

  function update() {
    query = new SearchQuery({
      search: panel.hidden ? "" : word.value,
      replace: other.value.replaceAll("$", "$$$$"),        // a $ means something else there
      wholeWord: whole.checked,
      literal: true,
    })
    dispatch(setSearchState(editor.state.tr, query))
  }

  function run(command) {
    command(editor.state, dispatch)
    place.querySelector(".ProseMirror-active-search-match")?.scrollIntoView({ block: "center" })
  }

  // While typing: the first one from where the cursor is
  function searchFromHere() {
    update()
    const { doc, selection, tr } = editor.state
    dispatch(tr.setSelection(TextSelection.near(doc.resolve(selection.from))))
    run(findNext)
  }

  function changeAll() {
    const total = matches().length
    run(replaceAll)
    amount.textContent = `${total} replaced`
  }

  // ---- What is seen ----
  const matches = () => getMatchHighlights(editor.state).find().sort((a, b) => a.from - b.from)

  function refresh() {
    if (getSearchState(editor.state).query !== query) return update()      // another tab was opened
    const { from, to } = editor.state.selection
    const all = matches()
    const current = all.findIndex((one) => one.from === from && one.to === to) + 1
    amount.textContent = query.search ? `${current} of ${all.length}` : ""
  }

  function open() {
    const { doc, selection } = editor.state
    const selected = doc.textBetween(selection.from, selection.to, "\n").trim()
    if (selected && !selected.includes("\n")) word.value = selected
    panel.hidden = false
    word.value ? searchFromHere() : update()
    word.focus()
    word.select()
  }

  function close() {
    panel.hidden = true
    update()
    editor.isEditable ? editor.view.focus() : place.querySelector("#editor").focus()
  }
 
  // ---- The panel ----

  const panel = document.createElement("div")
  panel.id = "find"
  panel.hidden = true
  const first = document.createElement("div")
  first.append(word, amount, newButton("↑", () => run(findPrev)), newButton("↓", () => run(findNext)), newButton("✕", close))
  const second = document.createElement("div")
  second.append(other, newButton("Replace", () => run(replaceNext)), newButton("All", changeAll))
  const third = document.createElement("label")
  third.append(whole, "Whole word")
  panel.append(first, second, third)
  place.append(panel)

  word.oninput = searchFromHere
  other.oninput = update
  whole.onchange = searchFromHere
  editor.on("transaction", refresh)

    panel.onkeydown = (event) => {
    if (event.key === "Escape") close()
    if (event.key !== "Enter") return
    event.preventDefault()
    if (event.target !== other) run(event.shiftKey ? findPrev : findNext)
    else if (event.ctrlKey) changeAll()
    else run(replaceNext)
  }

  return open
}
