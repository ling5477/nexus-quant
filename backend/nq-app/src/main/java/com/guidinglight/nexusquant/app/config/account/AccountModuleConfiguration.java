package com.guidinglight.nexusquant.app.config.account;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.guidinglight.nexusquant.account.application.service.AccountCommandService;
import com.guidinglight.nexusquant.account.application.service.CredentialOperationService;
import com.guidinglight.nexusquant.account.application.service.CredentialPermissionProbeService;
import com.guidinglight.nexusquant.account.application.service.ExchangeAccountCommandService;
import com.guidinglight.nexusquant.account.application.service.ExchangeAccountCredentialCommandService;
import com.guidinglight.nexusquant.account.application.service.ExchangeAccountCredentialVerificationService;
import com.guidinglight.nexusquant.account.application.service.ExchangeAccountQueryService;
import com.guidinglight.nexusquant.account.domain.CredentialPermissionExpectation;
import com.guidinglight.nexusquant.account.domain.port.AccountCommandReceiptRepository;
import com.guidinglight.nexusquant.account.domain.port.AccountTradeEnvironmentAuthority;
import com.guidinglight.nexusquant.account.domain.port.CredentialOperationRepository;
import com.guidinglight.nexusquant.account.domain.port.ExchangeAccountCredentialRepository;
import com.guidinglight.nexusquant.account.domain.port.ExchangeAccountCredentialVerifier;
import com.guidinglight.nexusquant.account.domain.port.ExchangeAccountRepository;
import com.guidinglight.nexusquant.account.domain.port.ExchangeCredentialPermissionProbePort;
import com.guidinglight.nexusquant.account.domain.port.SimAccountIdentityBridge;
import com.guidinglight.nexusquant.account.infra.jdbc.JdbcAccountCommandReceiptRepository;
import com.guidinglight.nexusquant.account.infra.jdbc.JdbcAccountTradeEnvironmentAuthority;
import com.guidinglight.nexusquant.account.infra.jdbc.JdbcCredentialOperationRepository;
import com.guidinglight.nexusquant.account.infra.jdbc.JdbcExchangeAccountCredentialRepository;
import com.guidinglight.nexusquant.account.infra.jdbc.JdbcExchangeAccountRepository;
import com.guidinglight.nexusquant.account.infra.okx.readonly.JdbcOkxPrivateCredentialExecutor;
import com.guidinglight.nexusquant.account.infra.okx.readonly.OkxPrivateCredentialExecutor;
import com.guidinglight.nexusquant.account.infra.probe.NoRealExchangeCredentialPermissionProbePort;
import com.guidinglight.nexusquant.account.infra.probe.OkxRealReadonlyPermissionProbePort;
import com.guidinglight.nexusquant.account.infra.verification.StructuralExchangeAccountCredentialVerifier;
import com.guidinglight.nexusquant.app.config.RetiredRuntimeConfigurationGuard;
import com.guidinglight.nexusquant.app.config.StableCapabilityPropertyResolver;

import org.springframework.beans.factory.ObjectProvider;
import org.springframework.boot.context.properties.EnableConfigurationProperties;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.context.annotation.Import;
import org.springframework.core.env.Environment;
import org.springframework.core.env.Profiles;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.transaction.PlatformTransactionManager;
import org.springframework.transaction.support.TransactionTemplate;

import java.time.Clock;

/**
 * AccountModuleConfiguration 负责 exchange account 域内 Bean 装配。
 */
@Configuration
@EnableConfigurationProperties(AccountCredentialRuntimeProperties.class)
@Import({AccountIdentityBridgeConfiguration.class, RetiredRuntimeConfigurationGuard.class})
public class AccountModuleConfiguration {

    @Bean
    public CredentialOperationRepository credentialOperationRepository(
            JdbcTemplate jdbc, ObjectMapper mapper, AccountCredentialRuntimeProperties properties) {
        return new JdbcCredentialOperationRepository(jdbc, mapper, properties.getMasterKey());
    }

    @Bean
    public CredentialOperationService credentialOperationService(
            CredentialOperationRepository operations,
            ExchangeAccountRepository accounts,
            ExchangeAccountCredentialRepository credentials,
            ExchangeAccountCredentialCommandService commands,
            ExchangeAccountCredentialVerificationService verification,
            AccountCredentialRuntimeProperties properties) {
        return new CredentialOperationService(
                operations,
                accounts,
                credentials,
                commands,
                verification,
                properties.getKeyVersion());
    }

    @Bean
    public AccountCommandReceiptRepository accountCommandReceiptRepository(
            JdbcTemplate jdbc, ObjectMapper mapper) {
        return new JdbcAccountCommandReceiptRepository(jdbc, mapper);
    }

    @Bean
    public AccountCommandService accountCommandService(
            AccountCommandReceiptRepository receipts, ExchangeAccountCommandService commands) {
        return new AccountCommandService(receipts, commands);
    }

    private static final String STABLE_READ_ONLY_PREFIX = "nq.okx.private-readonly-diagnostics";

    @Bean
    public ExchangeAccountRepository exchangeAccountRepository(JdbcTemplate jdbcTemplate) {
        return new JdbcExchangeAccountRepository(jdbcTemplate);
    }

    @Bean
    public AccountTradeEnvironmentAuthority accountTradeEnvironmentAuthority(
            JdbcTemplate jdbcTemplate) {
        return new JdbcAccountTradeEnvironmentAuthority(jdbcTemplate);
    }

    @Bean
    public ExchangeAccountQueryService exchangeAccountQueryService(
            ExchangeAccountRepository exchangeAccountRepository) {
        return new ExchangeAccountQueryService(exchangeAccountRepository);
    }

    @Bean
    public ExchangeAccountCommandService exchangeAccountCommandService(
            ExchangeAccountRepository exchangeAccountRepository,
            SimAccountIdentityBridge simAccountIdentityBridge) {
        return new ExchangeAccountCommandService(
                exchangeAccountRepository, simAccountIdentityBridge);
    }

    @Bean
    public ExchangeAccountCredentialRepository exchangeAccountCredentialRepository(
            JdbcTemplate jdbcTemplate, AccountCredentialRuntimeProperties properties) {
        return new JdbcExchangeAccountCredentialRepository(jdbcTemplate, properties.getMasterKey());
    }

    @Bean
    public ExchangeAccountCredentialVerifier exchangeAccountCredentialVerifier(
            ObjectMapper objectMapper, AccountCredentialRuntimeProperties properties) {
        return new StructuralExchangeAccountCredentialVerifier(
                objectMapper, properties.getVerificationMode());
    }

    @Bean
    public ExchangeAccountCredentialCommandService exchangeAccountCredentialCommandService(
            ExchangeAccountRepository exchangeAccountRepository,
            ExchangeAccountCredentialRepository exchangeAccountCredentialRepository,
            ExchangeAccountCredentialVerifier exchangeAccountCredentialVerifier,
            ObjectMapper objectMapper) {
        return new ExchangeAccountCredentialCommandService(
                exchangeAccountRepository,
                exchangeAccountCredentialRepository,
                exchangeAccountCredentialVerifier,
                objectMapper);
    }

    @Bean
    public ExchangeAccountCredentialVerificationService
            exchangeAccountCredentialVerificationService(
                    ExchangeAccountRepository exchangeAccountRepository,
                    ExchangeAccountCredentialRepository exchangeAccountCredentialRepository,
                    ExchangeAccountCredentialVerifier exchangeAccountCredentialVerifier) {
        return new ExchangeAccountCredentialVerificationService(
                exchangeAccountRepository,
                exchangeAccountCredentialRepository,
                exchangeAccountCredentialVerifier);
    }

    @Bean
    public ExchangeCredentialPermissionProbePort exchangeCredentialPermissionProbePort(
            ObjectProvider<OkxPrivateCredentialExecutor> credentialExecutorProvider,
            OkxPrivateReadOnlyPermissionProbeProperties permissionProperties,
            Environment environment,
            ObjectProvider<OkxDemoPrivateReadConfiguration.DemoReadRuntime> demoRuntime) {
        var demo = demoRuntime.getIfAvailable();
        if (demo != null && StableCapabilityPropertyResolver.matchesExactBoolean(
                environment, OkxDemoPrivateReadConfiguration.PREFIX + ".permission-probe.enabled", true)) {
            return demo.permissionProbe();
        }
        OkxPrivateCredentialExecutor executor = credentialExecutorProvider.getIfAvailable();
        CredentialPermissionExpectation permissionExpectation = permissionExpectation(environment);
        if (!permissionProperties.enabled()
                || !(executor instanceof JdbcOkxPrivateCredentialExecutor)
                || permissionExpectation == null
                || !exactBoolean(environment, "nq.env-safety.ci", false)
                || !exactBoolean(environment, "nq.env-safety.real-exchange-enabled", false)
                || !exactBoolean(environment, "nq.env-safety.live-enabled", false)
                || !exactBoolean(environment, "nq.env-safety.real-client-enabled", false)
                || !exactBoolean(environment, "nq.env-safety.real-provider-enabled", false)
                || !exactBoolean(environment, "nq.env-safety.no-outbound", false)
                || !exactReadOnlyBoolean(environment, "order-submission-enabled", false)
                || !exactReadOnlyBoolean(environment, "transfer-enabled", false)
                || !exactReadOnlyBoolean(environment, "withdraw-enabled", false)) {
            return new NoRealExchangeCredentialPermissionProbePort();
        }
        try {
            return new OkxRealReadonlyPermissionProbePort(
                    executor,
                    permissionProperties.expectedIp(),
                    permissionExpectation,
                    Clock.systemUTC());
        } catch (IllegalArgumentException ex) {
            // expectedIp 缺失/非法时回落 NoReal；错误信息不得回显配置原值。
            return new NoRealExchangeCredentialPermissionProbePort();
        }
    }

    @Bean
    public OkxPrivateReadOnlyPermissionProbeProperties okxPrivateReadOnlyPermissionProbeProperties(
            Environment environment) {
        String stablePrefix = STABLE_READ_ONLY_PREFIX + ".permission-probe";

        boolean enabled =
                StableCapabilityPropertyResolver.matchesExactBoolean(
                        environment, stablePrefix + ".enabled", true);
        String expectedIp =
                StableCapabilityPropertyResolver.value(
                        environment, stablePrefix + ".expected-ip", null);
        return new OkxPrivateReadOnlyPermissionProbeProperties(enabled, expectedIp);
    }

    @Bean
    public CredentialPermissionProbeService credentialPermissionProbeService(
            ExchangeAccountRepository exchangeAccountRepository,
            ExchangeAccountCredentialRepository exchangeAccountCredentialRepository,
            ExchangeCredentialPermissionProbePort exchangeCredentialPermissionProbePort,
            ObjectMapper objectMapper,
            PlatformTransactionManager transactionManager) {
        return new CredentialPermissionProbeService(
                exchangeAccountRepository,
                exchangeAccountCredentialRepository,
                exchangeCredentialPermissionProbePort,
                objectMapper,
                new TransactionTemplate(transactionManager));
    }

    private static boolean exactBoolean(Environment environment, String name, boolean required) {
        String value = environment.getProperty(name);
        return value != null && Boolean.toString(required).equalsIgnoreCase(value.trim());
    }

    private static boolean exactReadOnlyBoolean(
            Environment environment, String name, boolean required) {
        return StableCapabilityPropertyResolver.matchesExactBoolean(
                environment, STABLE_READ_ONLY_PREFIX + "." + name, required);
    }

    /**
     * profile 与 permission policy 一一绑定；diagnostics 与 scoped profile 同时出现时 fail-closed。
     */
    private static CredentialPermissionExpectation permissionExpectation(Environment environment) {
        boolean scoped = environment.acceptsProfiles(Profiles.of("scoped-okx-private-readonly"));
        boolean diagnostics =
                environment.acceptsProfiles(Profiles.of("okx-private-readonly-diagnostics"));
        if (scoped == diagnostics) {
            return null;
        }
        return scoped
                ? CredentialPermissionExpectation.SCOPED_TRADE_READINESS
                : CredentialPermissionExpectation.READ_ONLY_DIAGNOSTIC;
    }
}
