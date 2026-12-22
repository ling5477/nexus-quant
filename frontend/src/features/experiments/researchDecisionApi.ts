import {apiClient} from '@/api/client';

interface ValidationPair {
    btcValidationId: string | null;
    ethValidationId: string | null;
}

interface DecisionInputs {
    protocolJson: string;
    dataBindingJson: string;
    sma: ValidationPair;
    channel: ValidationPair;
}

export interface ResearchDecisionRecord {
    request: DecisionInputs;
    decisionSha256: string;
}

export interface DecisionWindow {
    step: number;
    fold: number;
    role: string;
    startUtc: string;
    endUtcExclusive: string;
    evaluationId: string;
    runId: string;
    netReturn: string;
    cashReturn: string;
    buyHoldReturn: string;
    excessBuyHold: string;
    maxDrawdown: string;
    fills: number;
}

export interface DecisionRule {
    identity: string;
    observed: string;
    threshold: string;
    operator: string;
    result: 'PASS' | 'FAIL' | 'MISSING';
    reason: string;
    evidenceRef: string;
}

interface DecisionMarket {
    symbol: string;
    datasetVersionId: string;
    validationId: string | null;
    windows: DecisionWindow[];
}

export interface DecisionStrategy {
    strategy: string;
    disposition: string;
    btc: DecisionMarket;
    eth: DecisionMarket;
    rules: DecisionRule[];
    concentration: string | null;
}

interface DecisionPreview {
    decisionSha256: string;
    decision: {
        strategies: DecisionStrategy[];
        selectedCandidate: {strategyVersionId: string; checksum: string} | null;
        qualifiedCandidateCount: number;
        disposition: string;
        ownerConfirmation: string;
        limitations: string[];
    };
}

export async function previewResearchDecision(record: ResearchDecisionRecord) {
    const response = await apiClient.post<DecisionPreview>('/research-decisions/preview', record.request);
    if (response.data.decisionSha256 !== record.decisionSha256) throw new Error('DECISION_IDENTITY_MISMATCH');
    return response.data;
}
