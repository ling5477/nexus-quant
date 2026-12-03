package com.guidinglight.nexusquant.app.research;

import static com.guidinglight.nexusquant.app.research.ResearchDecisionPolicy.CHANNEL;
import static com.guidinglight.nexusquant.app.research.ResearchDecisionPolicy.SMA;
import static com.guidinglight.nexusquant.app.research.ResearchDecisionPolicy.Disposition.*;
import static com.guidinglight.nexusquant.app.research.ResearchDecisionPolicy.evidenceRule;
import static org.junit.jupiter.api.Assertions.*;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.guidinglight.nexusquant.common.tenant.TenantContext;
import com.guidinglight.nexusquant.common.tenant.TenantId;
import com.guidinglight.nexusquant.common.tenant.TenantIdentity;
import com.guidinglight.nexusquant.common.tenant.TenantKind;
import java.math.BigDecimal;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.springframework.web.server.ResponseStatusException;

class ResearchDecisionPolicyTest {
    private static final ObjectMapper JSON = new ObjectMapper();
    private static final String POLICY = """
            {"evidenceFirst":{"comparableOosPerSymbol":3,"comparableHoldoutsPerSymbol":1,
            "comparableSeparateStressResultsPerSymbol":8,"minOosCompletedFillsPerSymbol":6,
            "minHoldoutCompletedFillsPerSymbol":2,"completeReproducibleBtcTrainingRankings":4},
            "btc":{"positiveOosAtLeast":2,"oosMeanR":{"operator":">","value":"0"},
            "oosMeanExcess":{"operator":">=","value":"0"},"holdoutR":{"operator":">","value":"0"},
            "holdoutExcess":{"operator":">=","value":"0"},"baselineWindowMaxDrawdown":{"operator":"<=","value":"0.15"},
            "trainingTopTwoAtLeast":3,"finalTrainingAdjacentAbsReturnGap":{"operator":"<=","returnRatio":"0.02"},
            "oosLargestAbsoluteReturnShare":{"operator":"<","value":"0.80"}},
            "eth":{"positiveOosAtLeast":2,"oosMeanR":{"operator":">","value":"0"},
            "holdoutR":{"operator":">","value":"0"},"holdoutExcess":{"operator":">=","returnRatio":"-0.02"},
            "baselineWindowMaxDrawdown":{"operator":"<=","value":"0.15"}},
            "bothSeparateStresses":{"eachHoldoutR":{"operator":">=","value":"0"},
            "eachOosMeanR":{"operator":">=","value":"0"},"eachStressWindowMaxDrawdown":{"operator":"<=","value":"0.20"}}}
            """;
    private final ResearchDecisionPolicy decision = new ResearchDecisionPolicy();
    private final JsonNode contract = parse(POLICY);

    @Test
    void sufficientEvidenceAndInclusiveThresholdsAreReproducible() {
        var btc = good("BTC", "sv-btc");
        var eth = good("ETH", "sv-eth");
        var first = decision.evaluate(SMA, contract, btc, eth);
        assertEquals(ACCEPTED_FOR_SIM, first.disposition());
        assertTrue(first.btcEvidenceComplete());
        assertEquals(first, decision.evaluate(SMA, contract, btc, eth));
        assertEquals("PASS", rule(first, "BTC_FINAL_SELECTED_ADJACENT_GAP").result());
        assertEquals("PASS", rule(first, "BTC_BASE_DRAWDOWN_FOLD_1").result());
    }

    @Test
    void sufficientButFailingEconomicsIsRejected() {
        var btc = market("BTC", "sv-btc", "-0.01", 2, true, true, true, 24);
        var result = decision.evaluate(SMA, contract, btc, good("ETH", "sv-eth"));
        assertEquals(REJECTED, result.disposition());
        assertTrue(result.btcEvidenceComplete());
        assertEquals("FAIL", rule(result, "BTC_MEAN_OOS_RETURN").result());
    }

    @Test
    void absentOrIncomparableEvidencePrecedesEconomics() {
        for (String identity : List.of("IDENTITY", "COST", "STRESS", "FILL", "NEIGHBOUR", "ETH_PARAMETER")) {
            var btc = market("BTC", "sv-btc", "-0.01", identity.equals("FILL") ? 1 : 2,
                    !identity.equals("IDENTITY") && !identity.equals("COST"),
                    !identity.equals("STRESS"), !identity.equals("NEIGHBOUR"), 24);
            var eth = market("ETH", "sv-eth", "0.02", 2, true, true, true,
                    identity.equals("ETH_PARAMETER") ? 36 : 24);
            var result = decision.evaluate(SMA, contract, btc, eth);
            assertEquals(INSUFFICIENT_EVIDENCE, result.disposition(), identity);
            assertFalse(result.rules().stream().anyMatch(r -> "FAIL".equals(r.result())), identity);
        }
    }

    @Test
    void strictThresholdAndSelectedNeighbourAreEnforced() {
        var btc = good("BTC", "sv-btc");
        var eth = good("ETH", "sv-eth");
        var strict = contract.deepCopy();
        ((com.fasterxml.jackson.databind.node.ObjectNode) strict.path("btc").path("oosLargestAbsoluteReturnShare"))
                .put("value", "0.333333333333333333");
        assertEquals(REJECTED, decision.evaluate(SMA, strict, btc, eth).disposition());
        var altered = market("BTC", "sv-btc", "0.02", 2, true, true, false, 24);
        assertEquals(INSUFFICIENT_EVIDENCE, decision.evaluate(SMA, contract, altered, eth).disposition());
    }

    @Test
    void finalOrderUsesExcessBeforeFixedStrategyOrder() {
        var sma = decision.evaluate(SMA, contract, good("BTC", "sv-sma"), good("ETH", "sv-eth"));
        var channel = decision.evaluate(CHANNEL, contract, good("BTC", "sv-channel"), good("ETH", "sv-eth-ch"));
        assertEquals("sv-sma", decision.choose(List.of(channel, sma)).strategyVersionId());
        var superior = decision.evaluate(CHANNEL, contract,
                market("BTC", "sv-channel", "0.03", 2, true, true, true, 24), good("ETH", "sv-eth-ch"));
        assertEquals("sv-channel", decision.choose(List.of(sma, superior)).strategyVersionId());
    }

    @Test
    void wrongOwnerAndTenantCannotReadBoundStudy() {
        String input = "{\"schema\":\"nq-research-protocol.v1\"}";
        String digest = ResearchDecisionService.hash(input);
        String binding = """
                {"format":"nq-v107-research-data-binding.v1","protocolSha256":"%s",
                 "owner":{"userId":1,"tenantId":"%s"}}
                """.formatted(digest, TenantId.LOCAL);
        var service = new ResearchDecisionService(null, null, null, null, null, JSON,
                digest, ResearchDecisionService.hash(binding));
        var request = new ResearchDecisionService.Inputs(input, binding, null, null);
        try (var ignored = TenantContext.open(new TenantIdentity(TenantId.LOCAL, "NQ_LOCAL", TenantKind.LOCAL, 2))) {
            assertEquals(404, assertThrows(ResponseStatusException.class, () -> service.preview(request)).getStatusCode().value());
        }
        try (var ignored = TenantContext.open(new TenantIdentity(new TenantId(UUID.randomUUID()), "OTHER", TenantKind.DEMO, 1))) {
            assertEquals(404, assertThrows(ResponseStatusException.class, () -> service.preview(request)).getStatusCode().value());
        }
        try (var ignored = TenantContext.open(new TenantIdentity(TenantId.LOCAL, "NQ_LOCAL", TenantKind.LOCAL, 1))) {
            var tampered = new ResearchDecisionService.Inputs(input + " ", binding, null, null);
            assertEquals(400, assertThrows(ResponseStatusException.class, () -> service.preview(tampered)).getStatusCode().value());
        }
    }

    @Test
    void officialRuleValuesAndFrozenCostBothMustMatch() {
        var dataset = parse("""
                {"symbol":"BTC-USDT","exchangeCode":"OKX","marketType":"SPOT","frozenInput":{}}
                """);
        String raw = """
                {"code":"0","data":[{"instType":"SPOT","instId":"BTC-USDT","state":"live","baseCcy":"BTC","quoteCcy":"USDT",
                  "tickSz":"0.1","lotSz":"0.00000001","minSz":"0.00001"}]}
                """;
        var snapshot = com.guidinglight.nexusquant.app.marketdata.ResearchPublicRules.snapshot(
                "BTC-USDT", raw, java.time.Instant.EPOCH, JSON);
        var approved = JSON.createObjectNode();
        approved.set("rule", snapshot);
        approved.putArray("preparationTemplates").addObject().putObject("executionSpec").put("minimumNotional", "1");
        var economics = parse("{\"feeRate\":\"0.001\",\"slippageBps\":\"10\"}");
        var execution = JSON.createObjectNode().put("feeRate", "0.001").put("slippageBps", "10")
                .put("priceTick", "0.1").put("quantityStep", "0.00000001").put("minimumQuantity", "0.00001")
                .put("minimumNotional", "1").put("minimumNotionalSource", "EXPERIMENT_ASSUMPTION")
                .put("rulePolicy", "CURRENTLY_OBSERVED_PUBLIC_RULES").put("researchRuleSnapshotJson", snapshot.toString());
        assertTrue(ResearchDecisionService.matchesEconomics(execution, dataset, approved, economics, SMA));
        assertFalse(ResearchDecisionService.matchesEconomics(execution.deepCopy().put("feeRate", "0.002"),
                dataset, approved, economics, SMA));
        assertFalse(ResearchDecisionService.matchesEconomics(execution.deepCopy().put("priceTick", "0.01"),
                dataset, approved, economics, SMA));
    }

    private ResearchDecisionPolicy.Market good(String symbol, String version) {
        return market(symbol, version, "0.02", 2, true, true, true, 24);
    }

    private ResearchDecisionPolicy.Market market(String symbol, String version, String net, int fills,
                                                  boolean comparable, boolean stresses, boolean selectedNeighbour, int parameter) {
        List<ResearchDecisionPolicy.Window> windows = new ArrayList<>();
        List<JsonNode> ranks = new ArrayList<>();
        for (int fold = 1; fold <= 4; fold++) {
            int step = (fold - 1) * 4 + 1;
            windows.add(window(step, fold, fold == 4 ? "FINAL_HOLDOUT" : "OUT_OF_SAMPLE", net, "0.15", fills, "0"));
            if (stresses) {
                windows.add(window(step + 1, fold, "FEE_STRESS", "0", "0.20", fills, "0"));
                windows.add(window(step + 2, fold, "SLIPPAGE_STRESS", "0", "0.20", fills, "0"));
            }
            ranks.add(parse("""
                    {"selected":{"ordinal":1},"rankings":[{"versionId":"%s"}]}
                    """.formatted(version)));
        }
        var candidate = new ResearchDecisionPolicy.Candidate(SMA, version, "frozen", UUID.nameUUIDFromBytes(version.getBytes(
                java.nio.charset.StandardCharsets.UTF_8)), parse("{\"window\":" + parameter + "}"), "source-run");
        JsonNode neighbours = parse("""
                {"adjacentCandidateDifferences":[{"fold":4,"a":%d,"b":3,"trainingReturnDifferenceBMinusA":"-0.02"}]}
                """.formatted(selectedNeighbour ? 1 : 2));
        return new ResearchDecisionPolicy.Market(symbol, "dataset", "version", null, null, candidate, windows,
                List.of(evidenceRule("FORMAL_IDENTITY_AND_COST", comparable, "run"), evidenceRule("HOLDOUT_VIEW", true, "view")),
                ranks, neighbours, List.of(), List.of(), "exposed");
    }

    private ResearchDecisionPolicy.Window window(int step, int fold, String role, String net, String drawdown, int fills, String bench) {
        var r = new BigDecimal(net);
        var b = new BigDecimal(bench);
        return new ResearchDecisionPolicy.Window(step, fold, role, 0, 720, "from", "to", "run-" + step,
                "eval-" + step, "version", r, new BigDecimal(drawdown), fills, BigDecimal.ZERO, b, r.subtract(b),
                "entry", JSON.createObjectNode(), null);
    }

    private ResearchDecisionPolicy.Rule rule(ResearchDecisionPolicy.Decision result, String name) {
        return result.rules().stream().filter(r -> name.equals(r.identity())).findFirst().orElseThrow();
    }

    private static JsonNode parse(String value) {
        try { return JSON.readTree(value); }
        catch (Exception failure) { throw new AssertionError(failure); }
    }
}
