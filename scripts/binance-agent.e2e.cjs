const { chromium, devices, request } = require('../relion-source/node_modules/playwright');
const assert = require('node:assert/strict');

const BASE = process.env.BINANCE_API_BASE_URL || process.env.VITE_API_BASE_URL;
const APP = 'http://localhost:4173';
const REQUIRED_FRAMES = ['5m', '15m', '1h'];

async function validateAnalysis(response) {
  assert.equal(response.status(), 200, `analysis HTTP ${response.status()}: ${(await response.text()).slice(0, 300)}`);
  const body = await response.json();
  assert.match(body.symbol, /^[A-Z0-9]{5,20}$/);
  assert.equal(body.exchange, 'Binance Spot public market data');
  assert.ok(body.analysed_at && !Number.isNaN(Date.parse(body.analysed_at)), 'analysis timestamp must be valid');
  assert.ok(['BUY', 'SELL', 'HOLD'].includes(body.combined?.signal), 'combined signal must be BUY/SELL/HOLD');
  assert.ok(typeof body.combined.reason === 'string' && body.combined.reason.length > 0, 'combined signal must explain itself');
  for (const frame of REQUIRED_FRAMES) {
    const data = body.timeframes?.[frame];
    assert.ok(data, `missing timeframe ${frame}`);
    assert.ok(['BUY', 'SELL', 'HOLD'].includes(data.signal), `${frame} signal invalid`);
    assert.ok(Number.isFinite(data.last_price) && data.last_price > 0, `${frame} price invalid`);
    assert.ok(Number.isFinite(data.indicators?.ema9), `${frame} EMA9 invalid`);
    assert.ok(Number.isFinite(data.indicators?.ema21), `${frame} EMA21 invalid`);
    assert.ok(Number.isFinite(data.indicators?.ema50), `${frame} EMA50 invalid`);
    assert.ok(Array.isArray(data.reasons), `${frame} reasons missing`);
  }
  assert.match(body.note, /analysis only/i);
  const decision = body.autonomous_decision;
  assert.ok(decision, 'adaptive autonomous decision is required');
  assert.ok(['BUY', 'SELL', 'HOLD'].includes(decision.action), 'decision action invalid');
  assert.ok(typeof decision.strategy === 'string' && decision.strategy.length > 0, 'strategy missing');
  assert.ok(Number.isFinite(decision.confidence) && decision.confidence >= 0 && decision.confidence <= 1, 'confidence out of range');
  assert.equal(decision.execution, 'disabled', 'decision engine must never execute orders');
  assert.equal(typeof decision.risk_vetoed, 'boolean');
  assert.ok(Array.isArray(decision.reasons));
  return body;
}

async function browserSmoke(browser, name, options = {}) {
  const context = await browser.newContext(options);
  const page = await context.newPage();
  const errors = [];
  const failedRequests = [];
  page.on('pageerror', e => errors.push(e.message));
  page.on('requestfailed', r => failedRequests.push(`${r.method()} ${r.url()} ${r.failure()?.errorText || ''}`));

  await page.goto(APP, { waitUntil: 'networkidle', timeout: 30000 });
  await page.getByRole('heading', { name: 'Trading Observer' }).waitFor();
  await page.getByText('Read-only · foreground monitor').waitFor({ timeout: 20000 });
  const symbol = page.getByRole('textbox', { name: 'Trading symbol' });
  const analyse = page.getByRole('button', { name: 'Analyse market' });
  assert.equal(await symbol.inputValue(), 'BTCUSDT');
  assert.equal(await analyse.isEnabled(), true);

  await symbol.fill('btcusdt');
  assert.equal(await symbol.inputValue(), 'BTCUSDT', 'symbol input should normalize to uppercase');
  await analyse.click();
  await page.getByText(/combined 5m \/ 15m \/ 1h signal/).waitFor({ timeout: 45000 });
  await page.getByText('Strategy engine').waitFor({ timeout: 10000 });
  await page.getByText('Risk controller active · execution disabled').waitFor();
  await page.getByText('No orders were placed.').waitFor();
  const visibleSignal = await page.locator('section p.text-3xl').textContent();
  assert.ok(['BUY', 'SELL', 'HOLD'].includes(visibleSignal?.trim()), 'UI must show a valid signal');
  assert.equal(await page.getByRole('alert').count(), 0, 'successful analysis must not show an alert');
  assert.deepEqual(errors, [], `${name}: browser runtime errors`);
  assert.deepEqual(failedRequests, [], `${name}: failed network requests`);

  await context.close();
  return { viewport: name, result: 'PASS', rendered_signal: visibleSignal.trim() };
}

(async () => {
  assert.ok(BASE, 'VITE_API_BASE_URL is required');
  const api = await request.newContext({ timeout: 30000, extraHTTPHeaders: { Origin: 'https://relion-relion-os.vercel.app' } });
  const checks = {};

  const statusResponse = await api.get(`${BASE}/api/binance/status`);
  assert.equal(statusResponse.status(), 200, `status HTTP ${statusResponse.status()}`);
  const status = await statusResponse.json();
  assert.equal(status.mode, 'read_only');
  assert.equal(status.status, 'analysis_only');
  assert.equal(status.live_trading_enabled, false, 'live trading must remain disabled');
  assert.equal(status.order_execution_enabled, false, 'order execution must remain disabled');
  assert.equal(status.withdrawals_enabled, false, 'withdrawals must remain disabled');
  assert.ok(Array.isArray(status.supported_intervals));
  checks.api_status = 'PASS';

  const cors = statusResponse.headers()['access-control-allow-origin'];
  assert.ok(cors === 'https://relion-relion-os.vercel.app' || cors === '*', `CORS did not allow local Playwright origin: ${cors}`);
  checks.cors = 'PASS';

  const analysisResponse = await api.get(`${BASE}/api/binance/analyse?symbol=BTCUSDT`);
  const analysis = await validateAnalysis(analysisResponse);
  checks.analysis_contract = 'PASS';

  const invalid = await api.get(`${BASE}/api/binance/analyse?symbol=%21%21%21`);
  assert.equal(invalid.status(), 400, 'invalid symbol must be rejected');
  checks.input_validation = 'PASS';

  const browser = await chromium.launch({ headless: true, args: ['--no-sandbox'] });
  try {
    checks.desktop = await browserSmoke(browser, 'desktop', { viewport: { width: 1365, height: 900 } });
    checks.mobile = await browserSmoke(browser, 'android-sized-mobile', {
      viewport: { width: 412, height: 915 },
      deviceScaleFactor: 2.625,
      isMobile: true,
      hasTouch: true
    });
  } finally {
    await browser.close();
    await api.dispose();
  }

  const report = {
    result: 'PASS',
    tested_at: new Date().toISOString(),
    symbol: analysis.symbol,
    combined_signal: analysis.combined.signal,
    safety: {
      live_trading_enabled: status.live_trading_enabled,
      order_execution_enabled: status.order_execution_enabled,
      withdrawals_enabled: status.withdrawals_enabled
    },
    checks
  };
  process.stdout.write(JSON.stringify(report, null, 2) + '\n');
})().catch(error => {
  console.error(error);
  process.exit(1);
});
