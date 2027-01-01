const START = 5                // Pixels to move before it counts as dragging
const MARKS = ["before", "inside", "after"]

// Drag the rows of the panel. rows is a Map: tab -> row
// place(tab, target, part) says where it would land ("" if it cannot), and drop puts it there
export function enableDrag(panel, rows, place, drop) {
  let held = null              // the tab under the button, and where it was pressed
  let landing = null           // where it would land now

  const tabOf = (element) => {
    const row = element?.closest("#tabs .tab")
    return [...rows.keys()].find((tab) => rows.get(tab) === row)
  }

  const clear = () => {
    for (const row of rows.values()) row.classList.remove(...MARKS)
    landing = null
  }

  panel.onpointerdown = (event) => {
    if (event.button !== 0 || !event.target.closest(".name")) return
    held = { tab: tabOf(event.target), y: event.clientY, moving: false }
  }

  panel.onpointermove = (event) => {
    if (!held) return
    if (!held.moving && Math.abs(event.clientY - held.y) < START) return
    if (!held.moving) panel.setPointerCapture(event.pointerId)      // follow it even outside
    held.moving = true
    clear()

    const target = tabOf(document.elementFromPoint(event.clientX, event.clientY))
    if (!target) return
    const box = rows.get(target).getBoundingClientRect()
    const part = (event.clientY - box.top) / box.height             // 0 is the top, 1 the bottom
    const where = place(held.tab, target, part)
    if (!where) return
    rows.get(target).classList.add(where)
    landing = { target, where }
  }

  panel.onpointerup = () => {
    const { tab, moving } = held ?? {}
    const end = landing
    held = null
    clear()
    if (moving && end) drop(tab, end.target, end.where)
  }

  panel.onpointercancel = () => {
    held = null
    clear()
  }
}