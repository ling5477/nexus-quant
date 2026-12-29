package com.guidinglight.nexusquant.app.config.account;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.guidinglight.nexusquant.account.domain.port.ExchangeAccountCredentialRepository;
import com.guidinglight.nexusquant.account.domain.port.ExchangeAccountRepository;
import com.guidinglight.nexusquant.account.infra.okx.readonly.JdbcOkxPrivateCredentialExecutor;
import com.guidinglight.nexusquant.account.infra.okx.readonly.OkxDemoBalanceService;
import com.guidinglight.nexusquant.account.infra.probe.OkxRealReadonlyPermissionProbePort;
import com.guidinglight.nexusquant.adapter.okx.auth.OkxIpAddressNormalizer;
import com.guidinglight.nexusquant.adapter.okx.privateread.transport.OkxAccountFactsReadTransport;
import com.guidinglight.nexusquant.adapter.okx.privateread.error.OkxPrivateReadError;
import com.guidinglight.nexusquant.adapter.okx.privateread.error.OkxPrivateReadException;
import com.guidinglight.nexusquant.app.config.StableCapabilityPropertyResolver;
import com.guidinglight.nexusquant.app.config.env.EnvSafetyGuardConfiguration;
import com.guidinglight.nexusquant.livecontrol.deployment.policy.ScopedCredentialCapabilityPolicy;
import com.guidinglight.nexusquant.risk.service.KillSwitchService;
import java.time.Clock;
import java.time.Duration;
import java.util.function.BooleanSupplier;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Condition;
import org.springframework.context.annotation.ConditionContext;
import org.springframework.context.annotation.Conditional;
import org.springframework.context.annotation.Configuration;
import org.springframework.context.annotation.Profile;
import org.springframework.core.env.Environment;
import org.springframework.core.type.AnnotatedTypeMetadata;
import org.springframework.jdbc.core.JdbcTemplate;

@Configuration(proxyBeanMethods = false)
@Profile("okx-demo-balance-readonly & !okx-private-readonly-diagnostics & !scoped-okx-private-readonly")
@Conditional(OkxDemoPrivateReadConfiguration.Enabled.class)
class OkxDemoPrivateReadConfiguration {
    static final String PREFIX = "nq.okx.demo-balance";

    @Bean
    DemoReadRuntime okxDemoReadRuntime(JdbcTemplate jdbc, ObjectMapper mapper, AccountCredentialRuntimeProperties properties,
            ExchangeAccountRepository accounts, ExchangeAccountCredentialRepository credentials,
            KillSwitchService killSwitch, Environment environment) {
        Clock clock = Clock.systemUTC();
        var transport = new OkxAccountFactsReadTransport(mapper, clock);
        String expectedIp = environment.getRequiredProperty(PREFIX + ".expected-ip");
        BooleanSupplier outboundAllowed = () -> permitsOutbound(environment);
        // 私有 transport 保持在专用装配内部，避免被其它诊断或交易 caller 注入。
        var executor = new JdbcOkxPrivateCredentialExecutor(jdbc, mapper, properties.getMasterKey(),
                (request, credential, venue) -> {
                    if (!outboundAllowed.getAsBoolean()) {
                        throw new OkxPrivateReadException(OkxPrivateReadError.PERMISSION_BLOCKED);
                    }
                    return transport.execute(request, credential, venue);
                });
        var policy = new ScopedCredentialCapabilityPolicy(Duration.parse(environment.getProperty(
                "nq.live-control.scoped-credential.maximum-permission-probe-age", "PT1H")));
        return new DemoReadRuntime(
                new OkxDemoBalanceService(accounts, credentials, executor, policy, killSwitch, outboundAllowed, clock, expectedIp),
                OkxRealReadonlyPermissionProbePort.demo(executor, expectedIp, clock, outboundAllowed, killSwitch));
    }

    static boolean permitsOutbound(Environment environment) {
        return EnvSafetyGuardConfiguration.permitsPrivateRead(environment)
                && "false".equalsIgnoreCase(environment.getProperty("nq.runtime.provider-observation.enabled", "false").trim())
                && java.util.stream.Stream.of("order-submission-enabled", "cancel-enabled", "transfer-enabled", "withdraw-enabled")
                        .allMatch(flag -> "false".equalsIgnoreCase(environment
                                .getProperty(OkxPrivateReadOnlyDiagnosticsConfiguration.STABLE_PREFIX + "." + flag, "false").trim()));
    }

    record DemoReadRuntime(OkxDemoBalanceService balances, OkxRealReadonlyPermissionProbePort permissionProbe) {}

    static final class Enabled implements Condition {
        @Override
        public boolean matches(ConditionContext context, AnnotatedTypeMetadata metadata) {
            Environment environment = context.getEnvironment();
            if (!StableCapabilityPropertyResolver.matchesExactBoolean(environment, PREFIX + ".enabled", true)) {
                return false;
            }
            try {
                OkxIpAddressNormalizer.normalizeLiteral(environment.getProperty(PREFIX + ".expected-ip"));
                return true;
            } catch (IllegalArgumentException ex) {
                return false;
            }
        }
    }
}
