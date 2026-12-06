// 0.5.0rc1: after a QR is saved the app shows a screen that stays ("✓ QR salvato – station · code"),
// not a message that goes. The checks wait for it, then close it as a person would.

/** true when the screen after a scan shows this text (and it was closed). */
export async function savedHas(page, text, timeout = 15000) {
  const seen = await page.waitForFunction((t) => {
    const s = document.querySelector("#qr-saved.in");
    return !!s && s.textContent.includes(t);
  }, text, { timeout }).then(() => true, () => false);
  if (seen) {
    await page.locator("#qr-saved [data-close]").first().click().catch(() => {});
    await page.waitForSelector("#qr-saved", { state: "detached", timeout: 3000 }).catch(() => {});
  }
  return seen;
}
