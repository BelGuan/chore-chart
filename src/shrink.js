// Phone photos are 3 to 10 MB. Redraw them smaller before uploading.
// Only the picture is redrawn, so the location and time saved in the file are left behind.
const LONGEST_SIDE = 1600

export async function shrink(file) {
  const url = URL.createObjectURL(file)
  try {
    const img = new Image()
    img.src = url
    await img.decode()
    const scale = Math.min(1, LONGEST_SIDE / Math.max(img.naturalWidth, img.naturalHeight))
    const canvas = document.createElement('canvas')
    canvas.width = Math.round(img.naturalWidth * scale)
    canvas.height = Math.round(img.naturalHeight * scale)
    const ctx = canvas.getContext('2d')
    ctx.fillStyle = '#fff' // JPEG has no see-through pixels
    ctx.fillRect(0, 0, canvas.width, canvas.height)
    ctx.drawImage(img, 0, 0, canvas.width, canvas.height)
    const blob = await new Promise((done) => canvas.toBlob(done, 'image/jpeg', 0.82))
    if (!blob) throw new Error('empty')
    return blob
  } catch {
    throw new Error("This phone can't open that photo. Try taking a new one.")
  } finally {
    URL.revokeObjectURL(url)
  }
}
