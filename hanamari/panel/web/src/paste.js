const MIN_LIGHT = 0.17          // Darker colors are hard to read on the black sheet

// How bright a color looks, from 0 (black) to 1 (white)
function light(color) {
  const [red, green, blue] = (color.match(/\d+/g) ?? [0, 0, 0]).map((value) => (value / 255) ** 2.2)
  return 0.21 * red + 0.72 * green + 0.07 * blue
}

// Text from other programs comes in black and with a white background: remove both
export function cleanPaste(html) {
  const page = new DOMParser().parseFromString(html, "text/html")
  for (const element of page.querySelectorAll("[style]")) {
    element.style.background = ""
    if (light(element.style.color) < MIN_LIGHT) element.style.color = ""
  }
  return page.body.innerHTML
}