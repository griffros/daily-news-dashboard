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
    await click("Read story");
    await click("Save");
    await click("Follow Economy");
    await click("Mark unread");
    await click("Report duplicate");
    await click("Toggle theme");
    await page.keyboard.press("Escape");
    await page.reload();
    await click("Saved");
    await page.getByText(/Central bank holds/).click();
    await page.getByText("Undo report").waitFor();
    await page.getByText("Unfollow Economy").waitFor();
    assert(await page.locator("html.dark").count());
    await page.screenshot({ path: "build/dark.png" });
    await page.keyboard.press("Control+k");
    await page.keyboard.type("solar");
    await page.getByText(/second life/).waitFor();
    await page.getByLabel("Topic", { exact: true }).selectOption("AI");
    await page.getByText("No matching stories").waitFor();
    await click("Following");
    await page.getByText(/Central bank holds/).waitFor();
    await click("Archive");
    await page.getByLabel("Edition", { exact: true }).waitFor();
    assert.deepEqual(errors, []);
    console.log("Reader checks passed");
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
