package com.guidinglight.nexusquant.app.research;

import com.fasterxml.jackson.annotation.JsonFormat;
import com.fasterxml.jackson.databind.JsonNode;
import java.math.BigDecimal;
import java.math.MathContext;
import java.math.RoundingMode;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.UUID;

/** 只对已核验的正式窗口结果应用预注册条件，不重算回测指标。 */
final class ResearchDecisionPolicy {
    static final String SMA = "SPOT_SMA_TARGET_V1";
    static final String CHANNEL = "SPOT_CHANNEL_BREAKOUT_V1";

    enum Disposition { ACCEPTED_FOR_SIM, REJECTED, INSUFFICIENT_EVIDENCE }

    record Candidate(String strategy, String strategyVersionId, String checksum, UUID trialId,
                     JsonNode parameters, String backtestRunId) {}

    record Window(int step, int fold, String role, int startBar, int endBar, String startUtc,
                  String endUtcExclusive, String runId, String evaluationId, String strategyVersionId,
                  @JsonFormat(shape = JsonFormat.Shape.STRING) BigDecimal netReturn,
                  @JsonFormat(shape = JsonFormat.Shape.STRING) BigDecimal maxDrawdown,
                  int fills, @JsonFormat(shape = JsonFormat.Shape.STRING) BigDecimal cashReturn,
                  @JsonFormat(shape = JsonFormat.Shape.STRING) BigDecimal buyHoldReturn,
                  @JsonFormat(shape = JsonFormat.Shape.STRING) BigDecimal excessBuyHold,
                  String benchmarkEntryUtc, JsonNode executionSpec, String baselineRunId) {}

    record Market(String symbol, String datasetId, String datasetVersionId, UUID sourceExperimentId,
                  UUID validationId, Candidate candidate, List<Window> windows, List<Rule> evidence,
                  List<JsonNode> rankings, JsonNode stability, List<ExperimentValidationService.HoldoutView> holdoutViews,
                  List<Attempt> attempts, String holdoutExposure) {}

    record Attempt(UUID experimentId, UUID trialId, UUID attemptId, int number, String runId,
                   String evaluationId, String strategyVersionId, String status, String reason) {}

    record Rule(String identity, String observed, String threshold, String operator, String result,
                String reason, String evidenceRef) {}

    record Decision(String strategy, Disposition disposition, boolean btcEvidenceComplete, Market btc,
                    Market eth, List<Rule> rules, @JsonFormat(shape = JsonFormat.Shape.STRING) BigDecimal btcMeanExcess,
                    @JsonFormat(shape = JsonFormat.Shape.STRING) BigDecimal btcHoldoutDrawdown,
                    @JsonFormat(shape = JsonFormat.Shape.STRING) BigDecimal concentration) {}

    Decision evaluate(String strategy, JsonNode contract, Market btc, Market eth) {
        List<Rule> btcEvidence = evidence(contract, btc, true);
        List<Rule> ethEvidence = evidence(contract, eth, false);
        boolean btcComplete = passed(btcEvidence);
        List<Rule> result = new ArrayList<>(btcEvidence);
        result.addAll(ethEvidence);
        if (btc.candidate() != null && eth.candidate() != null) {
            boolean unchanged = btc.candidate().parameters().equals(eth.candidate().parameters());
            result.add(evidenceRule("ETH_PARAMETERS_UNCHANGED", unchanged, reference(eth)));
        }
        if (!passed(result)) {
            return new Decision(strategy, Disposition.INSUFFICIENT_EVIDENCE, btcComplete, btc, eth,
                    List.copyOf(result), null, null, null);
        }
        economics(contract.path("btc"), btc, true, result);
        economics(contract.path("eth"), eth, false, result);
        BigDecimal share = concentration(btc);
        test(result, "BTC_CONCENTRATION", share, contract.path("btc").path("oosLargestAbsoluteReturnShare"),
                refs(baselines(btc).subList(0, 3)));
        for (Market market : List.of(btc, eth)) {
            for (String stress : List.of("FEE_STRESS", "SLIPPAGE_STRESS")) {
                stress(contract.path("bothSeparateStresses"), market, stress, result);
            }
        }
        return new Decision(strategy, passed(result) ? Disposition.ACCEPTED_FOR_SIM : Disposition.REJECTED,
                true, btc, eth, List.copyOf(result),
                mean(baselines(btc).subList(0, 3).stream().map(Window::excessBuyHold).toList()),
                baselines(btc).getLast().maxDrawdown(), share);
    }

    Candidate choose(List<Decision> decisions) {
        return decisions.stream().filter(d -> d.disposition() == Disposition.ACCEPTED_FOR_SIM)
                .sorted(Comparator.comparing(Decision::btcMeanExcess).reversed()
                        .thenComparing(Decision::btcHoldoutDrawdown)
                        .thenComparingInt(d -> SMA.equals(d.strategy()) ? 0 : 1))
                .map(d -> d.btc().candidate()).findFirst().orElse(null);
    }

    private List<Rule> evidence(JsonNode contract, Market market, boolean btc) {
        List<Rule> rules = new ArrayList<>(market.evidence());
        List<Window> baseline = baselines(market);
        String prefix = market.symbol();
        JsonNode required = contract.path("evidenceFirst");
        check(rules, prefix + "_BASELINE_WINDOWS", BigDecimal.valueOf(baseline.size()), "=",
                BigDecimal.valueOf(required.path("comparableOosPerSymbol").asInt()
                        + required.path("comparableHoldoutsPerSymbol").asInt()), reference(market), true);
        check(rules, prefix + "_STRESS_WINDOWS", BigDecimal.valueOf(market.windows().size() - baseline.size()), "=",
                number(required.path("comparableSeparateStressResultsPerSymbol")), reference(market), true);
        if (baseline.size() == 4) {
            var oos = baseline.subList(0, 3);
            check(rules, prefix + "_OOS_FILLS", BigDecimal.valueOf(oos.stream().mapToInt(Window::fills).sum()),
                    ">=", number(required.path("minOosCompletedFillsPerSymbol")), refs(oos), true);
            check(rules, prefix + "_HOLDOUT_FILLS", BigDecimal.valueOf(baseline.getLast().fills()),
                    ">=", number(required.path("minHoldoutCompletedFillsPerSymbol")),
                    refs(List.of(baseline.getLast())), true);
            if (btc) {
                rules.add(evidenceRule("BTC_CONCENTRATION_DEFINED", concentration(market) != null, refs(oos)));
            }
        }
        if (btc) {
            check(rules, "BTC_TRAINING_RANKINGS", BigDecimal.valueOf(market.rankings().size()), "=",
                    number(required.path("completeReproducibleBtcTrainingRankings")), reference(market), true);
            rules.add(evidenceRule("BTC_SELECTED_ADJACENCY_AVAILABLE", adjacency(market) != null, reference(market)));
        }
        return rules;
    }

    private void economics(JsonNode threshold, Market market, boolean btc, List<Rule> result) {
        var base = baselines(market);
        var oos = base.subList(0, 3);
        var holdout = base.getLast();
        String prefix = btc ? "BTC" : "ETH";
        check(result, prefix + "_POSITIVE_OOS", BigDecimal.valueOf(oos.stream().filter(w -> w.netReturn().signum() > 0).count()),
                ">=", number(threshold.path("positiveOosAtLeast")), refs(oos), false);
        test(result, prefix + "_MEAN_OOS_RETURN", mean(oos.stream().map(Window::netReturn).toList()),
                threshold.path("oosMeanR"), refs(oos));
        test(result, prefix + "_HOLDOUT_RETURN", holdout.netReturn(), threshold.path("holdoutR"), refs(List.of(holdout)));
        test(result, prefix + "_HOLDOUT_EXCESS", holdout.excessBuyHold(), threshold.path("holdoutExcess"), refs(List.of(holdout)));
        base.forEach(w -> test(result, prefix + "_BASE_DRAWDOWN_FOLD_" + w.fold(), w.maxDrawdown(),
                threshold.path("baselineWindowMaxDrawdown"), refs(List.of(w))));
        if (btc) {
            test(result, "BTC_MEAN_OOS_EXCESS", mean(oos.stream().map(Window::excessBuyHold).toList()),
                    threshold.path("oosMeanExcess"), refs(oos));
            String version = market.candidate().strategyVersionId();
            long topTwo = market.rankings().stream().filter(r -> {
                var ranks = r.path("rankings");
                return version.equals(ranks.path(0).path("versionId").asText())
                        || version.equals(ranks.path(1).path("versionId").asText());
            }).count();
            check(result, "BTC_TOP_TWO_FOLDS", BigDecimal.valueOf(topTwo), ">=",
                    number(threshold.path("trainingTopTwoAtLeast")), reference(market), false);
            test(result, "BTC_FINAL_SELECTED_ADJACENT_GAP", adjacency(market),
                    threshold.path("finalTrainingAdjacentAbsReturnGap"), reference(market));
        }
    }

    private void stress(JsonNode thresholds, Market market, String role, List<Rule> result) {
        List<Window> windows = market.windows().stream().filter(w -> role.equals(w.role())).toList();
        var oos = windows.subList(0, 3);
        var holdout = windows.getLast();
        String prefix = market.symbol() + "_" + role;
        test(result, prefix + "_MEAN_OOS_RETURN", mean(oos.stream().map(Window::netReturn).toList()),
                thresholds.path("eachOosMeanR"), refs(oos));
        test(result, prefix + "_HOLDOUT_RETURN", holdout.netReturn(), thresholds.path("eachHoldoutR"), refs(List.of(holdout)));
        windows.forEach(w -> test(result, prefix + "_DRAWDOWN_FOLD_" + w.fold(), w.maxDrawdown(),
                thresholds.path("eachStressWindowMaxDrawdown"), refs(List.of(w))));
    }

    private BigDecimal adjacency(Market market) {
        if (market.candidate() == null || market.rankings().isEmpty()) return null;
        int selected = market.rankings().getLast().path("selected").path("ordinal").asInt(-1);
        BigDecimal minimum = null;
        for (JsonNode pair : market.stability().path("adjacentCandidateDifferences")) {
            if (pair.path("fold").asInt() != 4 || (pair.path("a").asInt() != selected
                    && pair.path("b").asInt() != selected) || !pair.hasNonNull("trainingReturnDifferenceBMinusA")) continue;
            BigDecimal difference = number(pair.path("trainingReturnDifferenceBMinusA")).abs();
            minimum = minimum == null ? difference : minimum.min(difference);
        }
        return minimum;
    }

    private BigDecimal concentration(Market market) {
        var returns = baselines(market).subList(0, 3).stream().map(w -> w.netReturn().abs()).toList();
        BigDecimal total = returns.stream().reduce(BigDecimal.ZERO, BigDecimal::add);
        return total.signum() == 0 ? null : returns.stream().max(BigDecimal::compareTo).orElseThrow()
                .divide(total, 18, RoundingMode.HALF_UP);
    }

    private List<Window> baselines(Market market) {
        return market.windows().stream().filter(w -> w.step() % 4 == 1).toList();
    }

    private BigDecimal mean(List<BigDecimal> values) {
        return values.stream().reduce(BigDecimal.ZERO, BigDecimal::add)
                .divide(BigDecimal.valueOf(values.size()), MathContext.DECIMAL128);
    }

    private void test(List<Rule> rules, String identity, BigDecimal value, JsonNode threshold, String reference) {
        check(rules, identity, value, threshold.path("operator").asText(),
                number(threshold.has("value") ? threshold.path("value") : threshold.path("returnRatio")),
                reference, false);
    }

    private void check(List<Rule> rules, String identity, BigDecimal value, String op, BigDecimal threshold,
                       String reference, boolean evidence) {
        int c = value.compareTo(threshold);
        boolean pass = switch (op) {
            case "=" -> c == 0;
            case ">=" -> c >= 0;
            case ">" -> c > 0;
            case "<=" -> c <= 0;
            case "<" -> c < 0;
            default -> throw new IllegalArgumentException("unsupported research comparison");
        };
        rules.add(new Rule(identity, value.toPlainString(), threshold.toPlainString(), op,
                pass ? "PASS" : evidence ? "MISSING" : "FAIL",
                pass ? "MEETS_CONTRACT" : evidence ? "REQUIRED_EVIDENCE_INSUFFICIENT" : "THRESHOLD_NOT_MET", reference));
    }

    static Rule evidenceRule(String identity, boolean pass, String reference) {
        return new Rule(identity, Boolean.toString(pass), "true", "=", pass ? "PASS" : "MISSING",
                pass ? "VERIFIED" : "REQUIRED_EVIDENCE_INSUFFICIENT", reference);
    }

    private boolean passed(List<Rule> rules) {
        return rules.stream().allMatch(rule -> "PASS".equals(rule.result()));
    }

    static BigDecimal number(JsonNode value) { return new BigDecimal(value.asText()); }
    private String reference(Market market) { return market.validationId() == null ? market.symbol() : market.validationId().toString(); }
    private String refs(List<Window> windows) {
        return String.join(", ", windows.stream().map(Window::evaluationId).toList());
    }
}
