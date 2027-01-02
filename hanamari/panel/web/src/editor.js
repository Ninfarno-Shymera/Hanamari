import { Editor } from "@tiptap/core"
import StarterKit from "@tiptap/starter-kit"
import { TextAlign } from "@tiptap/extension-text-align"
import { Color, FontFamily, FontSize, TextStyle } from "@tiptap/extension-text-style"

import { cleanPaste } from "./paste.js"
import { buildToolbar } from "./toolbar.js"
import { ParagraphFormat } from "./paragraph.js"
import { startCounter } from "./counter.js"
import { startTabs } from "./tabs.js"
import { Search, startFind } from "./find.js"
import { startReading } from "./reading.js"
import { startPrint } from "./print.js"

const page = document.querySelector("#editor")
const toolbar = document.querySelector("#toolbar")
const panel = document.querySelector("#tabs")
const EMPTY = { tabs: [{ name: "Tab 1", content: "" }] }

function openDocument(bridge, body) {
  const file = body ? JSON.parse(body) : EMPTY

  const editor = new Editor({
    element: page,
    extensions: [
      StarterKit.configure({ link: { openOnClick: false, autolink: false, markdownLinks: true } }),
      TextAlign.configure({ types: ["paragraph", "heading"], defaultAlignment: "left" }),
      TextStyle, FontFamily, FontSize, Color,
      ParagraphFormat, Search,
    ],
    editorProps: {
      transformPastedHTML: cleanPaste,
      handleClick: (view, position, event) => openLink(bridge, event),
    },
  })
  const readTabs = startTabs(panel, toolbar, editor, file, () => bridge.change(JSON.stringify(file)))
  buildToolbar(toolbar, editor)
  startCounter(editor, bridge)
  const openFind = startFind(document.querySelector("main"), editor)
  bridge.findRequested.connect(openFind)
  bridge.readingChanged.connect(startReading(page, editor))
  bridge.printRequested.connect(startPrint(document.querySelector("#print"), editor, readTabs, bridge))
}

function openLink(bridge, event) {
  const link = event.target.closest("a")
  if (!link || !event.ctrlKey) return false
  bridge.openLink(link.href)
  return true
}

new QWebChannel(qt.webChannelTransport, (channel) => {
  const bridge = channel.objects.bridge

  bridge.start((body) => {
    try {
      openDocument(bridge, body)
    } catch (error) {
      console.error(error)
      page.textContent = "This document cannot be shown. Its text was not changed."
    }
  })
})