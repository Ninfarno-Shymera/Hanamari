// Reading mode: only the text is seen, and it cannot be changed
export function startReading(page, editor) {
  page.tabIndex = -1                 // it can have the focus: the arrows scroll it

  return (reading) => {
    editor.setEditable(!reading, false)        // false: nothing changed, so nothing to save
    document.body.classList.toggle("reading", reading)
    reading ? page.focus() : editor.view.focus()
  }
}