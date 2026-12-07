const { chromium, request } = require('../relion-source/node_modules/playwright');

(async () => {
  const base = process.env.VITE_API_BASE_URL;
  if (!base) throw new Error('VITE_API_BASE_URL is required');

  const api = await request.newContext({ timeout: 30000 });
  const statusResponse = await api.get(`${base}/api/binance/status`);
  if (!statusResponse.ok()) throw new Error(`Status endpoint failed: HTTP ${statusResponse.status()} ${await statusResponse.text()}`);
  const status = await statusResponse.json();
  if (status.live_trading_enabled !== false || status.order_execution_enabled !== false) {
    throw new Error('Safety assertion failed: live trading/order execution must remain disabled');
  }

  const browser = await chromium.launch({ headless: true, args: ['--no-sandbox'] });
  try {
    const page = await browser.newPage();
    const pageErrors = [];
    page.on('pageerror', error => pageErrors.push(error.message));
    await page.goto('http://localhost:4173', { waitUntil: 'networkidle' });
    await page.getByRole('heading', { name: 'Binance AI Agent' }).waitFor();
    await page.getByText('Binance Spot Demo · analysis only').waitFor({ timeout: 20000 });
    await page.getByRole('button', { name: 'Analyse market' }).click();

    const analysisResponse = await page.waitForResponse(
      response => response.url().includes('/api/binance/analyse?symbol=BTCUSDT'),
      { timeout: 45000 }
    );
    if (!analysisResponse.ok()) {
      throw new Error(`Analysis endpoint failed: HTTP ${analysisResponse.status()} ${(await analysisResponse.text()).slice(0, 500)}`);
    }
    const result = await analysisResponse.json();
    if (!['BUY', 'SELL', 'HOLD'].includes(result?.combined?.signal)) {
      throw new Error('Analysis payload did not contain a valid BUY/SELL/HOLD signal');
    }
    await page.getByText(result.combined.signal, { exact: true }).first().waitFor();
    await page.getByText('No orders were placed.').waitFor();
    if (pageErrors.length) throw new Error(`Browser errors: ${pageErrors.join('; ')}`);
    process.stdout.write(JSON.stringify({
      result: 'PASS',
      status_endpoint: 'PASS',
      analysis_endpoint: 'PASS',
      browser_render: 'PASS',
      signal: result.combined.signal,
      symbol: result.symbol,
      live_trading_enabled: status.live_trading_enabled,
      order_execution_enabled: status.order_execution_enabled
    }, null, 2) + '\n');
  } finally {
    await browser.close();
    await api.dispose();
  }
})().catch(error => {
  console.error(error);
  process.exit(1);
});
