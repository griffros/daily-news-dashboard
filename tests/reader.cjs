const { chromium } = require("playwright");
const path = require("node:path");
const { pathToFileURL } = require("node:url");
const assert = require("node:assert/strict");
(async () => {
  const browser = await chromium.launch({
    channel: "msedge",
    args: ["--allow-file-access-from-files"],
  });
  try {
    const page = await browser.newPage();
    page.setDefaultTimeout(4500);
    const errors = [];
    page.on("pageerror", (e) => errors.push(e.message));
    page.on("console", (m) => {
      if (m.type() === "error") console.error(m.text().slice(0, 180));
    });
    await page.goto(
      pathToFileURL(path.resolve("build/fixture/index.html")) + "?demo",
    );
    const click = (name) =>
      page.getByRole("button", { name, exact: true }).first().click();
    await page.getByText("Morning edition").waitFor();
    for (const [width, height] of [
      [1440, 900],
      [1280, 720],
      [480, 760],
    ]) {
      await page.setViewportSize({ width, height });
      await page.screenshot({ path: "build/reader-" + width + ".png" });
      assert(
        await page.evaluate(
          () => document.documentElement.scrollWidth <= innerWidth,
        ),
      );
    }
    await page.setViewportSize({ width: 1280, height: 720 });
    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.locator(".brand").hover();
    assert.equal(
      await page
        .locator(".brand-orbit")
        .evaluate((el) => getComputedStyle(el).transform),
      "none",
    );
    await page.emulateMedia({ reducedMotion: "no-preference" });
    await click("Security");
    await page.getByText(/Hospitals move/).waitFor();
    await click("Today");
    await page.mouse.move(400, 450);
    await page.mouse.wheel(0, 450);
    await page.waitForFunction(() => window.scrollY > 0);
    const y = await page.evaluate(() => window.scrollY);
    await click("Read story");
    await page.getByRole("article").waitFor();
    await page.keyboard.press("Escape");
    assert.equal(
      await page.evaluate(() => document.activeElement.textContent.trim()),
      "Read story",
    );
    assert.equal(await page.evaluate(() => window.scrollY), y);
    await click("Read story");
    await page.getByText("Compare publisher excerpts").click();
    await page.getByText("The next vote is scheduled for June.").waitFor();
    await click("Save");
    await click("Useful");
    await click("Follow Economy");
    await click("Mark unread");
    await click("Report duplicate");
    await click("Toggle theme");
    await page.getByRole("article").waitFor();
    await page.keyboard.press("Escape");
    await page.reload();
    await click("Saved");
    await page.getByText(/Central bank holds/).click();
    await page.getByText("Undo report").waitFor();
    await page.getByText("✓ Useful").waitFor();
    await page.getByText("Unfollow Economy").waitFor();
    assert(await page.locator("html.dark").count());
    await page.waitForFunction(
      () => getComputedStyle(document.querySelector("article")).opacity === "1",
    );
    await page.screenshot({ path: "build/dark.png" });
    await page.keyboard.press("Control+k");
    await page.waitForFunction(
      () =>
        document.activeElement.getAttribute("aria-label") === "Search stories",
    );
    await page.keyboard.type("solar");
    await page.getByText(/Local hiring/).waitFor({ state: "hidden" });
    await page.getByText(/second life/).waitFor();
    await page.getByRole("combobox", { name: "Topic", exact: true }).click();
    await page.getByRole("option", { name: "AI", exact: true }).click();
    await page.getByText("No matching stories").waitFor();
    await click("Following");
    await page.getByText(/Central bank holds/).waitFor();
    await click("Archive");
    await page.getByLabel("Edition", { exact: true }).waitFor();
    await click("Source health");
    await page.getByText(/1 marked useful/).waitFor();
    assert.deepEqual(errors, []);
    console.log("Reader checks passed");
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
