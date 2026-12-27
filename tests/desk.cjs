const { chromium } = require("../local/node_modules/playwright"),
  assert = require("node:assert/strict");
(async () => {
  const origin = "http://127.0.0.1:" + (process.env.PORT || "8761");
  const browser = await chromium.launch({ channel: "msedge", headless: true });
  try {
    const p = await browser.newPage({
      viewport: { width: 1440, height: 960 },
      deviceScaleFactor: 1,
    });
    p.setDefaultTimeout(8000);
    const errors = [];
    p.on("pageerror", (e) => errors.push(e.name));
    await p.route("**/*", (route) =>
      route.request().url().startsWith(origin + "/") &&
      !route.request().url().includes("/api/audit/live")
        ? route.continue()
        : route.abort(),
    );
    await p.goto(origin);
    await p.waitForSelector("article.selected");
    await p.evaluate(() => document.fonts.ready);
    await p.screenshot({ path: "local/desktop.png" });
    await p.click("#benchmark");
    await p.waitForSelector("#evidence:has-text('92.5%')");
    await p.click("#dismiss");
    await p.click("article.selected summary");
    await p.waitForSelector("details[open] pre");
    await p.click("[data-id=csv]");
    await p.waitForSelector("td.marked");
    await p.selectOption("#sample", "split_leakage_bug");
    await p.waitForSelector("article.DISCREPANCY:has-text('SPLIT_LEAKAGE')");
    await p.click("article.selected h3");
    await p.waitForSelector(".leak");
    await p.click("#verify");
    await p.waitForSelector("#status:has-text('Reverified')");
    await p.selectOption("#sample", "insufficient_evidence_abstain");
    await p.waitForSelector("article.ABSTAIN");
    await p.click("#filters button.ABSTAIN");
    assert.equal(await p.locator("article").count(), 1);
    for (const fmt of ["md", "json"]) {
      const [dl] = await Promise.all([
        p.waitForEvent("download"),
        p.click("#" + fmt),
      ]);
      assert.ok(dl.suggestedFilename().endsWith(fmt));
    }
    await p.click("#live");
    await p.check("#own");
    await p.fill("#secret", "dummy");
    await p.click("#close");
    assert.equal(await p.inputValue("#secret"), "");
    await p.setViewportSize({ width: 390, height: 844 });
    await p.screenshot({ path: "local/mobile.png", fullPage: true });
    assert.ok(
      await p.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    );
    assert.deepEqual(errors, []);
    console.log("Desk E2E passed");
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e.message);
  process.exitCode = 1;
});
