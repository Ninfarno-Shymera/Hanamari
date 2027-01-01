// Each function creates one kind of control.

export function newButton(label, onclick) {
  const button = document.createElement("button")
  button.innerHTML = label
  button.onmousedown = (event) => event.preventDefault()     // the text keeps the focus
  button.onclick = onclick
  return button
}

// label, run(chain), active(editor): when it lights up
function button(item, editor) {
  const element = newButton(item.label, () => item.run(editor.chain().focus()).run())
  const refresh = () => element.classList.toggle("active", item.active?.(editor) ?? false)
  return [element, refresh]
}

// options, run(chain, value), value(editor): which option it shows
function menu(item, editor) {
  const element = document.createElement("select")
  for (const [value, text] of item.options) element.add(new Option(text, value))
  element.onchange = () => item.run(editor.chain().focus(), element.value).run()
  const refresh = () => { element.value = item.value(editor) }
  return [element, refresh]
}

// min, max, run(chain, number), value(editor)
function number(item, editor) {
  const element = document.createElement("span")
  const box = document.createElement("input")
  const refresh = () => { box.value = item.value(editor) }
  const change = (size) => {
    if (!(size > 0)) return refresh()                        // not a number: leave it as it was
    const limited = Math.min(Math.max(size, item.min), item.max)
    item.run(editor.chain().focus(), limited).run()
  }
  box.onchange = () => change(Number(box.value))
  element.append(
    newButton("−", () => change(item.value(editor) - 1)),
    box,
    newButton("+", () => change(item.value(editor) + 1)),
  )
  return [element, refresh]
}

// label, colors, run(chain, color), value(editor)
function palette(item, editor) {
  const element = document.createElement("span")
  const list = document.createElement("span")
  list.className = "palette"
  list.hidden = true
  const opener = newButton(item.label, () => { list.hidden = !list.hidden })

  for (const [color, name] of item.colors) {
    const swatch = newButton("", () => {
      item.run(editor.chain().focus(), color).run()
      list.hidden = true
    })
    swatch.title = name
    swatch.style.background = color || "var(--text)"
    list.append(swatch)
  }
  document.addEventListener("mousedown", (event) => {
    if (!element.contains(event.target)) list.hidden = true
  })

  element.append(opener, list)
  const refresh = () => { opener.style.color = item.value(editor) }
  return [element, refresh]
}

export const CONTROLS = { button, menu, number, palette }