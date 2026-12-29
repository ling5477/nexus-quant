package com.guidinglight.nexusquant.app.research;

import static com.guidinglight.nexusquant.app.research.ResearchDecisionPolicy.evidenceRule;
import static com.guidinglight.nexusquant.app.research.ResearchDecisionPolicy.number;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ObjectNode;
import com.guidinglight.nexusquant.app.marketdata.ResearchPublicRules;
import com.guidinglight.nexusquant.common.tenant.TenantContext;
import com.guidinglight.nexusquant.common.tenant.TenantKind;
import com.guidinglight.nexusquant.marketdata.domain.port.ResearchDatasetVersionPort;
import java.math.BigDecimal;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.time.Instant;
import java.time.temporal.ChronoUnit;
import java.util.ArrayList;
import java.util.HexFormat;
import java.util.List;
import java.util.TreeMap;
import java.util.UUID;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Isolation;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;

@Service
public class ResearchDecisionService {
    private static final String EXPOSURE = "SOURCE_EXPERIMENT_ALREADY_EVALUATED_FULL_DATASET_NOT_PRISTINE";
    private final StrategyExperimentService experiments;
    private final ExperimentValidationService validations;
    private final SelectedStrategyVersionService versions;
    private final ResearchDatasetVersionPort datasets;
    private final JdbcTemplate jdbc;
    private final ObjectMapper mapper;
    private final String protocolHash;
    private final String bindingHash;
    private final ResearchDecisionPolicy policy = new ResearchDecisionPolicy();

    public ResearchDecisionService(StrategyExperimentService experiments, ExperimentValidationService validations,
            SelectedStrategyVersionService versions, ResearchDatasetVersionPort datasets, JdbcTemplate jdbc,
            ObjectMapper mapper, @Value("${nq.research-decision.protocol-sha256:}") String protocolHash,
            @Value("${nq.research-decision.data-binding-sha256:}") String bindingHash) {
        this.experiments = experiments;
        this.validations = validations;
        this.versions = versions;
        this.datasets = datasets;
        this.jdbc = jdbc;
        this.mapper = mapper;
        this.protocolHash = protocolHash;
        this.bindingHash = bindingHash;
    }

    public record Inputs(String protocolJson, String dataBindingJson, Pair sma, Pair channel) {}
    public record Pair(UUID btcValidationId, UUID ethValidationId) {}
    public record Preview(String decisionSha256, JsonNode decision) {}

    @Transactional(readOnly = true, isolation = Isolation.REPEATABLE_READ, timeout = 30)
    public Preview preview(Inputs input) {
        var actor = TenantContext.requireCurrent();
        if (actor.kind() != TenantKind.LOCAL) throw new ResponseStatusException(HttpStatus.NOT_FOUND);
        if (!protocolHash.matches("[a-f0-9]{64}") || !bindingHash.matches("[a-f0-9]{64}"))
            throw new ResponseStatusException(HttpStatus.CONFLICT, "RESEARCH_CONTRACT_NOT_CONFIGURED");
        if (input == null || !protocolHash.equals(hash(input.protocolJson())) || !bindingHash.equals(hash(input.dataBindingJson())))
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "RESEARCH_CONTRACT_DIGEST_MISMATCH");

        JsonNode protocol = json(input.protocolJson());
        JsonNode binding = json(input.dataBindingJson());
        if (!"nq-research-protocol.v1".equals(protocol.path("schema").asText())
                || !"nq-v107-research-data-binding.v1".equals(binding.path("format").asText())
                || !protocolHash.equals(binding.path("protocolSha256").asText()))
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "RESEARCH_CONTRACT_SCHEMA_MISMATCH");
        JsonNode owner = binding.path("owner");
        if (owner.path("userId").asLong(-1) != actor.userId()
                || !owner.path("tenantId").asText().equals(actor.tenantId().toString()))
            throw new ResponseStatusException(HttpStatus.NOT_FOUND);

        var sma = decide(ResearchDecisionPolicy.SMA, input.sma(), protocol, binding, actor.userId());
        var channel = decide(ResearchDecisionPolicy.CHANNEL, input.channel(), protocol, binding, actor.userId());
        List<ResearchDecisionPolicy.Decision> results = List.of(sma, channel);
        var selected = policy.choose(results);
        ObjectNode decision = mapper.createObjectNode();
        decision.put("schema", "historical-research-decision.v1");
        decision.put("protocolSha256", protocolHash);
        decision.put("dataBindingSha256", bindingHash);
        decision.put("ownerUserId", actor.userId());
        decision.put("tenantId", actor.tenantId().toString());
        decision.set("strategies", mapper.valueToTree(results));
        decision.set("selectedCandidate", mapper.valueToTree(selected));
        decision.put("qualifiedCandidateCount", results.stream().filter(d ->
                d.disposition() == ResearchDecisionPolicy.Disposition.ACCEPTED_FOR_SIM).count());
        decision.put("disposition", selected == null ? "NO_QUALIFIED_CANDIDATE" : "PENDING_OWNER_CONFIRMATION");
        decision.put("ownerConfirmation", selected == null ? "NOT_APPLICABLE" : "PENDING");
        decision.set("limitations", mapper.valueToTree(List.of(EXPOSURE, "BTC_OOS_EVALUATES_FOLD_SELECTION",
                "ETH_IS_CROSS_SYMBOL_CONFIRMATION", "HOLDOUT_INFORMS_FINAL_TIE_BREAK",
                "RESEARCH_DECISION_CONFERS_NO_TRADING_AUTHORITY")));
        return new Preview(hash(decision.toString()), decision);
    }

    private ResearchDecisionPolicy.Decision decide(String strategy, Pair pair, JsonNode protocol, JsonNode binding, long owner) {
        JsonNode scope = protocol.path("historicalData");
        var btc = market(strategy, scope.path("primary").asText(), pair == null ? null : pair.btcValidationId(),
                protocol, binding, owner, true, null);
        var eth = market(strategy, scope.path("confirmation").asText(), pair == null ? null : pair.ethValidationId(),
                protocol, binding, owner, false, btc.candidate());
        return policy.evaluate(strategy, protocol.path("decisionContract"), btc, eth);
    }

    private ResearchDecisionPolicy.Market market(String strategy, String symbol, UUID validationId,
            JsonNode protocol, JsonNode binding, long owner, boolean primary, ResearchDecisionPolicy.Candidate frozenCandidate) {
        JsonNode approved = binding.path("data").path(symbol);
        String datasetId = approved.path("datasetId").asText();
        String versionId = approved.path("dataset").path("datasetVersionId").asText();
        List<ResearchDecisionPolicy.Rule> evidence = new ArrayList<>();
        List<ResearchDecisionPolicy.Window> windows = new ArrayList<>();
        List<JsonNode> rankings = new ArrayList<>();
        List<ResearchDecisionPolicy.Attempt> attempts = new ArrayList<>();
        if (validationId == null) {
            evidence.add(evidenceRule(symbol + "_VALIDATION_PRESENT", false, datasetId));
            return new ResearchDecisionPolicy.Market(symbol, datasetId, versionId, null, null, null,
                    windows, evidence, rankings, mapper.createObjectNode(), List.of(), attempts, EXPOSURE);
        }
        var validation = validations.get(validationId, owner);
        var source = experiments.get(validation.sourceExperimentId(), owner);
        JsonNode frozen = source.frozenInput();
        JsonNode dataset = frozen.path("datasetSnapshot");
        JsonNode execution = frozen.path("executionSpec");
        String ref = validationId.toString();
        boolean versionBound = datasetId.equals(dataset.path("datasetId").asText())
                && approved.path("dataset").equals(dataset.path("frozenInput"))
                && datasets.find(UUID.fromString(datasetId)).filter(approved.path("dataset")::equals).isPresent();
        evidence.add(evidenceRule(symbol + "_DATASET_IDENTITY", versionBound && symbol.equals(dataset.path("symbol").asText()), ref));
        List<StrategyExperimentService.Trial> latest = latest(source);
        evidence.add(evidenceRule(symbol + "_SOURCE_EXPERIMENT_IDENTITY",
                "SUCCEEDED".equals(source.status()) && "SUCCEEDED".equals(validation.status())
                        && !source.cancelRequested() && !frozen.has("validationId") && strategy.equals(source.strategyType())
                        && strategy.equals(frozen.path("sourceSnapshot").path("executable").asText())
                        && latest.stream().allMatch(t -> t.comparable() && "SUCCEEDED".equals(t.status())
                                && "SUCCEEDED".equals(t.runStatus()) && "SUCCEEDED".equals(t.evaluationStatus()))
                        && expectedCandidates(latest, strategy, primary, frozenCandidate, protocol), ref));
        JsonNode contractScope = protocol.path("historicalData");
        JsonNode economics = protocol.path("economics");
        evidence.add(evidenceRule(symbol + "_CAPITAL_COST_RULE_AND_PERIOD", period(frozen, contractScope)
                && equalNumber(frozen.path("initialCapital"), economics.path("capital"))
                && matchesEconomics(execution, dataset, approved, economics, strategy), ref));
        JsonNode wf = validation.frozenPolicy();
        boolean wfValid = wf.path("version").asText().equals(protocol.path("walkForward").path("policy").asText())
                && "FLAT".equals(wf.path("initialPosition").asText())
                && wf.path("executionTiming").asText().equals(economics.path("execution").asText())
                && wf.path("datasetSha256").asText().equals(approved.path("dataset").path("sha256").asText())
                && EXPOSURE.equals(wf.path("holdoutExposure").asText())
                && wf.path("barCount").asInt() == contractScope.path("expectedBarsPerSymbol").asInt()
                && validation.steps().size() == 16 && policyCandidates(wf, latest);
        evidence.add(evidenceRule(symbol + "_VALIDATION_POLICY", wfValid, ref));
        boolean revealed = !validation.holdoutViews().isEmpty();
        evidence.add(evidenceRule(symbol + "_HOLDOUT_AND_EXPOSURE", revealed
                && EXPOSURE.equals(binding.path("futureHoldoutLimitation").asText())
                && binding.path("historicalExposure").isArray() && !binding.path("historicalExposure").isEmpty(), ref));

        source.trials().forEach(t -> attempts.add(new ResearchDecisionPolicy.Attempt(source.experimentId(), t.trialId(),
                t.attemptId(), t.attempt(), t.backtestRunId(), t.evaluationId(), t.strategyVersionId(), t.status(), t.failureReason())));
        var anchors = anchors(validationId, owner);
        anchors.stream().filter(a -> a.step() < 13 || revealed).forEach(a -> attempts.add(a.attempt()));
        if (wfValid) {
            for (var step : validation.steps()) {
                if (step.number() >= 13 && !revealed) continue;
                var expected = WalkForwardPolicy.window(step.number(), wf.path("barCount").asInt());
                var results = validation.results().stream().filter(r -> r.step() == step.number()).toList();
                var current = currentAnchors(anchors, step.number());
                boolean window = verifyStep(step, expected, wf, protocol);
                JsonNode expectedSpec = WalkForwardPolicy.execution(execution, expected, mapper);
                var verified = current.stream().map(a -> verifiedResult(a, results, expectedSpec, source, latest, step))
                        .filter(java.util.Objects::nonNull).toList();
                if (step.number() % 4 == 0) {
                    boolean rank = window && verified.size() == latest.size() && verifiesRanking(step, verified, latest);
                    evidence.add(evidenceRule(symbol + "_TRAINING_RANK_" + step.fold(), rank, ref));
                    if (rank) rankings.add(step.selection());
                } else {
                    var selected = validation.steps().get((step.number() / 4) * 4);
                    boolean correct = window && verified.size() == 1 && selected.selection() != null
                            && verified.getFirst().strategyVersionId().equals(selected.selection().path("selected").path("versionId").asText());
                    var actual = correct ? decisionWindow(validation, step, verified.getFirst(), economics, expectedSpec, windows) : null;
                    evidence.add(evidenceRule(symbol + "_WINDOW_" + step.number(), actual != null,
                            correct ? verified.getFirst().backtestRunId() : ref));
                    if (actual != null) windows.add(actual);
                }
            }
        }
        ResearchDecisionPolicy.Candidate candidate = candidate(validation, strategy, owner, rankings);
        evidence.add(evidenceRule(symbol + "_FINAL_VERSION_IDENTITY", candidate != null, ref));
        return new ResearchDecisionPolicy.Market(symbol, datasetId, versionId, validation.sourceExperimentId(),
                validationId, candidate, windows, evidence, rankings, validation.parameterStability(),
                validation.holdoutViews(), attempts, wf.path("holdoutExposure").asText());
    }

    private boolean expectedCandidates(List<StrategyExperimentService.Trial> actual, String strategy, boolean primary,
            ResearchDecisionPolicy.Candidate frozenCandidate, JsonNode protocol) {
        if (!primary) return actual.size() == 1 && frozenCandidate != null && actual.getFirst().ordinal() == 1
                && actual.getFirst().parameters().equals(frozenCandidate.parameters());
        for (JsonNode group : protocol.path("btcCandidates")) {
            if (!strategy.equals(group.path("executable").asText())) continue;
            JsonNode expected = group.path("candidates");
            if (expected.size() != actual.size()) return false;
            for (int i = 0; i < actual.size(); i++) {
                ObjectNode parameters = expected.get(i).deepCopy();
                int ordinal = parameters.remove("ordinal").asInt();
                if (actual.get(i).ordinal() != ordinal || !actual.get(i).parameters().equals(parameters)) return false;
            }
            return true;
        }
        return false;
    }

    static boolean matchesEconomics(JsonNode execution, JsonNode dataset, JsonNode approved, JsonNode economics, String strategy) {
        JsonNode rule = approved.path("rule").path("rule");
        JsonNode template = approved.path("preparationTemplates").path(
                ResearchDecisionPolicy.SMA.equals(strategy) ? 0 : 1).path("executionSpec");
        boolean comparable = equalNumber(execution.path("feeRate"), economics.path("feeRate"))
                && equalNumber(execution.path("slippageBps"), economics.path("slippageBps"))
                && equalNumber(execution.path("priceTick"), rule.path("tickSize"))
                && equalNumber(execution.path("quantityStep"), rule.path("lotSize"))
                && equalNumber(execution.path("minimumQuantity"), rule.path("minimumSize"))
                && equalNumber(execution.path("minimumNotional"), template.path("minimumNotional"))
                && "EXPERIMENT_ASSUMPTION".equals(execution.path("minimumNotionalSource").asText())
                && !execution.has("feeSource") && !execution.has("feeSourceSnapshotJson") && !execution.has("windowExecution");
        if (!comparable) return false;
        try {
            ResearchPublicRules.validate(execution, dataset, new ObjectMapper());
            return true;
        } catch (IllegalArgumentException ex) {
            return false;
        }
    }

    private boolean period(JsonNode frozen, JsonNode scope) {
        return scope.path("startInclusive").asText().equals(frozen.path("startTime").asText())
                && scope.path("inclusiveApiEnd").asText().equals(frozen.path("endTime").asText());
    }

    private boolean verifyStep(ExperimentValidationService.Step step, WalkForwardPolicy.Window expected,
            JsonNode policy, JsonNode protocol) {
        if (!expected.role().equals(step.role()) || expected.fold() != step.fold()
                || expected.startBar() != step.startBar() || expected.endBar() != step.endBar()) return false;
        JsonNode contractFold = protocol.path("walkForward").path("folds").path(step.fold() - 1);
        JsonNode span = contractFold.path(step.number() % 4 == 0 ? "train" : "test");
        JsonNode recorded = policy.path("steps").path(step.number());
        Instant start = Instant.parse(protocol.path("historicalData").path("startInclusive").asText());
        return span.path(0).asInt(-1) == step.startBar() && span.path(1).asInt(-1) == step.endBar()
                && start.plus(step.startBar(), ChronoUnit.HOURS).toString().equals(recorded.path("startTime").asText())
                && start.plus(step.endBar(), ChronoUnit.HOURS).toString().equals(recorded.path("endTimeExclusive").asText());
    }

    private boolean policyCandidates(JsonNode policy, List<StrategyExperimentService.Trial> trials) {
        JsonNode frozen = policy.path("candidates");
        if (frozen.size() != trials.size()) return false;
        for (int i = 0; i < trials.size(); i++) {
            var trial = trials.get(i);
            JsonNode candidate = frozen.path(i);
            if (candidate.path("ordinal").asInt() != trial.ordinal()
                    || !trial.trialId().toString().equals(candidate.path("sourceTrialId").asText())
                    || !trial.strategyVersionId().equals(candidate.path("strategyVersionId").asText())
                    || !trial.parameters().equals(candidate.path("parameters"))) return false;
        }
        return true;
    }

    private boolean verifiesRanking(ExperimentValidationService.Step step, List<ExperimentValidationService.Result> results,
                                    List<StrategyExperimentService.Trial> origins) {
        if (step.selection() == null || step.selectedAt() == null || results.isEmpty()) return false;
        var scores = results.stream().map(result -> {
            var origin = origins.stream().filter(t -> t.strategyVersionId().equals(result.strategyVersionId())).findFirst().orElseThrow();
            return new WalkForwardPolicy.Score(origin.ordinal(), origin.trialId().toString(), result.strategyVersionId(),
                    result.backtestRunId(), result.evaluationId(), new BigDecimal(result.totalReturn()), new BigDecimal(result.maxDrawdown()));
        }).toList();
        var ranked = WalkForwardPolicy.rank(scores);
        JsonNode stored = step.selection().path("rankings");
        if (ranked.size() != scores.size() || stored.size() != ranked.size()
                || !step.selection().path("selected").equals(stored.path(0))) return false;
        for (int i = 0; i < ranked.size(); i++) {
            var score = ranked.get(i);
            JsonNode row = stored.path(i);
            if (row.path("ordinal").asInt() != score.ordinal() || !score.trialId().equals(row.path("trialId").asText())
                    || !score.versionId().equals(row.path("versionId").asText()) || !score.runId().equals(row.path("runId").asText())
                    || !score.evaluationId().equals(row.path("evaluationId").asText())
                    || !equalNumber(row.path("totalReturn"), mapper.valueToTree(score.totalReturn()))
                    || !equalNumber(row.path("maxDrawdown"), mapper.valueToTree(score.maxDrawdown()))) return false;
        }
        return true;
    }

    private ResearchDecisionPolicy.Candidate candidate(ExperimentValidationService.View validation, String strategy,
                                                        long owner, List<JsonNode> rankings) {
        if (rankings.size() != 4) return null;
        try {
            var selected = versions.read(validation.validationId(), owner);
            if (!"DRAFT".equals(selected.status())) return null;
            return new ResearchDecisionPolicy.Candidate(strategy, selected.strategyVersionId(), selected.checksum(),
                    selected.selectedTrialId(), selected.parameters(), selected.backtestRunId());
        } catch (ResponseStatusException exception) {
            if (exception.getStatusCode() != HttpStatus.CONFLICT) throw exception;
            return null;
        }
    }

    private ExperimentValidationService.Result verifiedResult(Anchor anchor,
            List<ExperimentValidationService.Result> results, JsonNode expectedSpec, StrategyExperimentService.View source,
            List<StrategyExperimentService.Trial> origins, ExperimentValidationService.Step step) {
        var attempt = anchor.attempt();
        var result = results.stream().filter(r -> r.backtestRunId().equals(attempt.runId())).findFirst().orElse(null);
        var origin = origins.stream().filter(t -> t.strategyVersionId().equals(attempt.strategyVersionId())).findFirst().orElse(null);
        if (result == null || origin == null || expectedSpec == null || !expectedSpec.equals(result.executionSpec())
                || !source.frozenInput().path("datasetSnapshot").equals(anchor.dataset())
                || !origin.parameters().equals(anchor.parameters()) || !origin.parameters().equals(anchor.versionParameters())
                || !"SUCCEEDED".equals(attempt.status()) || !"SUCCEEDED".equals(anchor.runStatus())
                || !"SUCCEEDED".equals(anchor.evalStatus()) || !anchor.evalRun().equals(attempt.runId())
                || !attempt.evaluationId().equals(result.evaluationId()) || !attempt.strategyVersionId().equals(result.strategyVersionId())
                || result.totalReturn() == null || result.maxDrawdown() == null || result.evaluatedAt() == null
                || result.tradeCount() == null || !anchor.strategyChecksum().matches("[a-f0-9]{64}")
                || !source.frozenInput().path("evaluationSpec").equals(anchor.config().path("evaluationSpec"))
                || !equalNumber(anchor.config().path("initialCapital"), source.frozenInput().path("initialCapital"))) return null;
        JsonNode id = anchor.evaluationIdentity();
        if (!attempt.runId().equals(id.path("backtestRunId").asText())
                || !attempt.strategyVersionId().equals(id.path("strategyVersionId").asText())
                || !anchor.strategyChecksum().equals(id.path("strategyChecksum").asText())
                || !anchor.dataset().path("datasetId").asText().equals(id.path("datasetId").asText())
                || !anchor.dataset().path("symbol").asText().equals(id.path("symbol").asText())
                || !result.summary().path("barContentSha256").asText().equals(id.path("barContentSha256").asText())
                || step.endBar() - step.startBar() != result.summary().path("barCount").asInt()
                || !"FLAT".equals(result.summary().path("initialPosition").asText())) return null;
        return result;
    }

    private ResearchDecisionPolicy.Window decisionWindow(ExperimentValidationService.View view, ExperimentValidationService.Step step,
            ExperimentValidationService.Result result, JsonNode economics, JsonNode spec,
            List<ResearchDecisionPolicy.Window> verifiedWindows) {
        if (result.researchValidity() == null) return null;
        JsonNode b = result.researchValidity().path("benchmark");
        JsonNode full = result.researchValidity().path("full");
        JsonNode assumptions = result.researchValidity().path("assumptions");
        JsonNode plan = view.frozenPolicy().path("steps").path(step.number());
        String start = plan.path("startTime").asText();
        String end = plan.path("endTimeExclusive").asText();
        String lastBarClose = Instant.parse(end).minusMillis(1).toString();
        if (!"AVAILABLE".equals(b.path("status").asText()) || !b.hasNonNull("benchmarkReturn")
                || !"BUY_AND_HOLD".equals(b.path("benchmarkType").asText())
                || !"MARK_TO_MARKET".equals(b.path("valuationPolicy").asText())
                || !start.equals(b.path("startTime").asText()) || !lastBarClose.equals(b.path("endTime").asText())
                || !start.equals(result.summary().path("firstBarOpenTime").asText())
                || !lastBarClose.equals(result.summary().path("lastBarCloseTime").asText())
                || !start.equals(full.path("startTime").asText()) || !lastBarClose.equals(full.path("endTime").asText())
                || !economics.path("execution").asText().equals(assumptions.path("executionTimingPolicy").asText())
                || !equalNumber(spec.path("feeRate"), assumptions.path("feeRate"))
                || !equalNumber(spec.path("slippageBps"), assumptions.path("slippageBps"))
                || !equalNumber(b.path("initialCapital"), economics.path("capital"))
                || !equalNumber(full.path("startingEquity"), economics.path("capital"))) return null;
        if (step.number() % 4 >= 2) {
            JsonNode stress = spec.path("costStress");
            boolean fee = step.number() % 4 == 2;
            String key = fee ? "feeRate" : "slippageBps";
            if (!key.equals(stress.path("field").asText())
                    || !equalNumber(spec.path(key), economics.path(fee ? "feeStress" : "slippageStress").path(key))) return null;
        }
        String base = step.number() % 4 >= 2
                ? verifiedWindows.stream().filter(w -> w.step() == step.number() / 4 * 4 + 1
                        && w.strategyVersionId().equals(result.strategyVersionId()))
                        .map(ResearchDecisionPolicy.Window::runId).findFirst().orElse(null)
                : null;
        if (step.number() % 4 >= 2 && base == null) return null;
        BigDecimal net = new BigDecimal(result.totalReturn());
        BigDecimal buyHold = number(b.path("benchmarkReturn"));
        return new ResearchDecisionPolicy.Window(step.number(), step.fold(), step.role(), step.startBar(), step.endBar(),
                start, end, result.backtestRunId(), result.evaluationId(), result.strategyVersionId(), net,
                new BigDecimal(result.maxDrawdown()), result.tradeCount(), number(economics.path("cash").path("returnRatio")),
                buyHold, net.subtract(buyHold), b.path("entryTime").asText(null), spec, base);
    }

    private List<StrategyExperimentService.Trial> latest(StrategyExperimentService.View source) {
        var map = new TreeMap<Integer, StrategyExperimentService.Trial>();
        source.trials().forEach(t -> map.merge(t.ordinal(), t, (a, b) -> a.attempt() > b.attempt() ? a : b));
        return List.copyOf(map.values());
    }

    private List<Anchor> currentAnchors(List<Anchor> all, int step) {
        var latest = new TreeMap<Integer, Anchor>();
        all.stream().filter(a -> a.step() == step).forEach(a -> latest.merge(a.ordinal(), a,
                (prior, current) -> prior.attempt().number() > current.attempt().number() ? prior : current));
        return List.copyOf(latest.values());
    }

    private List<Anchor> anchors(UUID id, long owner) {
        // 通过已获准的验证及其持久化子实验限定查询，保留所有尝试并核对最新版评价的正式身份。
        return jdbc.query("""
                SELECT s.step_number,t.ordinal,x.experiment_id,t.trial_id,a.attempt_id,a.attempt_number,
                  a.backtest_run_id,e.eval_report_id,t.strategy_version_id,a.status,a.failure_reason,
                  r.status AS run_status,e.evaluation_status,e.backtest_run_id AS eval_run,
                  r.dataset_snapshot_json,r.param_snapshot_json,r.config_snapshot_json,
                  v.param_snapshot_json AS version_parameters,v.checksum,
                  e.report_json->'researchValidity'->'identity' AS evaluation_identity
                FROM experiment_validation_steps s
                JOIN strategy_experiments x ON x.experiment_id=s.experiment_id AND x.owner_user_id=?
                JOIN strategy_experiment_trials t ON t.experiment_id=x.experiment_id
                JOIN strategy_experiment_attempts a USING(trial_id)
                JOIN backtest_runs r ON r.backtest_run_id=a.backtest_run_id AND r.strategy_version_id=t.strategy_version_id
                JOIN strategy_versions v ON v.strategy_version_id=t.strategy_version_id
                LEFT JOIN LATERAL (SELECT * FROM backtest_eval_reports p WHERE p.backtest_run_id=a.backtest_run_id
                   ORDER BY p.evaluated_at DESC,p.eval_report_id DESC LIMIT 1) e ON true
                WHERE s.validation_id=?
                ORDER BY s.step_number,t.ordinal,a.attempt_number LIMIT 76
                """, (r, n) -> new Anchor(r.getInt("step_number"), r.getInt("ordinal"),
                new ResearchDecisionPolicy.Attempt(r.getObject("experiment_id", UUID.class), r.getObject("trial_id", UUID.class),
                        r.getObject("attempt_id", UUID.class), r.getInt("attempt_number"), r.getString("backtest_run_id"),
                        r.getString("eval_report_id"), r.getString("strategy_version_id"), r.getString("status"),
                        r.getString("failure_reason")), r.getString("run_status"), r.getString("evaluation_status"),
                r.getString("eval_run"), json(r.getString("dataset_snapshot_json")), json(r.getString("param_snapshot_json")),
                json(r.getString("config_snapshot_json")), json(r.getString("version_parameters")), r.getString("checksum"),
                json(r.getString("evaluation_identity"))), owner, id);
    }

    private record Anchor(int step, int ordinal, ResearchDecisionPolicy.Attempt attempt, String runStatus,
                          String evalStatus, String evalRun, JsonNode dataset, JsonNode parameters, JsonNode config,
                          JsonNode versionParameters, String strategyChecksum, JsonNode evaluationIdentity) {}

    private JsonNode json(String value) {
        if (value == null) return mapper.missingNode();
        try {
            return mapper.reader().with(com.fasterxml.jackson.databind.DeserializationFeature.USE_BIG_DECIMAL_FOR_FLOATS)
                    .readTree(value);
        } catch (JsonProcessingException exception) {
            throw new IllegalArgumentException("RESEARCH_DECISION_JSON_INVALID", exception);
        }
    }

    private static boolean equalNumber(JsonNode a, JsonNode b) {
        try { return number(a).compareTo(number(b)) == 0; }
        catch (NumberFormatException unavailable) { return false; }
    }

    static String hash(String value) {
        if (value == null) return "";
        try {
            return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(value.getBytes(StandardCharsets.UTF_8)));
        } catch (NoSuchAlgorithmException exception) {
            throw new IllegalStateException(exception);
        }
    }
}
