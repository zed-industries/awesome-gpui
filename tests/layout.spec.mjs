import { test, expect } from "@playwright/test";

test.beforeEach(async ({ page }) => {
  // Exercise the actual catalog without downloading hundreds of remote images.
  await page.route("https://**", route => route.request().resourceType() === "image"
    ? route.fulfill({ contentType: "image/svg+xml", body: '<svg xmlns="http://www.w3.org/2000/svg" width="160" height="100"/>' })
    : route.abort());
  await page.goto("./");
  await expect(page.locator(".card").first()).toBeVisible();
  await page.evaluate(() => document.fonts.ready);
});

async function activate(target, mobile) {
  if (mobile) await target.tap();
  else await target.click();
}

// Compare the controls that stay on screen, not the changing set of results.
async function layout(page) {
  return page.evaluate(() => {
    const boxes = {};
    for (const selector of ["header", ".search", ".contribute", "#categories button", "#filters",
      "#tag-toggle", ".archive-filter", "#clear", "#status", ".choice", "#results"]) {
      document.querySelectorAll(selector).forEach((element, i) => {
        const target = selector === "#results" ? document.querySelector("#empty:not([hidden])") ?? element : element;
        const { x, y, width, height } = target.getBoundingClientRect();
        if (width) boxes[`${selector}:${i}`] = [x, y, width, selector === "#results" ? 0 : height];
      });
    }
    return boxes;
  });
}

function checkSpacing(container) {
  // Base UI inserts off-screen focus guards next to open triggers.
  const boxes = [...container.children]
    .filter(child => child.offsetWidth && getComputedStyle(child).position !== "fixed")
    .map(child => child.getBoundingClientRect());
  return boxes.every((a, i) => a.left >= 0 && a.right <= innerWidth &&
    boxes.slice(i + 1).every(b => a.right <= b.left || b.right <= a.left ||
      a.bottom <= b.top || b.bottom <= a.top));
}

// Scroll positions are rounded to device pixels, even for fractional row heights.
function fitsList(option) {
  const row = option.getBoundingClientRect();
  const box = option.parentElement.getBoundingClientRect();
  return row.top >= Math.max(0, box.top) - 1 && row.bottom <= Math.min(innerHeight, box.bottom) + 1 &&
    row.left >= Math.max(0, box.left) - 1 && row.right <= Math.min(innerWidth, box.right) + 1;
}

test("filters and search leave the surrounding controls in place", async ({ page, isMobile }) => {
  const baseline = await layout(page);
  async function stable() {
    const current = await layout(page);
    for (const [name, rect] of Object.entries(current)) {
      baseline[name] ??= rect;
      expect(rect, name).toEqual(baseline[name]);
    }
    for (const selector of ["header", "#categories", "#filters"]) {
      expect(await page.locator(selector).evaluate(checkSpacing), selector).toBe(true);
    }
  }
  const press = async selector => {
    await activate(page.locator(selector), isMobile);
    await stable();
  };
  await press("#archived");
  for (const category of await page.locator("#categories button").all()) {
    await activate(category, isMobile);
    await stable();
  }
  await press("#categories button:nth-child(2)");
  await press("#clear");
  await page.keyboard.press("/");
  await expect(page.locator("#q")).toBeFocused();
  await page.fill("#q", "no-such-catalog-project-12345");
  await expect(page.locator("#empty")).toBeVisible();
  await stable();
  // In landscape the empty-state action is below the fold. Return to the
  // original scroll position before comparing the header against the baseline.
  await activate(page.locator("#empty button"), isMobile);
  await page.evaluate(() => scrollTo(0, 0));
  await stable();
  await press("#tag-toggle");
  const input = page.locator(".menu input");
  await expect(input).toBeVisible();
  const position = await input.boundingBox();
  const longestTag = await page.getByRole("option").evaluateAll(items =>
    items.slice(1).map(item => item.firstChild.textContent.trim()).sort((a, b) => b.length - a.length)[0]);
  await input.fill("no-such-tag");
  await expect(page.getByText("No matching tags.")).toBeVisible();
  expect(await input.boundingBox()).toEqual(position);
  await input.fill(longestTag);
  await press('.menu [role="option"]');
  await press("#clear");
  await press(".choice");
  for (const option of await page.getByRole("option").all()) {
    expect(await option.evaluate(fitsList)).toBe(true);
    const box = await option.boundingBox();
    await option.hover();
    expect(await option.boundingBox()).toEqual(box);
  }
  await activate(page.getByRole("option", { name: "Name" }), isMobile);
  await expect(page).toHaveURL(/sort=az/);
  await stable();
  await activate(page.locator("button.tag").first(), isMobile);
  await expect(page).toHaveURL(/tag=/);
  await activate(page.locator("#clear"), isMobile);
  await page.evaluate(() => scrollTo(0, 1200));
  const toolbar = page.locator("#filters");
  const pinned = await toolbar.boundingBox();
  await activate(page.locator("#archived"), isMobile);
  expect(await toolbar.boundingBox()).toEqual(pinned);
});

test("menu highlights stay inside the list from first to last", async ({ page, isMobile }) => {
  await activate(page.locator("#tag-toggle"), isMobile);
  const list = page.getByRole("listbox");
  await expect(list).toBeVisible();
  // Touch opening doesn't automatically summon the on-screen keyboard.
  if (isMobile) await page.locator(".menu input").tap();
  await expect(page.locator(".menu input")).toBeFocused();
  const options = list.getByRole("option");
  const count = await options.count();
  expect(count).toBeGreaterThan(1);
  for (let i = 0; i < count; i++) {
    if (i || !await list.locator("[data-highlighted]").count()) await page.keyboard.press("ArrowDown");
    const active = list.locator("[data-highlighted]");
    await expect(active).toHaveText(await options.nth(i).textContent());
    await expect.poll(() => active.evaluate(fitsList)).toBe(true);
  }
  for (const option of await options.all()) {
    await option.scrollIntoViewIfNeeded();
    const box = await option.boundingBox();
    await option.hover();
    expect(await option.boundingBox()).toEqual(box);
  }
  await page.keyboard.press("Escape");
  await expect(list).toBeHidden();
});

test("search hides and restores the same gallery cards and images", async ({ page }) => {
  const image = page.locator(".card .screenshot").first();
  const original = await image.elementHandle();
  await page.fill("#q", "no-such-catalog-project-12345");
  await expect(page.locator("#empty")).toBeVisible();
  await expect(page.locator(".card:visible")).toHaveCount(0);
  expect(await original.evaluate(node => node.isConnected)).toBe(true);
  await page.fill("#q", "");
  await expect(image).toBeVisible();
  expect(await image.evaluate((node, previous) => node === previous, original)).toBe(true);
});

test("shared filters survive a Pages reload", async ({ page }) => {
  await page.goto("./?category=&archived=1&sort=az&q=gpui");
  await expect(page.locator("#q")).toHaveValue("gpui");
  await expect(page.locator("#archived")).toBeChecked();
  await expect(page.locator("#categories button").first()).toHaveAttribute("aria-pressed", "true");
  await expect(page.locator(".choice")).toHaveAccessibleName("Sort: Name");
  const names = await page.locator(".card:visible h2").allTextContents();
  expect(names.length).toBeGreaterThan(1);
  expect(names).toEqual([...names].sort(new Intl.Collator("en", { numeric: true, sensitivity: "base" }).compare));
  await page.reload();
  await expect(page.locator(".card:visible h2")).toHaveText(names);
});

test("hover, press, and focus do not move targets or clip details", async ({ page, isMobile }) => {
  // Exercise external links without leaving the local catalog.
  await page.evaluate(() => document.addEventListener("click", event => {
    if (event.target.closest("a")) event.preventDefault();
  }));
  async function check(target, press = true) {
    // Center distant links before measuring. Locator.hover() can scroll WebKit
    // again, which changes viewport coordinates even when the layout is stable.
    await target.evaluate(element => element.scrollIntoView({ block: "center", inline: "nearest" }));
    await expect(target).toBeInViewport();
    const before = await target.boundingBox();
    await page.mouse.move(before.x + before.width / 2, before.y + before.height / 2);
    await expect.poll(() => target.evaluate(element => element.matches(":hover"))).toBe(true);
    expect(await target.boundingBox()).toEqual(before);
    if (await target.evaluate(e => e.matches("a"))) {
      await activate(target, isMobile);
      expect(await target.boundingBox()).toEqual(before);
      return;
    }
    if (!press) return;
    await page.mouse.down();
    expect(await target.boundingBox()).toEqual(before);
    await page.mouse.move(1, 1);
    await page.mouse.up();
  }
  for (const selector of [".contribute", "header p a", "#categories button", "#tag-toggle",
    ".archive-filter", ".choice", ".card:first-child :is(.media, h2 a, .project-link, button.tag)"]) {
    for (const target of await page.locator(selector).all()) await check(target);
  }
  for (const icon of [".github", ".website", ".gitlab", ".tangled"]) {
    const links = page.locator(`.card .project-link:has(${icon})`);
    if (await links.count()) await check(links.first());
  }
  const trigger = page.locator(".card:has(.website):has(.github) .media").first();
  await activate(trigger, isMobile);
  const dialog = page.locator("#preview");
  await expect(dialog).toBeVisible();
  const details = dialog.locator(".details");
  expect(await details.evaluate(checkSpacing)).toBe(true);
  for (const target of await dialog.locator("button, a").all()) await check(target, false);
  await activate(dialog.getByLabel("Close preview"), isMobile);
  await expect(dialog).toBeHidden();
  await activate(trigger, isMobile);
  await page.keyboard.press("Escape");
  await expect(dialog).toBeHidden();
  await activate(trigger, isMobile);
  if (isMobile) await page.touchscreen.tap(2, 2);
  else await page.mouse.click(2, 2);
  await expect(dialog).toBeHidden();
});
