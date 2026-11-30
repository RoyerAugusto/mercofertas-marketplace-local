const { chromium } = require('playwright');
const path = require('path');

(async () => {
  const output = path.resolve(__dirname, '..', 'evidencias');
  const browser = await chromium.launch({
    headless: true,
    executablePath: 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',
  });
  const page = await browser.newPage({ viewport: { width: 1440, height: 1000 }, deviceScaleFactor: 1 });
  await page.goto('http://127.0.0.1:8000/', { waitUntil: 'networkidle' });
  await page.screenshot({ path: path.join(output, '01_inicio.png'), fullPage: true });

  await page.goto('http://127.0.0.1:8000/marketplace-react/', { waitUntil: 'networkidle' });
  await page.locator('#marketplace-react input[type="search"]').fill('tomate');
  await page.waitForTimeout(600);
  await page.screenshot({ path: path.join(output, '02_react_ajax.png'), fullPage: true });

  await page.goto('http://127.0.0.1:8000/login/?modo=comprador', { waitUntil: 'networkidle' });
  const usuarioVisible = page.locator('input[name="username"]:visible');
  await usuarioVisible.fill('comprador_demo');
  await page.locator('input[name="password"]:visible').fill('DemoMercado2026');
  await usuarioVisible.locator('xpath=ancestor::form').locator('button[type="submit"]').click();
  await page.waitForLoadState('networkidle');
  await page.goto('http://127.0.0.1:8000/marketplace-react/', { waitUntil: 'networkidle' });
  await page.locator('.react-card button', { hasText: 'Agregar' }).first().click();
  await page.waitForTimeout(400);
  await page.goto('http://127.0.0.1:8000/carrito/', { waitUntil: 'networkidle' });
  await page.screenshot({ path: path.join(output, '03_carrito.png'), fullPage: true });

  await page.goto('http://127.0.0.1:8000/pasarela-pago/', { waitUntil: 'networkidle' });
  await page.screenshot({ path: path.join(output, '04_pago_demo.png'), fullPage: true });

  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto('http://127.0.0.1:8000/marketplace-react/', { waitUntil: 'networkidle' });
  await page.screenshot({ path: path.join(output, '05_responsive_movil.png'), fullPage: true });
  await browser.close();
})();
