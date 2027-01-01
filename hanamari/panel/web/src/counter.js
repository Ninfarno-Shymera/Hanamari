const WORD = /[\p{L}\p{N}]+(?:['’.\-][\p{L}\p{N}]+)*/gu

function count(text) {
  const words = text.match(WORD) ?? []
  const characters = [...text.replaceAll("\n", "")]
  return [words.length, characters.length, characters.filter((one) => one.trim()).length]
}

// Tell Python the numbers of the whole text and of the selection
export function startCounter(editor, bridge) {
  let last = ""

  const refresh = () => {
    const { doc, selection } = editor.state
    const read = (from, to) => count(doc.textBetween(from, to, "\n", "\n"))
    const total = read(0, doc.content.size)
    const selected = read(selection.from, selection.to)
    const now = `${total} ${selected}`
    if (now === last) return
    last = now
    bridge.count(total, selected)
  }

  editor.on("transaction", refresh)
  refresh()
}