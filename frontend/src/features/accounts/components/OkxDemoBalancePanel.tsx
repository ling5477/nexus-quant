import {useQuery} from '@tanstack/react-query';
import {Alert, Button, Card, Space, Table, Tag, Typography} from 'antd';
import {useEffect, useRef, useState} from 'react';
import {useTranslation} from 'react-i18next';

import {formatApiError} from '@/api/errors';
import {accountQueryKeys} from '@/api/query-keys';
import {accountsApi} from '@/features/accounts/api/accounts';
import type {ExchangeAccountSummary, OkxDemoBalanceObservation} from '@/features/accounts/types/accounts';
import {useAuthStore} from '@/store/auth-store';
import type {AppApiError} from '@/types/api';
import {formatDateTimeMilliseconds} from '@/utils/formatters';

const snapshotLifetimeMs = 60_000;

function renderAmount(amount: string) {
    return <span style={{overflowWrap: 'anywhere', fontVariantNumeric: 'tabular-nums'}}>{amount}</span>;
}

export function OkxDemoBalancePanel({
    account, session, owner,
}: {
    account: ExchangeAccountSummary;
    session: string;
    owner: number;
}) {
    const {t} = useTranslation('pages');
    const accountId = account.exchangeAccountId;
    const credential = useQuery({
        queryKey: accountQueryKeys.demoBalanceCredential(session, owner, accountId),
        queryFn: ({signal}) => accountsApi.activeOkxCredential(accountId, signal),
        retry: false,
        gcTime: 0,
    });
    const active = credential.data;
    return (
        <Card size="small" title={t('pages:okxDemoBalance.title')} extra={<Tag color="blue">OKX Demo</Tag>}>
            <Space direction="vertical" style={{width: '100%'}}>
                <Typography.Text strong>{account.accountAlias}</Typography.Text>
                <Typography.Text type="secondary">{t('pages:okxDemoBalance.source')}</Typography.Text>
                {credential.isPending ? (
                    <Typography.Text type="secondary">{t('pages:okxDemoBalance.credentialLoading')}</Typography.Text>
                ) : credential.isError ? (
                    <Alert type="error" showIcon message={t('pages:okxDemoBalance.credentialUnavailable')}
                        description={formatApiError(credential.error as AppApiError)}
                        action={<Button size="small" onClick={() => void credential.refetch()}>{t('pages:okxDemoBalance.refresh')}</Button>} />
                ) : active?.isActive && active.credentialStatus === 'ACTIVE' &&
                    active.exchangeAccountId === accountId && active.credentialType === 'OKX_API_V5' ? (
                    <DemoBalanceRead key={JSON.stringify([active.credentialId, active.updatedAt])}
                        accountId={accountId} credentialId={active.credentialId} />
                ) : (
                    <Alert type="info" showIcon message={t('pages:okxDemoBalance.credentialUnavailable')} />
                )}
            </Space>
        </Card>
    );
}

function DemoBalanceRead({accountId, credentialId}: {accountId: number; credentialId: number}) {
    const {t} = useTranslation('pages');
    const offset = useAuthStore((state) => state.serverTimeOffsetMs);
    const pendingRequest = useRef<AbortController | null>(null);
    const [loading, setLoading] = useState(false);
    const [result, setResult] = useState<OkxDemoBalanceObservation | null>(null);
    const [error, setError] = useState<string | null>(null);
    const [expiredObservation, setExpiredObservation] = useState<string | null>(null);
    const observedAt = result?.observedAt;
    const expiresAt = observedAt ? Date.parse(observedAt) + snapshotLifetimeMs : NaN;
    const stale = Boolean(observedAt && (expiredObservation === observedAt || !(Date.now() + offset < expiresAt)));

    useEffect(() => () => pendingRequest.current?.abort(), []);
    useEffect(() => {
        if (!observedAt || !Number.isFinite(expiresAt)) return;
        const expiry = window.setTimeout(() => setExpiredObservation(observedAt),
            Math.max(0, expiresAt - Date.now() - offset));
        return () => window.clearTimeout(expiry);
    }, [observedAt, expiresAt, offset]);

    async function read() {
        if (pendingRequest.current) return;
        const request = new AbortController();
        pendingRequest.current = request;
        setLoading(true);
        setResult(null);
        setError(null);
        setExpiredObservation(null);
        try {
            const observation = await accountsApi.observeDemoBalances(accountId, credentialId, request.signal);
            if (!request.signal.aborted) setResult(observation);
        } catch (failure) {
            if (!request.signal.aborted) setError(formatApiError(failure as AppApiError));
        } finally {
            if (!request.signal.aborted) {
                pendingRequest.current = null;
                setLoading(false);
            }
        }
    }

    return (
        <Space direction="vertical" style={{width: '100%'}}>
            <Button onClick={() => void read()} loading={loading}>{t('pages:okxDemoBalance.refresh')}</Button>
            {loading && <Typography.Text role="status">{t('pages:okxDemoBalance.reading')}</Typography.Text>}
            {!loading && !result && !error && <Typography.Text type="secondary">{t('pages:okxDemoBalance.idle')}</Typography.Text>}
            {error && <Alert type="error" showIcon message={t('pages:okxDemoBalance.status.ERROR')} description={error} />}
            {result && result.status !== 'AVAILABLE' && (
                <Alert type={result.status === 'ERROR' ? 'error' : 'warning'} showIcon
                    message={t(`pages:okxDemoBalance.status.${result.status}`)}
                    description={result.reason ? t(`pages:okxDemoBalance.reason.${result.reason}`, {defaultValue: result.reason}) : undefined} />
            )}
            {result?.status === 'AVAILABLE' && result.observedAt && (
                <>
                    <Space wrap>
                        <Tag color={stale ? 'warning' : 'success'}>{t(stale ? 'pages:okxDemoBalance.status.STALE' : 'pages:okxDemoBalance.status.AVAILABLE')}</Tag>
                        <Typography.Text>{t('pages:okxDemoBalance.observedAt', {time: formatDateTimeMilliseconds(result.observedAt)})}</Typography.Text>
                    </Space>
                    <Table size="small" rowKey="currency" pagination={false} tableLayout="fixed" scroll={{x: 460}}
                        dataSource={result.balances}
                        columns={[
                            {title: t('pages:okxDemoBalance.currency'), dataIndex: 'currency', width: 60, render: renderAmount},
                            {title: t('pages:okxDemoBalance.total'), dataIndex: 'total', align: 'right', render: renderAmount},
                            {title: t('pages:okxDemoBalance.available'), dataIndex: 'available', align: 'right', render: renderAmount},
                            {title: t('pages:okxDemoBalance.frozen'), dataIndex: 'frozen', align: 'right', render: renderAmount},
                            {title: t('pages:okxDemoBalance.providerUpdatedAt'), dataIndex: 'providerUpdatedAt', width: 110,
                                render: formatDateTimeMilliseconds},
                        ]} />
                </>
            )}
        </Space>
    );
}
