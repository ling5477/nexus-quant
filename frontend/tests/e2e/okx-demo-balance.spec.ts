import path from 'node:path';
import {expect, test, type Page} from 'playwright/test';

test.skip(process.env.NQ_E2E_OKX_DEMO_FIXTURE !== 'true', '需要隔离的 Spring / PostgreSQL / OKX HTTP 夹具');
test.describe.configure({timeout: 120_000});

const exactBalance = '123456789012345678.123456789012345678';
const refresh = '刷新 Demo 余额';
const primary = 'OKX-Demo-Primary';
const secondary = 'OKX-Demo-Secondary';

async function login(page: Page, username: string) {
    await page.goto('/login?redirect=%2Faccounts');
    await page.getByLabel('账号').fill(username);
    await page.getByLabel('密码').fill('test-password');
    await page.getByRole('button', {name: /登\s*录/}).click();
    await expect(page).toHaveURL(/\/accounts$/, {timeout: 15_000});
    await expect(page).toHaveTitle(/NexusQuant/);
    await acknowledgeDisclosures(page);
}

async function acknowledgeDisclosures(page: Page) {
    const disclosures = page.getByRole('dialog', {name: '使用声明'});
    await disclosures.getByRole('button', {name: '确认阅读'}).click();
    await expect(disclosures).toBeHidden();
}

async function openDetails(page: Page, alias: string) {
    await page.getByRole('row').filter({has: page.getByRole('cell', {name: alias, exact: true})})
        .getByRole('button', {name: '账户详情'}).click();
    await expect(page.getByRole('dialog', {name: '账户详情'})).toBeVisible();
}

async function closeDetails(page: Page) {
    const details = page.getByRole('dialog', {name: '账户详情'});
    await details.getByRole('button', {name: '关闭'}).click();
    await expect(details).toBeHidden();
}

test('登录后手动读取 Demo，保留金额精度并隔离过期、账户和登录状态', async ({page, context}) => {
    const reads: string[] = [];
    const pageErrors: string[] = [];
    page.on('pageerror', (error) => pageErrors.push(error.message));
    page.on('request', (request) => {
        if (new URL(request.url()).pathname.endsWith('/demo-balances')) reads.push(request.method());
    });
    await login(page, 'demo-balance-owner');

    await openDetails(page, 'OKX-Live-Excluded');
    await expect(page.getByText('OKX 模拟账户余额')).toHaveCount(0);
    await closeDetails(page);

    await openDetails(page, primary);
    await expect(page.getByText('点击刷新读取当前 Demo 余额。')).toBeVisible();
    expect(reads).toEqual([]);
    const result = page.waitForResponse((response) => response.url().endsWith('/demo-balances'));
    await page.getByRole('button', {name: refresh}).click();
    expect((await result).status()).toBe(200);
    await expect(page.getByRole('cell', {name: exactBalance, exact: true})).toBeVisible();
    await expect(page.getByRole('cell', {name: '0.0000', exact: true})).toBeVisible();
    await expect(page.getByText('已观察', {exact: true})).toBeVisible();
    await expect(page.getByText(/^观察时间 /)).toBeVisible();
    await expect(page.getByRole('columnheader', {name: '交易所更新时间'})).toBeVisible();
    await expect(page.locator('vite-error-overlay')).toHaveCount(0);
    await page.screenshot({path: path.join(process.env.NQ_E2E_OKX_DEMO_EVIDENCE!, 'chrome-available.png')});

    await expect(page.getByText('已过期', {exact: true})).toBeVisible({timeout: 67_000});
    expect(reads).toEqual(['GET']);

    await closeDetails(page);
    await openDetails(page, secondary);
    await expect(page.getByRole('button', {name: refresh})).toBeVisible();
    await expect(page.getByText(exactBalance, {exact: true})).toHaveCount(0);
    expect(reads).toEqual(['GET']);
    await page.getByRole('button', {name: refresh}).click();
    await expect(page.getByText('读取被拒绝')).toBeVisible();
    await expect(page.getByText('凭证必须通过只读权限验证。')).toBeVisible();
    await expect(page.getByText(exactBalance, {exact: true})).toHaveCount(0);

    await closeDetails(page);
    await openDetails(page, primary);
    await expect(page.getByText(exactBalance, {exact: true})).toHaveCount(0);
    await page.getByRole('button', {name: refresh}).click();
    await expect(page.getByRole('cell', {name: exactBalance, exact: true})).toBeVisible();
    const sessionTab = await context.newPage();
    await sessionTab.goto('/accounts');
    await acknowledgeDisclosures(sessionTab);
    await sessionTab.getByRole('button', {name: '退出登录'}).click();
    await expect(sessionTab).toHaveURL(/\/login/);
    await expect(page).toHaveURL(/\/login/);
    await expect(page.getByText(exactBalance, {exact: true})).toHaveCount(0);
    await sessionTab.close();
    expect(await page.evaluate(() => JSON.stringify(localStorage))).not.toContain(exactBalance);
    expect(await page.evaluate(() => JSON.stringify(sessionStorage))).not.toContain(exactBalance);
    await login(page, 'demo-balance-other');
    await expect(page.getByText(primary, {exact: true})).toHaveCount(0);
    await expect(page.getByText(exactBalance, {exact: true})).toHaveCount(0);
    expect(reads).toEqual(['GET', 'GET', 'GET']);
    expect(pageErrors).toEqual([]);
});
