import { DOMSerializer } from "@tiptap/pm/model"

// Prepares the white version of the text, the one that goes to the PDF
export function startPrint(place, editor, readTabs, bridge) {
  const { schema } = editor
  const serializer = DOMSerializer.fromSchema(schema)

  function buildTab(content) {
    const sheet = document.createElement("div")
    sheet.className = "tiptap"
    if (content) sheet.append(serializer.serializeFragment(schema.nodeFromJSON(content).content))
    for (const { style } of sheet.querySelectorAll("[style]")) {
      if (style.color) style.color = `color-mix(in srgb, ${style.color} 45%, black)`     // darker, for white paper
    }
    return sheet
  }

  return (all) => {
    const tabs = readTabs(all)
    place.replaceChildren(...tabs.map(buildTab))
    bridge.printReady(JSON.stringify(tabs))
  }
}