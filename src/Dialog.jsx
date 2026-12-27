import { useEffect, useRef } from 'react'

// The browser's own <dialog>: it handles Escape, focus and the dark backdrop.
export default function Dialog({ title, onClose, children }) {
  const ref = useRef(null)
  useEffect(() => {
    ref.current.showModal()
  }, [])
  function close() {
    ref.current.close() // gives focus back to the button that opened it
    onClose() // the browser's own "close" event can arrive late
  }
  return (
    <dialog ref={ref} className="paper" aria-label={title} onClose={onClose}>
      <header>
        <h2>{title}</h2>
        <button type="button" className="quiet" onClick={close}>Close</button>
      </header>
      {children}
    </dialog>
  )
}
