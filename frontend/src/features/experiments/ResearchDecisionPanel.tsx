import {useMutation} from '@tanstack/react-query';
import {Alert, Card, Col, Collapse, Descriptions, Row, Space, Table, Tag, Typography} from 'antd';
import {useTranslation} from 'react-i18next';
import {Link} from 'react-router-dom';
import {useAuthStore} from '@/store/auth-store';
import {previewResearchDecision, type DecisionRule, type DecisionWindow, type ResearchDecisionRecord} from './researchDecisionApi';

// 评审件可包含两标的的完整尝试记录；服务端仍只接收其中的有界身份请求。
const MAX_FILE_BYTES = 1024 * 1024;

export function ResearchDecisionPanel() {
    const {t} = useTranslation('pages');
    const owner = useAuthStore(state => state.currentUser?.userId);
    const preview = useMutation({
        mutationFn: async ({file, userId}: {file: File; userId: number | undefined}) => {
            if (file.size > MAX_FILE_BYTES) throw new Error('RESEARCH_DECISION_FILE_LIMIT');
            const record = JSON.parse(await file.text()) as Partial<ResearchDecisionRecord>;
            if (!record.request || !/^[a-f0-9]{64}$/.test(record.decisionSha256 ?? '')) throw new Error('RESEARCH_DECISION_FILE_INVALID');
            const response = await previewResearchDecision(record as ResearchDecisionRecord);
            return {response, userId};
        },
    });
    const result = preview.data?.userId === owner ? preview.data?.response : undefined;
    const windowColumns = [
        {title: t('researchDecision.window'), dataIndex: 'fold', render: (_: number, row: DecisionWindow) =>
            <Space direction="vertical" size={0}><strong>{row.fold} · {row.role}</strong>
                <span>{row.startUtc} → {row.endUtcExclusive}</span></Space>},
        {title: t('researchDecision.netReturn'), dataIndex: 'netReturn'},
        {title: 'Cash', dataIndex: 'cashReturn'},
        {title: 'Buy & Hold', dataIndex: 'buyHoldReturn'},
        {title: t('researchDecision.excess'), dataIndex: 'excessBuyHold'},
        {title: t('researchDecision.drawdown'), dataIndex: 'maxDrawdown'},
        {title: t('researchDecision.fills'), dataIndex: 'fills'},
        {title: t('researchDecision.evaluation'), dataIndex: 'evaluationId', render: (id: string) =>
            <Link to={'/evaluations?evaluationId=' + encodeURIComponent(id)}>{id}</Link>},
    ];
    const ruleColumns = [
        {title: t('researchDecision.rule'), dataIndex: 'identity'},
        {title: t('researchDecision.comparison'), dataIndex: 'observed', render: (_: string, row: DecisionRule) =>
            <>{row.observed} {row.operator} {row.threshold}</>},
        {title: t('researchDecision.result'), dataIndex: 'result', render: (status: DecisionRule['result']) =>
            <Tag color={status === 'PASS' ? 'success' : 'warning'}>{status}</Tag>},
        {title: t('researchDecision.reason'), dataIndex: 'reason'},
        {title: t('researchDecision.evidence'), dataIndex: 'evidenceRef'},
    ];
    return <Card title={t('researchDecision.title')} loading={preview.isPending}>
        <Space direction="vertical" size="middle" style={{width: '100%'}}>
            <div>
                <label htmlFor="research-decision-file">{t('researchDecision.record')}</label>
                <div><input id="research-decision-file" type="file" accept="application/json,.json" onChange={event => {
                    const file = event.target.files?.[0];
                    if (file) preview.mutate({file, userId: owner});
                    event.currentTarget.value = '';
                }}/></div>
            </div>
            {preview.isError && <Alert type="error" showIcon message={t('researchDecision.unverified')}/>}
            {result && <>
                <Alert type="info" showIcon message={t('researchDecision.verified')}
                    description={<Typography.Text copyable style={{overflowWrap: 'anywhere'}}>{result.decisionSha256}</Typography.Text>}/>
                <Descriptions column={1} size="small" items={[
                    {key: 'decision', label: t('researchDecision.result'), children: result.decision.disposition},
                    {key: 'candidate', label: t('researchDecision.candidate'), children:
                        result.decision.selectedCandidate
                            ? <Typography.Text copyable>{result.decision.selectedCandidate.strategyVersionId}</Typography.Text>
                            : t('researchDecision.none')},
                    {key: 'owner', label: t('researchDecision.owner'), children: result.decision.ownerConfirmation},
                ]}/>
                <Row gutter={[12, 12]}>{result.decision.strategies.map(strategy =>
                    <Col xs={24} md={12} key={strategy.strategy}>
                        <Card size="small" title={strategy.strategy}>
                            <Tag color={strategy.disposition === 'ACCEPTED_FOR_SIM' ? 'success' : 'warning'}>{strategy.disposition}</Tag>
                            <div>{t('researchDecision.concentration')}: {strategy.concentration ?? '—'}</div>
                            <div>{t('researchDecision.failedRules')}: {strategy.rules.filter(rule => rule.result !== 'PASS').length}</div>
                        </Card>
                    </Col>)}</Row>
                <Collapse items={result.decision.strategies.flatMap(strategy => [strategy.btc, strategy.eth].map(market => ({
                    key: strategy.strategy + market.symbol,
                    label: strategy.strategy + ' · ' + market.symbol,
                    children: <Space direction="vertical" style={{width: '100%'}}>
                        <Typography.Text copyable style={{overflowWrap: 'anywhere'}}>{market.datasetVersionId}</Typography.Text>
                        <Table<DecisionWindow> columns={windowColumns} dataSource={market.windows} rowKey="evaluationId"
                            pagination={false} size="small" scroll={{x: 900}}/>
                    </Space>,
                })).concat([{
                    key: strategy.strategy + '-rules',
                    label: strategy.strategy + ' · ' + t('researchDecision.rule'),
                    children: <Table<DecisionRule> columns={ruleColumns} dataSource={strategy.rules}
                        rowKey={row => row.identity + row.evidenceRef} size="small" pagination={{pageSize: 15}} scroll={{x: 850}}/>,
                }]))}/>
                <Alert type="warning" showIcon message={t('researchDecision.limits')}
                    description={t('researchDecision.limitDetail')}/>
            </>}
        </Space>
    </Card>;
}
