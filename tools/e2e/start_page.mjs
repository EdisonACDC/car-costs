// 0.5.0b10: the app opens on the car. The older checks expect the overview first: every context
// opens there unless it is made with { carFirst: true } (the checks of the start page itself).
export function overviewFirst(browser) {
  const plain = browser.newContext.bind(browser);
  browser.newContext = async (options = {}) => {
    const { carFirst, ...rest } = options;
    const context = await plain(rest);
    if (!carFirst) await context.addInitScript(() => { try { if (!localStorage.getItem("car_costs_start")) localStorage.setItem("car_costs_start", "overview"); } catch { /* none */ } });
    return context;
  };
  return browser;
}
