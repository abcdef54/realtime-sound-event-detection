import { useEffect, useRef, useState } from "react";

export function useReaderFullscreen() {
  const readerRef = useRef(null);
  const [native, setNative] = useState(false);
  const [fallback, setFallback] = useState(false);

  useEffect(() => {
    function sync() {
      setNative(document.fullscreenElement === readerRef.current);
    }
    document.addEventListener("fullscreenchange", sync);
    return () => document.removeEventListener("fullscreenchange", sync);
  }, []);

  useEffect(() => {
    if (!fallback) return;
    const inactive = [];
    // Match native fullscreen by keeping background controls out of the tab order.
    for (let node = readerRef.current; node && node !== document.body; node = node.parentElement) {
      for (const sibling of node.parentElement.children) {
        if (sibling === node || !(sibling instanceof HTMLElement) || sibling.inert) continue;
        sibling.inert = true;
        inactive.push(sibling);
      }
    }
    function onKey(event) {
      if (event.key === "Escape") setFallback(false);
    }
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("keydown", onKey);
      for (const sibling of inactive) sibling.inert = false;
    };
  }, [fallback]);

  async function toggleFullscreen() {
    if (fallback) {
      setFallback(false);
      return;
    }
    const reader = readerRef.current;
    if (native) {
      await document.exitFullscreen();
      return;
    }
    if (document.fullscreenEnabled && reader.requestFullscreen) {
      try {
        await reader.requestFullscreen();
        return;
      } catch {
        // Embedded browsers can reject fullscreen even when they expose the API.
      }
    }
    if (reader.isConnected) setFallback(true);
  }

  return { readerRef, expanded: native || fallback, toggleFullscreen };
}
