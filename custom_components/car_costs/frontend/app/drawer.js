/* On a phone the list lies over the map as a sheet with three heights: closed (the cheapest in one
 * row), half and open (all the map's room). Its head is dragged, or its handle tapped. On a wide
 * screen the list has its own column and none of this applies. */

const NEXT = { closed: "half", half: "open", open: "closed" };
const ORDER = ["closed", "half", "open"];
export const phone = () => matchMedia("(max-width:899px)").matches;

export function drawer(side, { state = "closed", changed } = {}) {
  const head = side.querySelector(".listhead"), room = side.parentElement;
  let now = ORDER.includes(state) ? state : "closed", closed = 0, drag = null, moved = false;

  const heights = () => {
    const all = room.clientHeight;
    return { closed, half: Math.max(closed, Math.min(all - 64, Math.max(all * 0.72, 400))), open: all };
  };
  function apply() {
    if (drag && moved) return;
    if (!phone()) {
      side.style.height = ""; delete side.dataset.state; room.style.removeProperty("--under");
      return;
    }
    // closed is as high as its head is when closed: measured with that look
    side.dataset.state = "closed";
    closed = head.offsetHeight + 2;
    side.dataset.state = now;
    const h = heights();
    side.style.height = `${Math.round(h[now])}px`;
    room.style.setProperty("--under", `${Math.round(now === "open" ? h.closed : h[now])}px`);
  }
  function set(next) {
    if (next === now) return apply();
    now = next;
    apply();
    changed?.(now);
  }

  // followed on the window: a quick pointer is soon off the head
  const move = (e) => {
    if (!drag || e.pointerId !== drag.id) return;
    const dy = e.clientY - drag.y;
    if (!moved) {
      if (Math.abs(dy) < 8) return;
      moved = true;
      side.classList.add("dragging");
      side.dataset.state = "half";          // the list shows while it is pulled
    }
    side.style.height = `${Math.round(Math.min(room.clientHeight, Math.max(closed, drag.h - dy)))}px`;
  };
  const release = (e) => {
    if (!drag || e.pointerId !== drag.id) return;
    removeEventListener("pointermove", move);
    removeEventListener("pointerup", release);
    removeEventListener("pointercancel", release);
    const from = drag.h;
    drag = null;
    if (!moved) return;
    side.classList.remove("dragging");
    const height = side.offsetHeight, h = heights();
    let next = ORDER.reduce((a, b) => (Math.abs(h[b] - height) < Math.abs(h[a] - height) ? b : a));
    if (next === now && Math.abs(height - from) > 40) next = ORDER[Math.min(2, Math.max(0, ORDER.indexOf(now) + Math.sign(height - from)))];
    if (next === now) apply(); else set(next);
  };
  head.addEventListener("pointerdown", (e) => {
    moved = false;
    if (!phone() || e.button) return;
    drag = { y: e.clientY, h: side.offsetHeight, id: e.pointerId };
    addEventListener("pointermove", move);
    addEventListener("pointerup", release);
    addEventListener("pointercancel", release);
  });
  // what was a drag is not a tap on what lay under the finger
  head.addEventListener("click", (e) => {
    if (moved) { moved = false; e.stopPropagation(); e.preventDefault(); return; }
    if (e.target.closest("[data-grip]")) { e.stopPropagation(); set(NEXT[now]); }
  }, true);

  const watch = new ResizeObserver(() => { if (side.isConnected) apply(); });
  watch.observe(room);
  for (const part of head.children) watch.observe(part);
  apply();
  return { apply, set, get state() { return now; } };
}
