package com.guidinglight.nexusquant.account.infra.okx.readonly;

import java.time.Instant;
import java.util.List;

/** 外部 Demo 余额的短期展示合同，金额按原十进制精度传输。 */
public record OkxDemoBalanceObservation(
        long exchangeAccountId,
        Status status,
        Instant observedAt,
        List<Balance> balances,
        String reason
) {
    public OkxDemoBalanceObservation {
        balances = List.copyOf(balances);
    }

    public String getExchangeCode() { return "OKX"; }
    public String getTradeEnv() { return "SIM"; }
    public String getVenueEnvironment() { return "DEMO"; }
    public String getSource() { return "OKX_DEMO_ACCOUNT_BALANCE"; }

    public static OkxDemoBalanceObservation unavailable(long accountId, Status status, String reason) {
        return new OkxDemoBalanceObservation(accountId, status, null, List.of(), reason);
    }

    public enum Status { AVAILABLE, UNKNOWN, ERROR, DENIED, DISABLED }

    public record Balance(String currency, String total, String available, String frozen, Instant providerUpdatedAt) {}
}
